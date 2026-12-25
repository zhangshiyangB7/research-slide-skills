// A small SVG target for ink(), motif(), peerHeading() and groupBrace().
// Units are 96 dpi px. Labels remain selectable text. No network or native bindings.
const esc = s => String(s).replace(/[<>&"']/g,c=>({
  '<':'&lt;','>':'&gt;','&':'&amp;','"':'&quot;',"'":'&apos;'
})[c]);
const num = n => {
  if (!Number.isFinite(n)) throw new TypeError('Invalid coordinate');
  return Number(n.toFixed(3));
};
const rgb = v => {
  if (!v || v==='none') return 'none';
  if (!/^#[a-f0-9]{6}$/i.test(v)) throw new TypeError('Use a six-digit hex color or none');
  return v;
};
function shape(o) {
  const {left:x,top:y,width:w,height:h,horizontalFlip:fx,verticalFlip:fy}=o.position;
  const l=o.line||{}, weight=num(l.width??0), stroke=rgb(l.fill);
  const line='stroke="'+stroke+'" stroke-width="'+weight+'"'+
    (l.style==='dashed'?' stroke-dasharray="6 6"':'');
  const g=['<g id="'+esc(o.name)+'">'];
  if (o.geometry==='connector') {
    const a=num(fx?x+w:x),b=num(fy?y+h:y),c=num(fx?x:x+w),d=num(fy?y:y+h);
    g.push('<path d="M'+a+' '+b+' L'+c+' '+d+'" fill="none" '+line+'/>');
    function arrow(u,v,k,j) {
      const r=Math.hypot(k-u,j-v), t=Math.min(r*.36,4.6*weight)/r;
      if (!(r>0)) throw new Error('Empty connector');
      const dx=(k-u)*t,dy=(j-v)*t;
      g.push('<path d="M'+num(u+dx-.43*dy)+' '+num(v+dy+.43*dx)+
        ' L'+u+' '+v+' L'+num(u+dx+.43*dy)+' '+num(v+dy-.43*dx)+
        '" stroke="'+stroke+'" stroke-width="'+weight+'" fill="none"/>');
    }
    if (o.head?.type==='arrow') arrow(a,b,c,d);
    if (o.tail?.type==='arrow') arrow(c,d,a,b);
  } else if (o.geometry==='custom') {
    for (const p of o.customPaths) {
      const d=p.commands.map(cmd=>{
        const c=cmd.cubicBezTo, t=cmd.moveTo||cmd.lineTo||c;
        const a=c?'C'+[c.x1,c.y1,c.x2,c.y2].map(num).join(' ')+' ':cmd.moveTo?'M':'L';
        return a+num(t.x)+' '+num(t.y);
      }).join(' ');
      g.push('<path transform="translate('+num(x)+' '+num(y)+')" d="'+d+'" fill="none" '+line+'/>');
    }
  } else if (o.geometry==='rect') {
    g.push('<rect x="'+num(x)+'" y="'+num(y)+'" width="'+num(w)+'" height="'+num(h)+
      '" fill="'+rgb(o.fill)+'" '+line+'/>');
  } else throw new Error('Unsupported shape type');
  const text=o.text;
  if (text?.length) {
    const align=text.style?.alignment||'center';
    const px=style=>parseFloat(style.fontSize)*96/72;
    const lead=1.22*Math.max(1,...text.flatMap(v=>v.runs.map(t=>px(t.style))));
    let v=y+h/2-(text.length-1)*lead/2+.285*lead;
    const anchor=align==='left'?'start':align==='right'?'end':'middle';
    const u=align==='left'?x:align==='right'?x+w:x+w/2;
    for(const row of text) {
      const spans=row.runs.map(({run,style:s})=>
        '<tspan font-family="'+esc(s.typeface)+', serif" font-size="'+num(px(s))+
        '" font-weight="'+(s.bold?'bold':'normal')+'" fill="'+rgb(s.color)+'">'+esc(run)+'</tspan>').join('');
      g.push('<text xml:space="preserve" x="'+num(u)+'" y="'+num(v)+'" text-anchor="'+anchor+'">'+spans+'</text>');
      v+=lead;
    }
  }
  return g.join('')+'</g>';
}

export function svgCanvas(width=1280,height=720) {
  if (!(width>0 && height>0)) throw new Error('Invalid dimensions');
  const list=[];
  const slide={shapes:{add(o){list.push(o); return o;}}};
  function render(title='') {
    return '<svg xmlns="http://www.w3.org/2000/svg" width="'+num(width)+'" height="'+num(height)+
      '" viewBox="0 0 '+num(width)+' '+num(height)+'">\n<title>'+esc(title)+
      '</title>\n<rect width="100%" height="100%" fill="#FFFFFF"/>\n'+list.map(shape).join('\n')+'\n</svg>\n';
  }
  return {slide,render};
}
