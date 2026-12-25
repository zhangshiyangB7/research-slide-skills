#!/usr/bin/env python3
"""只读检查 PPTX，不调用办公软件。使用 Python 3.8+。"""
import argparse
from collections import Counter
from math import cos, sin, radians
from pathlib import Path
import posixpath
import re
from urllib.parse import unquote
from unicodedata import east_asian_width
import xml.etree.ElementTree as ET
from zipfile import ZipFile, BadZipFile


def xml(z, name):
    root = ET.fromstring(z.read(name))
    for e in root.iter():
        e.tag = e.tag.rsplit('}', 1)[-1]
    return root


def get(node, key, default=''):
    return node.get(key, default) if node is not None else default


def yes(v):
    return v in ('1', 'true', 'on')


def transform(xf, parent):
    """从子坐标系到幻灯片。普通形状以单位正方形为起点。"""
    off, ext = xf.find('off'), xf.find('ext')
    a, b = xf.find('chOff'), xf.find('chExt')
    x, y = float(get(off, 'x', 0)), float(get(off, 'y', 0))
    w, h = float(get(ext, 'cx', 0)), float(get(ext, 'cy', 0))
    u, v = float(get(a, 'x', 0)), float(get(a, 'y', 0))
    p, q = float(get(b, 'cx', 1)) or 1, float(get(b, 'cy', 1)) or 1
    ang = radians(float(xf.get('rot', 0)) / 60000)
    c, s = cos(ang), sin(ang)
    dx = -w if yes(xf.get('flipH')) else w
    dy = -h if yes(xf.get('flipV')) else h

    def project(i, j):
        rx, ry = dx * ((i - u) / p - .5), dy * ((j - v) / q - .5)
        return parent(x + w/2 + rx*c - ry*s, y + h/2 + rx*s + ry*c)
    return project


def color(node):
    if node is None:
        return '-'
    if node.find('noFill') is not None:
        return 'none'
    fill = node.find('solidFill')
    if fill is None or not len(fill):
        return '-'
    v = fill[0].get('val', '?')
    return '#' + v if fill[0].tag == 'srgbClr' else v


def text_info(obj):
    chunks, sizes = [], Counter()
    for body in obj.iter('txBody'):
        for p in body.findall('p'):
            lvl = int(get(p.find('pPr'), 'lvl', 0)) + 1
            default = (get(p.find('pPr/defRPr'), 'sz') or
                       get(body.find(f'lstStyle/lvl{lvl}pPr/defRPr'), 'sz') or
                       get(body.find('lstStyle/defPPr/defRPr'), 'sz'))
            for run in p:
                word = run.findtext('t', '')
                n = len(''.join(word.split()))
                if n:
                    chunks.append(word)
                    sz = get(run.find('rPr'), 'sz') or default
                    if sz:
                        sizes[float(sz)/100] += n
            chunks.append(' ')
    return ' '.join(''.join(chunks).split()), sizes


def objects(tree, parent, skipped):
    for o in tree:
        if o.tag not in ('sp', 'pic', 'graphicFrame', 'cxnSp', 'grpSp', 'contentPart'):
            continue
        nv = o.find('./*/cNvPr')
        if yes(get(nv, 'hidden')):
            continue
        xf = o.find('xfrm' if o.tag == 'graphicFrame' else
                    'grpSpPr/xfrm' if o.tag == 'grpSp' else 'spPr/xfrm')
        if o.tag == 'grpSp':
            yield from objects(o, transform(xf, parent) if xf is not None else parent, skipped)
            continue
        if xf is None or xf.find('off') is None or xf.find('ext') is None:
            skipped.append(get(nv, 'id', '?'))
            continue
        pos = transform(xf, parent)
        start, end = pos(0, 0), pos(1, 1)
        xs, ys = zip(start, end, pos(1, 0), pos(0, 1))
        x, y = min(xs), min(ys)
        w, h = max(xs)-x, max(ys)-y
        kind = o.tag
        geom = get(o.find('spPr/prstGeom'), 'prst', 'shape')
        if kind == 'graphicFrame':
            kind = 'table' if o.find('.//tbl') is not None else (
                'chart' if o.find('.//chart') is not None else 'graphic')
        if kind == 'sp':
            kind = geom
        if kind == 'cxnSp' or geom in ('line', 'lineInv'):
            kind = 'line'
        if geom == 'lineInv':
            start, end = pos(0, 1), pos(1, 0)
        txt, sizes = text_info(o)
        ln = o.find('spPr/ln')
        width = get(ln, 'w')
        arrows = [get(o.find('spPr/ln/'+t), 'type', 'none') for t in ('headEnd', 'tailEnd')]
        yield dict(id=get(nv, 'id', '?'), name=get(nv, 'name'), kind=kind,
                   x=x, y=y, w=w, h=h, mid=y+h/2, start=start, end=end,
                   body=o.find('txBody'), placeholder=get(o.find('./*/nvPr/ph'), 'type'),
                   text=txt, sizes=sizes, fill=color(o.find('spPr')), ink=color(ln),
                   table=o.find('.//tbl') if kind == 'table' else None,
                   stroke=float(width)/12700 if width else None, arrows=arrows,
                   dash=get(o.find('spPr/ln/prstDash'), 'val'), geom=geom,
                   linked=any(o.find('.//'+k) is not None for k in ('stCxn', 'endCxn')))


def horizontal_chains(items):
    """至少三个近等宽框沿同一水平线由同向直箭头接合。仅提示复核。"""
    boxes = [o for o in items if o['kind'] in ('rect','roundRect','shape')
             and o['w'] >= 38 and 17 <= o['h'] <= 150
             and (o['text'] or o['fill'] not in ('-', 'none') or o['ink'] not in ('-', 'none'))]
    edges = {}
    for l in items:
        if l['kind'] != 'line' or l['h'] > 6 or l['w'] < 6 or l['arrows'].count('none') != 1:
            continue
        if l['geom'].startswith(('bent', 'curved')):
            continue
        a, b = l['start'], l['end']
        if l['arrows'][0] != 'none':
            a, b = b, a
        right = a[0] < b[0]
        def nearest(pt, right_edge):
            candidates = [(abs(o['x']+o['w']*right_edge-pt[0]), i) for i,o in enumerate(boxes)
                          if abs(o['mid']-pt[1]) <= min(10, o['h']/3)]
            d, i = min(candidates, default=(999, None))
            return i if d <= 12 else None
        i, j = nearest(a, right), nearest(b, not right)
        if i is not None and j is not None and i != j:
            if .83 <= boxes[i]['w']/boxes[j]['w'] <= 1.20:
                edges[(i, right)] = j
    rows = []
    for (i, direction), j in edges.items():
        if (j, direction) in edges and not any(abs(boxes[j]['mid']-y)<12 for y in rows):
            rows.append(boxes[j]['mid'])
    return sorted(round(y) for y in rows)


def measure(items, top, bottom):
    # 文字框、图片、图表、表格用于估计投影范围。排除未写字的框、细线和整页背景图。
    ink = [o for o in items if (o['text'] or o['kind'] in ('pic','chart','table','graphic'))
           and o['kind'] != 'line' and not (o['kind']=='pic' and o['w']>=1200 and o['h']>=650)]
    if not ink:
        return '无可测正文对象'
    spans = sorted((max(o['y'],top),min(bottom,o['y']+o['h'])) for o in ink)
    lo = hi = spans[0][0]
    gap = 0
    for y, end in spans:
        gap = max(gap, y-hi)
        hi = max(hi, end)
    left = min(o['x'] for o in ink)
    right = max(o['x']+o['w'] for o in ink)
    sizes = Counter()
    for o in ink:
        sizes.update(o['sizes'])
    fonts = '/'.join(f'{pt:g}' for pt,_ in sizes.most_common(3)) or '-'
    chars = sum(len(''.join(o['text'].split())) for o in ink)
    return (f'{right-left:.0f}×{hi-lo:.0f}  空带上/内/下={lo-top:.0f}/{gap:.0f}/{bottom-hi:.0f}'
            f'  字符={chars}  常用pt={fonts}')


def detail(o):
    label = o['text'] or o['name']
    shape = f"{o['x']:.1f},{o['y']:.1f} {o['w']:.1f}×{o['h']:.1f}"
    if o['kind'] == 'line':
        a, b = o['start'], o['end']
        head, tail = o['arrows']
        shape = f'({a[0]:.1f},{a[1]:.1f}){head}—{tail}({b[0]:.1f},{b[1]:.1f})'
        if o['geom'].startswith(('bent','curved')):
            shape += ' ' + o['geom']
    sizes = '/'.join(f'{pt:g}' for pt in o['sizes'])
    if sizes:
        shape += f' {sizes}pt'
    if o['fill'] not in ('-', 'none'):
        shape += ' 填' + o['fill']
    if o['ink'] != 'none' and (o['ink'] != '-' or o['stroke']):
        width = f"{o['stroke']:.2f}" if o['stroke'] is not None else '?'
        shape += f" 线{o['ink']}/{width}pt {o['dash']}"
    print(f"  #{o['id']} {o['kind']} {shape}  {label}")


def divider(o, items):
    """定位旧版式中的具名分隔和较长灰色素线或矩形。避开已绑定的连接线和可识别的图内标记。"""
    if o['text'] or o['linked'] or o['arrows'] != ['none','none'] or o['dash'] not in ('','solid'):
        return
    if o['kind'] not in ('line','rect','roundRect') or (o['stroke'] or 0)>1.8:
        return
    x, y, w, h = (o[k] for k in ('x','y','w','h'))
    named = re.search(r'分隔线|分栏线|分割线|layout[-_ ]between|(?:^|[-_ ])(?:divider|separator)(?:$|[-_ 0-9])',o['name'],re.I)
    if not ((w>=240 and h<=3) or (h>=150 and w<=3)
            or (named and min(w,h)<=3 and max(w,h)>=20)):
        return
    ink = o['ink'] if o['kind']=='line' or o['fill'] in ('none','-') else o['fill']
    if not named:
        if not re.fullmatch('#[0-9a-fA-F]{6}', ink):
            return
        rgb = bytes.fromhex(ink[1:])
        if max(rgb)-min(rgb)>54 or not 80<=max(rgb)<=249:
            return
    if re.search(r'坐标|网格|刻度|边界\s*\d*$|表格|表头|grid|axis|tick|boundary$',o['name'],re.I):
        return
    for box in items:  # 处于可见外框内的分格或贴边的轴线
        if box['kind'] not in ('rect','table','chart') or box['h']<18 or box['w']<18:
            continue
        if box['kind']=='rect' and box['ink'] in ('none','-'):
            continue
        if (box['x']-2<=x and box['y']-2<=y and x+w<=box['x']+box['w']+2
                and y+h<=box['y']+box['h']+2):
            return
    a, b = (x,y+h/2) if w>h else (x+w/2,y)
    c, d = (x+w,b) if w>h else (a,y+h)
    return f"#{o['id']}({a:.0f},{b:.0f})–({c:.0f},{d:.0f})"


def body_lines(items):
    """有明确字号的左对齐正文。只数显式分段或换行，不猜测主题继承的大小。"""
    for o in items:
        if (o['body'] is None or not o['sizes'] or o['kind'] not in ('rect','shape','txBox')
                or o['placeholder'] in ('title','ctrTitle','subTitle','dt','sldNum','ftr')
                or re.search(r'标题|图例|图注|刻度|坐标|^(?:peer-|legend|caption|title|subtitle|panel heading|axis|tick)',o['name'],re.I)):
            continue
        pt = o['sizes'].most_common(1)[0][0]
        lines = []
        for p in o['body'].findall('p'):
            if get(p.find('pPr'),'algn') in ('ctr','r'):
                continue
            text = ''.join('\n' if a.tag=='br' else a.findtext('t','') for a in p)
            lines.extend(s.strip() for s in text.splitlines() if s.strip())
        if lines:
            yield o,pt,lines


def review_space(items, prose, width, height, body_height):
    """折算到 1280×720，估计左侧题名右边或单栏的行长。不当作真实文字测量。"""
    if any((o['kind'] in ('pic','graphic','chart','table') and o['w']*o['h']>=42000)
           or (o['kind']=='line' and o['arrows']!=['none','none']) for o in items):
        return
    def em(s):
        return sum(1 if east_asian_width(c) in 'WF' else .27 if c.isspace() else .52 for c in s)
    groups = []
    for o,pt,lines in prose:
        sizes = [em(s) for s in lines]
        if max(sizes)>=11 and o['w']>=240 and o['fill'] in ('-','none','#FFFFFF'):
            groups.append((o,pt,sizes))
    if not 2<=sum(len(v) for _,_,v in groups)<=10:
        return
    # 允许一行单独的引言。多栏、同排图文或大字号页面不建议整体放大。
    main = max(groups,key=lambda g:sum(len(v) for o,_,v in groups if abs(o['x']-g[0]['x'])<=28))[0]
    x = main['x']
    if x>430 or any(o['x']>x+65 and o['w']>=90 for o in items):
        return
    column=[(o,pt,v) for o,pt,v in groups if abs(o['x']-x)<=28]
    if sum(len(v) for _,_,v in column)<2 or len(column)<len(groups)-1:
        return
    norm = 720*9525/height
    pts = [pt*norm for _,pt,_ in column]
    if min(pts)<10 or max(pts)>17 or max(pts)-min(pts)>2:
        return
    ink = max(max(v)*pt*12700*1280/width for _,pt,v in column)
    used = sum(len(v)*pt*norm*1.75 for _,pt,v in groups)
    if ink<=(1230-x)*.85 and used<=body_height*.62:
        ids = ', '.join('#'+o['id'] for o,_,_ in column)
        print(f"  字号与留白复核　{ids}　正文折算约 {max(pts):.1f} pt，行末和纵向可能有余量。"
              "试将同组正文一起放大并重排，复查最长行与分组间距。")


def review_stacked_text(items, prose):
    """只数显式分段、手动换行或独立文本框。长框和自动折行不代表多条陈述。"""
    rows = []
    for o,pt,lines in prose:
        if not 13 <= pt <= 22:
            continue
        n = 0
        for line in lines:
            han = len(re.findall('[㐀-鿿]',line))
            words = len(re.findall(r"[A-Za-z]+(?:[-'’][A-Za-z]+)*",line))
            if han+2*words >= 18 and (han>=6 or re.search('[a-z]{3}',line)):
                n += 1
        if n:
            rows.append((o,pt,n))

    tables = [o for o in items if o['kind']=='table' and o['w']>=800]
    rows.sort(key=lambda v:v[0]['y'])
    for i,(first,pt,_) in enumerate(rows):
        # 同栏从上到下，允许一张宽表隔开上下说明。排除紧贴图中各行的短标签。
        ids, count, end, across = [], 0, first['y'], False
        for o,size,n in rows[i:]:
            if abs(o['x']-first['x'])>26 or abs(size-pt)>2 or o['y']<end-8:
                continue
            if o['y']-end>56:
                if len(tables)!=1 or across:
                    break
                t=tables[0]
                if not (-8<=t['y']-end<=80 and -8<=o['y']-t['y']-t['h']<=80
                        and abs(t['x']-first['x'])<=60):
                    break
                across=True
            ids.append('#'+o['id'])
            count += n
            end=o['y']+o['h']
        if count>=4:
            where='宽表上下' if across else '正文中'
            print(f"  逐行罗列复核　{', '.join(ids)}　{where}有 {count} 行相近的长说明。"
                  "核对能否把变化和条件直接标在相应对象、时刻或数据旁。")
            return


def review_content(items):
    lines = [p for o in items if (p:=divider(o,items))]
    prose = []
    for o in items:
        s = o['text']
        if not s or o['kind'] in ('table','chart','graphic','line'):
            continue
        han = len(re.findall(r'[㐀-鿿]',s))
        words = len(re.findall(r"[A-Za-z]+(?:[-'’][A-Za-z]+)*",s))
        if han+2*words>=28 and (han>=6 or re.search('[a-z]{3}', s)):
            prose.append((len(s),o['id'],s))
    print(f'  分隔候选 {len(lines)} 条', *lines)
    print(f'  较长文本框 {len(prose)} 个', *[f"#{i} {s[:44]}{'…' if n>44 else ''}"
          for n,i,s in sorted(prose, reverse=True)[:3]])


def peer_styles(items):
    """识别示例标题和常见中文窄侧题。不会把技术分格和普通无底图注当作分隔。"""
    modes = set()
    for o in items:
        if not o['text']:
            continue
        named = re.match(r'^peer-(side|top|rows|caption)/', o['name'], re.I)
        if named:
            modes.add(named[1].lower())
        elif (o['kind'] in ('rect', 'shape', 'txBox') and 20 <= o['w'] <= 68
              and o['h'] >= max(90, 2.5 * o['w'])
              and o['fill'] not in ('-', 'none') and o['ink'] in ('-', 'none')
              and re.fullmatch(r'[一-鿿]{2,}', ''.join(o['text'].split()))):
            modes.add('side')
    return tuple(sorted(modes))


PEER_LABELS = {'side':'竖排侧题', 'top':'上方横题', 'rows':'左侧横题', 'caption':'图下题注'}


def dashed_grid(table):
    """只看原生表格明确设置的边线，不猜测主题边框。"""
    def edge(cell, side):
        line = cell.find('tcPr/ln'+side)
        if color(line) not in ('-', 'none') and line.get('w') != '0':
            return get(line.find('prstDash'), 'val', 'solid')

    body = [row.findall('tc') for row in table.findall('tr')[1:]]
    if len(body) < 2 or len(body[0]) < 2 or any(len(r) != len(body[0]) for r in body):
        return False
    if not all(edge(row[0], 'L') and edge(row[-1], 'R') and
               all(edge(a, 'R') or edge(b, 'L') for a,b in zip(row,row[1:])) for row in body):
        return False
    return all((edge(a, 'B') or edge(b, 'T')) in ('dash','sysDash','lgDash','dot','sysDot')
               for upper,lower in zip(body,body[1:]) for a,b in zip(upper,lower))


def review_notes(items):
    """连同正文范围外的页脚一起看。只提示整框小字，不按单个上下标判断。"""
    tables = [o for o in items if o['kind'] == 'table']
    figures = tables + [o for o in items if o['kind'] in ('pic','chart') and o['w'] >= 180]
    labels = [o for o in items if o['text'] and o['kind'] not in ('table','chart','graphic','line')]
    for o in labels:
        s = o['text']
        n = len(''.join(s.split()))
        if n < 4 or sum(c for pt,c in o['sizes'].items() if pt <= 12.5) < .7*n:
            continue
        below = any(-4 <= o['y']-f['y']-f['h'] <= 60 and
                    o['x'] < f['x']+f['w'] and f['x'] < o['x']+o['w'] for f in figures)
        if not below and o['mid'] < 620:
            continue
        if (re.match(r'^(?:[数据资料]*来源|出处|图源|注[释：: 0-9]|说明|摘自|参考|[*†‡]|'
                     r'(?:sources?|notes?|refs?|adapted from)\b)', s, re.I)
                or (n >= 16 and re.search(r'[，。；,;]', s) and len(re.findall('[一-鿿A-Za-z]', s)) >= 12)):
            pt = o['sizes'].most_common(1)[0][0]
            print(f"  小字注释复核　#{o['id']} {pt:g}pt　{s[:36]}　核对必要条件与出处，避免小字脚注。")
    for t in tables:
        if dashed_grid(t['table']):
            print(f"  表格线型复核　#{t['id']} 全列竖框与虚线分行，按内容考虑 C 灰白间行或 E 湖蓝表头。")
    if len(tables) != 1 or tables[0]['w'] < 800:
        return
    t = tables[0]
    sides = [o for o in labels if peer_styles([o]) == ('side',)
             and -5 <= o['y']-t['y']-t['h'] <= 120
             and any(0 <= p['x']-o['x']-o['w'] <= 80 and len(p['text']) >= 10
                     and o['y'] <= p['mid'] <= o['y']+o['h'] for p in labels)]
    if any(b['x']-a['x'] > 240 and abs(b['y']-a['y']) < 50 for a in sides for b in sides):
        print(f"  表下分栏复核　#{t['id']} 宽表下方并列竖题和说明，检查能否将解读贴近对应数据。")


def review_peer_page(page, modes):
    if len(modes) < 2:
        return
    names = '、'.join(PEER_LABELS[k] for k in modes)
    suggestion = ('同级标题请全页统一横排。' if 'side' in modes
                  else '同级标题请统一相对位置和样式。')
    print(f'  页内分隔复核　第 {page} 页可能混用{names}。{suggestion}核对图内标记与标题层级。')


def review_repetition(sequence):
    i = 0
    while i < len(sequence):
        first, modes = sequence[i]
        j = i + 1
        while j < len(sequence) and sequence[j] == (first+j-i, modes):
            j += 1
        if modes and j-i >= 3:
            names = '、'.join(PEER_LABELS[k] for k in modes)
            print(f'  分组复核　{first}–{sequence[j-1][0]} 页连续使用{names}。'
                  '对照和分步展示可保持布局，其他页面结合内容检查是否重复套用。')
        i = j


def inspect(path, pages, body, verbose, review=False):
    top, bottom = body
    with ZipFile(path) as z:
        root = xml(z, 'ppt/presentation.xml')
        rel = xml(z, 'ppt/_rels/presentation.xml.rels')
        refs = {r.get('Id'): posixpath.normpath(posixpath.join('ppt', unquote(r.get('Target')))).lstrip('/')
                for r in rel if r.get('Type','').endswith('/slide')}
        size = root.find('sldSz')
        width, height = int(size.get('cx')), int(size.get('cy'))
        def scale(x,y):
            return 1280*x/width, 720*y/height
        print(f'{path.name}　原尺寸 {width/914400:.2f}×{height/914400:.2f} 英寸。坐标折算 1280×720，正文按对象中心 y={top:g}..{bottom:g}。')
        print('空带按文字框及图表外接矩形估算。字号为文件原始 pt，按字符数排序。图内文字、母版和主题继承值不推测。')
        if verbose:
            print('详情包含页眉页脚。左上 x,y 宽×高。线端的 arrow 是开口箭头，none 为无箭头。')
        if review:
            print('分隔候选仅供定位。保留模板和技术线条，核对组名、题注与各组范围，避免靠横竖线切页。较长文本约含 28 个汉字或 14 个英文词，预览最长三框，排除原生表格和图表。')
        slides = root.findall('sldIdLst/sldId')
        if pages and max(pages)>len(slides):
            raise ValueError(f'总页数为 {len(slides)}，所选页码超出范围')
        sequence = []
        for n, node in enumerate(slides,1):
            if pages and n not in pages:
                continue
            key = next(v for k,v in node.attrib.items() if k.endswith('}id'))
            slide = xml(z, refs[key])
            skipped = []
            objs = list(objects(slide.find('cSld/spTree'),scale,skipped))
            active = [o for o in objs if top<=o['mid']<=bottom]
            kinds = Counter(o['kind'] for o in active)
            arrows = Counter(a for o in active for a in o['arrows'] if a!='none')
            arrow_counts = ','.join(f'{a}×{c}' for a,c in arrows.items()) or '-'
            outside = [o['id'] for o in objs if min(o['x'],o['y']) < -2 or
                       o['x']+o['w']>1282 or o['y']+o['h']>722]
            flags = []
            for key, values in [('近等宽横链y', horizontal_chains(active)), ('越界ID',outside), ('无坐标ID',skipped)]:
                if values:
                    flags.append(key+'='+','.join(map(str,values)))
            hidden = ' 隐藏' if slide.get('show') in ('false','0','off') else ''
            print(f"{n:02d}{hidden}  {measure(active,top,bottom)}"
                  f"  图/图表/表={kinds['pic']}/{kinds['chart']}/{kinds['table']}"
                  f"  线={kinds['line']}  箭头={arrow_counts}", *flags)
            if review:
                review_content(active)
                prose = list(body_lines(active))
                review_stacked_text(active, prose)
                review_space(active, prose, width, height, bottom-top)
                review_notes(objs)
                if not hidden:
                    modes = peer_styles(active)
                    review_peer_page(n, modes)
                    sequence.append((n, modes))
            if verbose:
                for obj in objs:
                    detail(obj)
        if review:
            review_repetition(sequence)


def page_selection(s):
    result = set()
    for spec in s.split(','):
        if not re.fullmatch('[1-9][0-9]*(-[1-9][0-9]*)?',spec):
            raise argparse.ArgumentTypeError('示例：--pages 2,5-7')
        parts = spec.split('-')
        first, last = int(parts[0]), int(parts[-1])
        if last<first or last>100000:
            raise argparse.ArgumentTypeError('页码范围错误')
        result.update(range(first,last+1))
    return result


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__,epilog='指标只用于同类页面比较。请渲染复核，工具不检测文本实际溢出、图内留白、遮挡、动画和折线中间节点。')
    parser.add_argument('pptx',type=Path)
    parser.add_argument('--pages',type=page_selection,help='按实际页序，含隐藏页，如 8,12,19-21')
    parser.add_argument('--body',nargs=2,type=float,metavar=('TOP','BOTTOM'),default=(96,656),help='正文区上下界，默认 96 656')
    parser.add_argument('--detail',action='store_true',help='列举每个可定位对象及线条端点')
    parser.add_argument('--review',action='store_true',help='提示字号与留白、正文长段与逐行罗列、页底或图表下方小字、表格线型与表下分栏、旧式分隔、同页混用及跨页重复的标题样式')
    args = parser.parse_args()
    if not 0<=args.body[0]<args.body[1]<=720:
        parser.error('正文区需满足 0 ≤ TOP < BOTTOM ≤ 720')
    try:
        inspect(args.pptx,args.pages,args.body,args.detail,args.review)
    except (OSError, KeyError, ValueError, BadZipFile, ET.ParseError) as e:
        parser.error(str(e))
