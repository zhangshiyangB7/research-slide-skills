import assert from 'node:assert/strict';
import {motifs,motif,ink} from '../skills/research-figures/scripts/figures.mjs';
import {svgCanvas} from '../skills/research-figures/scripts/svg.mjs';
import {cellStyle,styleTable} from '../skills/research-figures/scripts/table-styles.mjs';
import {typeTrial,peerPageMode,annotationSlide,groupBrace} from '../skills/research-ppt/references/transfer.mjs';

assert.deepEqual(typeTrial('light')[0],{body:20,heading:22,label:17});
assert.equal(typeTrial('normal',540)[1].body,15);
assert.throws(()=>typeTrial('unknown'),RangeError);
const peers=['采集','校验'].map(label=>({label,w:54,h:210,pt:21}));
assert.equal(peerPageMode(peers),'side');
assert.equal(peerPageMode(peers,{sharedExhibit:true}),null);
assert.equal(peerPageMode([...peers,{label:'Review ID',h:210}]),'top');
for(const kind of ['C','E']) {
  const data=Array.from({length:4},()=>Array.from({length:3},()=>({text:{}})));
  const table={rowCount:4,columnCount:3,getCell:(i,j)=>data[i][j]};
  styleTable(table,kind);
  assert.equal(data[0][0].fill,kind==='C'?'#FFFFFF':'#B9D5E9');
  assert.equal(data[2][1].fill,kind==='C'?'#EFEFEF':'#FFFFFF');
  assert.equal(data[1][0].borders.right.width,kind==='C'?0:1.15);
  for(let r=0;r<4;r++)for(let c=0;c<3;c++) {
    const b=data[r][c].borders;
    if (c) assert.deepEqual(data[r][c-1].borders.right,b.left);
    if (r) assert.deepEqual(data[r-1][c].borders.bottom,b.top);
  }
}
assert.throws(()=>cellStyle('D',0,0,2,2),RangeError);
for(const [kind,[w,h,keys]] of Object.entries(motifs)) {
  const {slide,render}=svgCanvas(w,h);
  const labels=Object.fromEntries(keys.split(' ').map(k=>[k,k]));
  motif(slide,kind,labels);
  const out=render();
  assert(!/NaN|undefined|Infinity/.test(out) && out.includes('<path'));
  for(const k of Object.keys(labels)) assert(out.includes('>'+k+'</tspan>'));
}
const {slide,render}=svgCanvas();
const {box,line}=ink(slide);
box('x','C & D < X',1,2,384,75);
assert(render().includes('font-size="24"'));
line('back',236,108,110,108);
groupBrace(slide,'subset',360,123,18,200);
const svg=render();
assert(svg.includes('&amp;') && svg.includes('&lt;') && svg.includes('M236 108 L110 108'));
for(const captions of [true,false]){
  const s=svgCanvas();
  annotationSlide(s.slide,{captions});
  const text=s.render();
  assert(text.includes('Reviewer A')&&text.includes('Reviewer B'));
}
console.log('PASS  6 motifs, SVG, font trials, heading modes and both table styles');
