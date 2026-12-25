#!/usr/bin/env python3
"""只读比较两份 PPTX 中同页的可编辑文字。适合保留原文的样式修改。"""
import argparse
from collections import Counter
import posixpath
import sys
from urllib.parse import unquote
import xml.etree.ElementTree as ET
from zipfile import BadZipFile, ZipFile

sys.dont_write_bytecode = True
from inspect_pptx import page_selection, xml


def slide_paths(z):
    slides = xml(z, 'ppt/presentation.xml').findall('sldIdLst/sldId')
    rel = xml(z, 'ppt/_rels/presentation.xml.rels')
    refs = {r.get('Id'): posixpath.normpath(posixpath.join('ppt', unquote(r.get('Target')))).lstrip('/')
            for r in rel if r.get('Type', '').endswith('/slide')}
    return [refs[next((v for k, v in node.attrib.items() if k.endswith('}id')), None)]
            for node in slides]


def labels(z, path):
    tree = xml(z, path).find('cSld/spTree')
    # 每个文本体单独计数，包括组内对象、无显式坐标的占位符及表格单元格。
    words = (''.join(t.text or '' for t in body.iter('t')) for body in tree.iter('txBody'))
    return Counter(''.join(word.split()) for word in words if word.strip())


def compare(before, after, pages=None):
    with ZipFile(before) as a, ZipFile(after) as b:
        old, new = slide_paths(a), slide_paths(b)
        n = min(len(old), len(new))
        if pages and max(pages) > n:
            raise ValueError(f'页码超出范围，两份文件分别为 {len(old)}、{len(new)} 页')
        changed = False
        if len(old) != len(new):
            print(f'页数变化 {len(old)} → {len(new)}，只比较同页码，需确认对应关系。')
            changed = pages is None
        chosen = sorted(pages) if pages else range(1, n+1)
        count = 0
        for i in chosen:
            x, y = labels(a, old[i-1]), labels(b, new[i-1])
            count += sum(x.values())
            if x != y:
                changed = True
                print(f'第 {i} 页文字差异')
                for mark, delta in [('-', x-y), ('+', y-x)]:
                    for label, num in sorted(delta.items()):
                        print(f'  {mark} {num}× {label}')
        print(f'已查 {len(chosen)} 页，原稿 {count} 个非空文本体。' +
              ('发现差异。' if changed else '可比较范围内未发现差异。'))
        return int(changed)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('before')
    parser.add_argument('after')
    parser.add_argument('--pages', type=page_selection, help='实际页序，含隐藏页，如 8,12,19-21')
    args = parser.parse_args()
    print('每个文本框或单元格合并文本片段，忽略空白和同页文本框的排列顺序，保留重复次数、大小写、数字和符号。')
    print('不比对截图、母版、图表数据及备注。拆并文本框会报差异。请看渲染图核对文字归属和连线关系。')
    try:
        sys.exit(compare(args.before, args.after, args.pages))
    except (OSError, KeyError, ValueError, BadZipFile, ET.ParseError) as exc:
        parser.error(str(exc))
