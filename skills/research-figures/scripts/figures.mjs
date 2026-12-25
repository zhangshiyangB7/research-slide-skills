// Local editable drawing helpers for a compatible Presentation slide. No files or external imports.
// Coordinate units are px at 96 dpi. Font inputs are pt. See references/motifs.md.
export const palette = {
  ink:'#161A1C', sub:'#454B4E', navy:'#143E59', rule:'#899EA8', soft:'#AAB8BE',
  green:'#E6F1DB', grey:'#DADADA', blue:'#C8E8F2', amber:'#FFE3B2', pink:'#FADBDF',
  red:'#B53E42', teal:'#087B70', brown:'#99531E', cream:'#FCE6D4', white:'#FFFFFF',
};
const east=/[\p{Script=Han}\u3000-\u303f\uff01-\uff60“”‘’《》、]/u;
const clear={fill:'none',width:0,style:'solid'};
function runs(line,opt){
  const out=[];
  for(const c of line){
    const face=opt.font||(east.test(c)? opt.cjk:opt.latin);
    if(out.at(-1)?.style.typeface===face) out.at(-1).run+=c;
    else out.push({run:c,style:{typeface:face,fontSize:opt.pt+'pt',bold:!!opt.bold,color:opt.color}});
  }
  return out;
}
export function ink(slide, {x=0,y=0,scale=1,id='fig',cjk='Songti SC',latin='Times New Roman',
                            colors={},adjust={},labelPt=18}={}){
  const pal={...palette,...colors}, objects={}, color=c=>pal[c]||c;
  if(!(Number.isFinite(scale)&&scale>0))throw Error('Invalid scale');
  const position=(l,t,w,h)=>({left:x+l*scale,top:y+t*scale,width:w*scale,height:h*scale});
  function box(key,txt,l,t,w,h,opts={}){
    const a={fill:'none',edge:'none',weight:1.7,pt:labelPt,align:'center',color:'ink',cjk,latin,...opts,...adjust[key]};
    [l,t,w,h]=a.rect||[l,t,w,h];
    if(!(w>0&&h>0))throw Error('Bad box '+key);
    const obj=slide.shapes.add({name:id+'/'+key,geometry:'rect',position:position(l,t,w,h),fill:color(a.fill),
      line:a.edge==='none'?clear:{style:a.dash?'dashed':'solid',fill:color(a.edge),width:a.weight*scale}});
    if(txt!=null&&txt!==''){
      const font={...a,pt:Math.round(a.pt*scale*100)/100,color:color(a.color)};
      obj.text=String(txt).split(/\r?\n/).map(s=>({runs:runs(s,font),spaceAfter:0,spaceBefore:0}));
      obj.text.style={alignment:a.align,verticalAlignment:'middle',autoFit:'none',wrap:'none',
        insets:{left:0,top:0,right:0,bottom:0}};
    }
    return objects[key]=obj;
  }
  // Use actual start/end points so two paths can touch different rows of one object.
  function line(key,a,b,c,d,opts={}){
    const o={color:'ink',weight:1.95,arrow:true,...opts,...adjust[key]};
    [a,b,c,d]=o.points||[a,b,c,d];
    if(a===c&&b===d)throw Error('Zero-length line '+key);
    const p=position(Math.min(a,c),Math.min(b,d),Math.abs(a-c),Math.abs(b-d));
    const end={type:'arrow',length:'med',width:'med'};
    return objects[key]=slide.shapes.add({name:id+'/'+key,geometry:'connector',kind:'straight',cap:'flat',
      position:{...p,horizontalFlip:a>c,verticalFlip:b>d},line:{style:o.dash?'dashed':'solid',fill:color(o.color),width:o.weight*scale},
      head:o.start?end:{type:'none'},tail:o.arrow?end:{type:'none'}});
  }
  function rule(k,a,b,c,d,opts={}){return line(k,a,b,c,d,{color:'rule',weight:1.25,arrow:false,...opts})}
  return {box,line,rule,objects};
}

export const motifs={
  pause:[548,140,'field1 field2 field3 save action resume'],
  select:[530,155,'other chosen gate result'],
  exchange:[584,170,'input agent send receive peer'],
  shared:[350,278,'hub left right give accept target'],
  fields:[566,268,'actor input output group first second store param row1 row2'],
  interval:[570,112,'begin hold nested back finish span']
};
export function motif(slide,kind,labels,options={}){
  if(!Object.hasOwn(motifs,kind))throw Error('Unknown motif '+kind);
  const required=motifs[kind][2].split(' ');
  const missing=required.filter(k=>!String(labels[k]??'').trim());
  if(missing.length)throw Error('Missing labels for '+kind+' '+missing.join(', '));
  // Fixed motif dimensions use a compact local type scale. Enlarge the motif as a whole.
  const {box,line,rule,objects}=ink(slide,{id:kind,labelPt:13.5,...options});
  const cell=(k,...p)=>box(k,labels[k],...p);
  const note=(k,l,t,w,h,o={})=>{if(labels[k])cell(k,l,t,w,h,{pt:13,color:'ink',...o})};
  const edge={edge:'ink'}, faint={dash:true,weight:1.5}, black={color:'ink',weight:1.55};
  if(kind==='pause'){
    ['field1','field2','field3'].forEach((k,i)=>cell(k,10,16+27*i,66,27,{...edge,pt:13}));
    cell('save',113,12,141,36,{fill:'grey',pt:14});
    cell('resume',391,19,131,35,{fill:'grey',pt:14});
    cell('action',234,100,148,38,{fill:'green',pt:14});
    note('saved',98,49,162,27); note('where',362,57,184,27,{pt:13});
    if(options.boundary) rule('limit',186,87,441,87,faint);
    line('write',112,30,77,30); line('enter',255,30,291,99); line('return',315,99,390,28);
  }else if(kind==='select'){
    cell('other',17,18,68,34,edge); cell('chosen',17,52,68,34,{...edge,fill:'green',bold:true});
    note('why',0,90,192,29,{align:'left'}); note('operation',87,20,130,30,{pt:13,color:'ink'});
    if(options.boundary) rule('limit',215,6,215,146,faint);
    cell('gate',241,33,137,37,{fill:'grey',pt:14}); note('test',230,0,288,30,{align:'left'});
    cell('result',380,85,140,37,{fill:'grey',pt:14}); note('effect',260,123,262,28,{align:'right'});
    line('take',86,69,240,52); line('apply',379,52,445,84);
  }else if(kind==='exchange'){
    cell('input',69,4,177,28,{fill:'green'});
    note('context',260,4,320,28,{align:'left'}); note('via',158,32,232,25,{align:'left',pt:13});
    line('submit',153,33,109,57);
    box('frame',null,1,58,216,109,edge);
    cell('agent',2,59,214,25,{fill:'grey',bold:true});
    cell('send',3,84,212,35,{pt:13});
    if(options.rowDivider) rule('divider',2,119,216,119,faint);
    cell('receive',3,121,212,labels.detail?23:44,{pt:13});
    note('detail',3,144,212,22,{pt:13});
    note('role',422,50,160,30,{color:'ink',pt:13.5});
    cell('peer',440,82,139,57,{...edge,fill:'amber'});
    note('outgoing',221,63,214,28,{pt:13}); note('incoming',221,100,214,29,{pt:13});
    line('request',218,94,439,98); line('reply',439,132,218,144);
  }else if(kind==='shared'){
    box('frame',null,19,5,307,57,{...edge,fill:'blue'});
    cell('hub',20,6,305,labels.context?28:55,{pt:15,bold:true});
    note('context',20,34,305,26,{pt:13,color:'ink'});
    cell('give',48,76,123,33,{pt:13}); cell('accept',176,76,121,33,{pt:13});
    line('up',41,140,41,63); line('down',303,63,303,140);
    for(const [k,x] of [['left',12],['right',187]]){
      box(k+'Box',null,x,141,148,55,edge);
      cell(k,x+1,142,146,labels[k+'Info']?26:53,{bold:true});
      note(k+'Info',x+1,168,146,27,{fill:k==='left'?'grey':'green',pt:13,color:'ink'});
    }
    note('leftNote',0,202,115,30,{pt:13}); note('rightNote',236,202,114,30,{pt:13});
    line('a',117,197,144,238); line('b',233,197,206,238);
    cell('target',82,239,186,34,{...edge,fill:'amber'});
  }else if(kind==='fields'){
    cell('actor',16,25,178,68,edge);
    note('input',198,15,188,29); note('output',198,55,188,26,{color:'red'});
    box('source',null,1,118,203,128,edge);
    cell('group',2,119,201,34,{fill:'blue'});
    rule('rowTop',1,153,204,153,black); rule('rowBottom',1,199,204,199,black);
    cell('first',2,154,201,44,{bold:true}); cell('second',2,200,201,45,{bold:true});
    note('store',376,0,177,30,{color:'ink',pt:14});
    box('column',null,389,31,151,229,edge);
    for(const [k,y,h] of [['param',46,44],['row1',160,37],['row2',220,40]]){
      cell(k,390,y,149,h,{fill:'green'});
      rule(k+'Top',389,y,540,y,black); if(y+h<260)rule(k+'End',389,y+h,540,y+h,black);
    }
    line('read',388,52,195,52); line('update',195,84,388,84,{color:'red'});
    line('write1',205,174,388,186,{color:'red'}); line('write2',205,222,388,239,{color:'red'});
  }else if(kind==='interval'){
    const xs=options.cuts||[2,108,218,332,442,554];
    if(xs.length!==6||xs.some((v,i)=>!Number.isFinite(v)||v<0||v>558||(i&&v<=xs[i-1])))throw Error('Check cuts');
    const phases=['begin','hold','nested','back','finish'];
    phases.forEach((k,i)=>{
      const a=xs[i],w=xs[i+1]-a;
      note(k+'Info',a,0,w,25,{pt:13});
      cell(k,a,26,w,36,{fill:['grey','green','blue','green','grey'][i],pt:13});
    });
    xs.forEach((x,i)=>rule('t'+i,x,22,x,69,black));
    line('time',xs[0],62,564,62);
    const a=xs[1], b=xs[4], w=options.spanWidth||272;
    if(w+12>=b-a)throw Error('Span text slot too long for this interval');
    [a,b].forEach((x,i)=>{rule('tick'+i,x,70,x,85,black);rule('bracket'+i,x,85,(a+b+(i?w:-w))/2,85,black)});
    note('span',(a+b-w)/2,71,w,28,{pt:13,color:'ink'});
  }
  return objects;
}
