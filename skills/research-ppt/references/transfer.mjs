// Examples for 1280 × 720. Keep existing titles and technical content. No page dividers.
import {ink} from '../../research-figures/scripts/figures.mjs';
// Values are paired trials, not a fit guarantee. Use actual rendered bounds for selection.
export function typeTrial(density='normal',height=720) {
  const profiles = {light:[20,22,17],normal:[18,20,16],dense:[16,18,14]};
  if(!Object.hasOwn(profiles,density) || !(height>0 && Number.isFinite(height)))
    throw new RangeError('Use light, normal or dense and a positive slide height in px');
  return [0,2].map(step=>{
    const [body,heading,label]=profiles[density].map(pt=>Math.round((pt+step)*height/360)/2);
    return {body,heading,label};
  });
}
// Geometry below is tuned to the original examples only.
const title={pt:27,bold:true,align:'left',color:'navy'};
const sub={...title,pt:18};
const text={pt:16,align:'left'};
const node={edge:'ink',pt:15};
const note={pt:13.5,color:'sub'};

// One editable heading for each independent block. Size the box against its own content.
// Decide once for all peer headings on the slide, including different rows.
// Pass the available side area before choosing final positions. Measure the render too.
function fitsSide({label,h,w=Infinity,pt=16}) {
  const em=pt*4/3;
  return typeof label==='string' && /^\p{Script=Han}+$/u.test(label)
    && Number.isFinite(h) && Number.isFinite(pt) && pt>0
    && h>=em*(1.25*[...label].length+1) && w>=1.35*em;
}
export function peerPageMode(items,{sharedExhibit=false}={}) {
  // A single exhibit and its observations do not form independent peer blocks.
  if(sharedExhibit || items.length<2) return null;
  return items.every(fitsSide) ? 'side' : 'top';
}

// Apply the same mode to every peer. For a two-line heading pass \n.
export function peerHeading(slide,key,label,x,y,w,h,{
  mode='top',pt=16,fill='#EDF4F7',color='navy',cjk='Songti SC',latin='Times New Roman',font
}={}) {
  if(mode===null) return null;
  if(!['side','top','rows','caption'].includes(mode) ||
     typeof label!=='string' || !label.trim() ||
     ![x,y,w,h,pt].every(Number.isFinite) || Math.min(w,h,pt)<=0) throw Error('Invalid heading');
  const vertical=mode==='side';
  if(vertical && !fitsSide({label,h,w,pt})) {
    throw Error('Use horizontal headings for all peer blocks on this slide. Keep words intact.');
  }
  const {box}=ink(slide,{id:'peer-'+mode,cjk,latin});
  const words=vertical ? [...label].join('\n') : label;
  return box(key,words,x,y,w,h,{pt,bold:true,color,font,fill:mode==='caption'?'none':fill});
}


// Reserve a brace for a parent and its subordinate items.
export function groupBrace(slide,key,x,y,w,h,{under=false,color='#244F66',weight=1.85}={}) {
 if (![x,y,w,h,weight].every(Number.isFinite)||Math.min(w,h,weight)<=0) throw Error('Invalid brace size');
 const a=under?h:w,b=under?w:h, mid=b/2;
 const f=(u,v)=>under ? {x:v,y:a-u} : {x:u,y:v};
 const move=(u,v)=>({moveTo:f(u,v)});
 const line=(u,v)=>({lineTo:f(u,v)});
 function curve(i,j,k,l,u,v) {
   const p=f(i,j),q=f(k,l);
   return {cubicBezTo:{x1:p.x,y1:p.y,x2:q.x,y2:q.y,...f(u,v)}};
 }
 const r=Math.min(a*.86,b*.105);
 const commands=[move(a,0),curve(.53*a,0,.5*a,.21*r,.5*a,r),
   line(.5*a,mid-r),curve(.5*a,mid-.18*r,.42*a,mid,0,mid),
   curve(.42*a,mid,.5*a,mid+.18*r,.5*a,mid+r),
   line(.5*a,b-r),curve(.5*a,b-.21*r,.53*a,b,a,b)];
 return slide.shapes.add({name:key,geometry:'custom',position:{left:x,top:y,width:w,height:h},
    line:{style:'solid',width:weight,fill:color},fill:'none',customPaths:[{width:w,height:h,commands}]});
}

export function annotationSlide(slide,{captions=false,letters=captions}={}) {
  const {box}=ink(slide,{id:'annotation'});
  const left=ink(slide,{id:'clip',x:0,y:captions?-2:33});
  const right=ink(slide,{id:'review',x:10,y:captions?-35:12});
  box('title','Independent annotation of audio clips',55,27,1166,59,title);
  box('blind','Both reviewers receive the same clip without seeing each other’s labels.',56,94,1154,42,{...text,pt:18});

  {
    const {box,line,rule}=left;
    // A file with a selected interval. The ticks are the actual clip boundaries.
    box('source','Source recording',57,257,365,33,{...note,align:'left'});
    box('clip1','Clip 1',57,300,119,50,{...node,fill:'white'});
    box('clip2','Clip 2',176,300,175,50,{...node,fill:'green',bold:true});
    box('rest','…',351,300,69,50,node);
    rule('start',176,289,176,361,{color:'ink',weight:1.7});
    rule('end',351,289,351,361,{color:'ink',weight:1.7});
    box('startText','Start',130,363,92,30,note);
    box('endText','End',312,363,78,30,note);
    line('play',264,352,264,427);
    box('check','Check playback',173,429,182,47,{...node,fill:'blue'});
    box('save','Save the file ID and both timestamps.',55,497,417,39,{...text,align:'center'});
  }
  {
    const {box,line}=right;
    box('clip','Clip 2',489,330,109,50,{...node,fill:'green',bold:true});
    box('reviewA','Reviewer A',673,258,154,48,{...node,fill:'amber'});
    box('reviewB','Reviewer B',673,404,154,48,{...node,fill:'amber'});
    line('assignA',599,345,672,282);
    line('assignB',599,365,672,428);
    line('submitA',829,282,951,336);
    line('submitB',829,428,951,375);
    box('labelA','Label A',831,258,115,32,note);
    box('labelB','Label B',831,420,115,32,note);
    box('match','Agree?',953,327,109,56,{...node,fill:'grey',bold:true});
    line('same',1007,326,1007,276);
    box('yes','Yes',1019,282,54,27,{...note,align:'left'});
    box('retain','Keep the shared label',891,232,233,43,{...text,pt:15,align:'center',bold:true});
    line('different',1007,384,1007,457);
    box('no','No',1034,393,58,29,{...note,align:'left'});
    box('arbitrate','Third reviewer',919,459,177,48,{...node,fill:'amber'});
    box('inputs','Clip and both labels',1034,421,192,29,{...note,align:'left'});
    box('record','Record the decision and rationale.\nKeep both original labels.',816,518,383,75,{...text,pt:15,align:'center'});
  }

  // Both are peers. Keep the headings close to their own diagrams.
  const a=(letters?'(a)  ':'')+'Fix the clip boundaries';
  const b=(letters?'(b)  ':'')+'Compare the two labels';
  if(captions) {
    peerHeading(slide,'prepare',a,40,583,401,47,{mode:'caption',pt:18});
    peerHeading(slide,'compare',b,499,583,694,47,{mode:'caption',pt:18});
  } else {
    peerHeading(slide,'prepare',a,56,162,letters?295:263,42,{pt:18});
    peerHeading(slide,'compare',b,499,162,letters?307:275,42,{pt:18});
  }
}

