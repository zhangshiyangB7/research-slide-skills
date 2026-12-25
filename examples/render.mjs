// Run with Node 18+. The output directory must be empty or new.
import {mkdirSync,writeFileSync} from 'node:fs';
import {resolve,join} from 'node:path';
import {ink} from '../skills/research-figures/scripts/figures.mjs';
import {cellStyle} from '../skills/research-figures/scripts/table-styles.mjs';
import {svgCanvas} from '../skills/research-figures/scripts/svg.mjs';
import {peerHeading,typeTrial} from '../skills/research-ppt/references/transfer.mjs';
const dir=resolve(process.argv[2]||'rendered');
mkdirSync(dir,{recursive:true});
const cjk=process.env.CJK_FONT||({darwin:'Songti SC',win32:'SimSun'}[process.platform]||'Noto Serif CJK SC');
const latin=process.env.LATIN_FONT||(['darwin','win32'].includes(process.platform)?'Times New Roman':'Liberation Serif');
function page(file,title,lead){
  const {slide,render}=svgCanvas(), {box,line,rule}=ink(slide,{id:file,cjk,latin});
  let i=0;
  const key=()=>'p'+ ++i;
  const text=(str,x,y,w,h,pt=18,opt={})=>box(key(),str,x,y,w,h,{pt,...opt});
  const label=(str,x,y,w,h,pt=18,opt={})=>text(str,x,y,w,h,pt,{align:'left',...opt});
  const edge=(str,x,y,w,h,fill='white',opt={})=>text(str,x,y,w,h,18,{edge:'ink',fill,...opt});
  const arr=(...args)=>line(key(),...args);
  const bar=(...args)=>rule(key(),...args);
  const head=(str,x,y,w)=>label(str,x,y,w,46,21,{color:'navy',bold:true});
  label(title,54,20,1175,65,28,{color:'navy',bold:true});
  label(lead,55,91,1175,43,typeTrial('light')[0].body);
  const done=()=>writeFileSync(join(dir,file+'.svg'),render(title),{flag:'wx'});
  return {slide,text,label,edge,arr,bar,head,done};
}
{
  const {text,label,edge,arr,bar,head,done}=page('timing','同一段录音，何时能听到修改后的片段？',
    '在同一时刻提交试听请求。三种策略的区别在于何时暂停当前导出任务。');
  const warm={color:'brown'}, dark={color:'ink',weight:1.7}, t=332;
  head('导出策略',55,158,180);
  text('提交试听请求',t-120,158,240,46,18,warm);
  arr(568,182,897,182); label('时间',919,159,95,43);
  text('继续导出的位置',1000,158,226,46,18,{bold:true,color:'navy'});
  for (const [i,[name,start,action,where]] of [
    ['整段导出',798,'等整段结束','下一段录音'],
    ['分段导出',593,'等当前片段结束','下一片段'],
    ['可暂停导出',479,'暂停后试听','暂停处']
  ].entries()){
    const y=235+137*i;
    label(name,55,y,184,58,20);
    edge('',239,y,start-239,58,'#ECEEEF');
    text(i===2?'导出':'导出中',t+5,y,start-t-5,58);
    edge('试听',start,y,131,58,'green');
    if (i<2) {
      bar(t,y+74,start,y+74,{...dark,...warm});
      for (const x of [t,start]) bar(x,y+68,x,y+80,{...dark,...warm});
      text(action,(t+start)/2-156,y+80,312,40,16,warm);
    } else text(action,441,y+70,197,39,16,warm);
    if(i)edge(i===1?'导出下一片段':'从暂停处继续导出',start+131,y,963-start-131,58,'#ECEEEF');
    text(where,1005,y,215,58,19);
  }
  bar(t,207,t,574,{...warm,dash:true,weight:1.85});
  label('时序示意。色块只标明处理顺序，长度不代表实测耗时。',55,641,1150,44,18);
  done();
}
{
  const {text,label,edge,arr,bar,head,done}=page('relations','录音标注中的片段、版本与复核',
     '两位标注员独立处理同一片段。若两人判断不同，复核人需要同时查看原始片段和两份标签。');
  head('片段如何定位',55,157,550);
  const dark={color:'ink',weight:1.6};
  for (const [x,w,s] of [[55,146,'片段 1'],[201,263,'片段 2'],[464,157,'片段 3']])
    edge(s,x,246,w,56,x===201?'green':'white');
  for (const [x,v] of [[201,'起点'],[464,'终点']]){
    bar(x,235,x,312,dark); text(v,x-42,200,84,36,16);
  }
  arr(330,303,330,335);
  text('文件名与起止时刻共同确定片段',57,334,559,45,18);
  head('哪一版用于本次分析',55,413,570);
  edge('初稿',57,493,135,55); edge('修订稿',57,548,135,55,'green',{bold:true});
  arr(194,575,324,526);
  text('选取',183,489,111,37,16);
  edge('本次结果',325,496,188,59,'#ECEEEF');
  label('保留初稿，以便追溯修订过程。',55,627,586,45,18);
  head('标签不一致时由谁复核',700,157,540);
  edge('片段 2',869,228,188,56,'green');
  arr(917,285,812,349); arr(1009,285,1117,349);
  edge('标注员 A',704,350,209,59,'#ECEEEF'); edge('标注员 B',1013,350,209,59,'#ECEEEF');
  arr(811,410,918,503); arr(1118,410,1008,503);
  text('标签 A',707,428,117,42,17);text('标签 B',1105,428,117,42,17);
  edge('复核人',862,504,202,60,'amber');
  arr(963,565,963,611);
  text('记录最终标签及判定依据',726,617,473,52,19);
  done();
}
{
  const {text,bar,head,done}=page('tables','按查读方式安排表格','以下用虚构的录音片段说明两种排法，时刻仅用于演示。');
  const rows=[['录音片段','开始时刻','结束时刻','复核人'],['片段 A','00:05','00:12','甲'],['片段 B','00:12','00:24','乙'],['片段 C','00:24','00:39','甲']];
  for (const [kind,base,title] of [['C',146,'C   横向核对起止时刻'],['E',422,'E   按片段查找复核人']]) {
    head(title,56,base,1124);
    const x=[55,329,645,961,1225],h=49;
    // Paint the cells first, then draw each shared line once.
    for (let pass=0;pass<2;pass++) rows.forEach((row,r)=>row.forEach((v,c)=>{
      const a=cellStyle(kind,r,c,4,4),l=x[c],u=x[c+1],y=base+55+r*h;
      const q=(s,...p)=>{if(s.width)bar(...p,{weight:s.width,color:s.fill});};
      if(!pass) text(v,l,y,u-l,h,18,{fill:a.fill,bold:a.bold,color:a.color});
      else {
        q(a.borders.top,l,y,u,y); q(a.borders.left,l,y,l,y+h);
        if (r===3) q(a.borders.bottom,l,y+h,u,y+h);
      }
    }));
  }
  done();
}
{
  const {slide,text,label,edge,arr,bar,done}=page('side','如何复核一段录音的标注',
    '先核对两人听到的片段，再依据两份独立标注确定是否需要复核。');
  for (const [k,s,y] of [['clip','核对片段',181],['check','复核标签',438]])
    peerHeading(slide,k,s,55,y,52,198,{cjk,latin,mode:'side',pt:21});
  label('原始录音',155,167,230,44);
  for(const [x,w,v] of [[155,112,'…'],[267,188,'片段 2'],[455,112,'…']])
    edge(v,x,227,w,69,x===267?'green':'white');
  for (const [x,v] of [[267,'开始'],[455,'结束']]) {
    bar(x,214,x,311,{color:'ink',weight:1.8});
    text(v,x-54,316,108,43,18);
  }
  arr(569,263,698,263); text('核对',566,211,130,46);
  edge('文件名及起止时刻',700,226,298,74,'#ECEEEF');
  text('两人使用\n同一段录音',1025,204,197,116,20);
  edge('标签 A',155,439,133,61); edge('标签 B',155,562,133,61);
  arr(289,469,418,516); arr(289,593,418,552);
  edge('是否一致',419,498,159,72,'#ECEEEF');
  arr(579,515,773,464); arr(579,553,773,602);
  text('一致',600,438,114,44,18); text('不一致',570,585,139,44,18);
  edge('采用共同标签',774,434,258,60,'green'); edge('交给复核人',774,573,258,60,'amber');
  done();
}
