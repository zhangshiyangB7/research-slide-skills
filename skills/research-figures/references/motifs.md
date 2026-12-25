# 从原图取相对位置

有图可看时先看相近的定稿，再选一个局部。每个局部只负责一个关系。换题材时可以只借落点和距离。不要因为某个画法现成就添加原材料里没有的步骤。

## 六个可编辑局部

尺寸以 1280 × 720 画布的 px 表示，原点在局部左上。所有标签由本次任务传入。`ink` 新建框的主标签从 18 pt 开始，可传 `labelPt` 或给单个框传 `pt`。`motif` 中 13–15 pt 适配局部原始坐标，少字页应按可用宽高同步放大整图与字号，或用 `adjust` 调整文字、框和端点。不要将局部初始字号当成全页标准。旁注默认留空，缺少必要的条件或解释时再加。粗体处是关键关系。核对方向和字段数。原图中有分界而当前情境没有时，省去这条线。

|局部与尺寸|关键位置|必填标签，从左至右按含义列出|可选旁注|
|---|---|---|---|
|`pause` 548×140|**存档和继续在上，接手者在下**。三字段共边。写入向左，接手与返回分开落点。|`field1 field2 field3` 为存储字段，`save action resume` 为保存、中间处理、恢复|`saved where`|
|`select` 530×155|**从第二格出发**，条件随线，检查稍高、结果落在右下。若选中首格，必须同时换色和改 `take` 起点。|`other chosen gate result` 为候选、选中项、检查、结果|`why operation test effect`|
|`exchange` 584×170|**一个主体分发送和接收两行**，出线和回线落在另一主体不同高度。上方条件从斜向接入。|`input agent send receive peer` 为入口、主体、发送动作、接收动作、对端|`outgoing incoming context via detail role`|
|`shared` 350×278|**上方协调者，左侧发起，右侧接收**。两对象从各自下缘指到同一目标。只适合确有上级协调和共同指向的情况。|`hub left right give accept target` 为上级、左右对象、向上与向下动作、共同目标|`context leftInfo rightInfo leftNote rightNote`|
|`fields` 566×268|**上层同字段读回与写入，下层两行各写一格**。读向左，更新向右。保留两输出的独立落点。|`actor input output group first second store param row1 row2` 为读写者、读写说明、发送组与两行、目标名、上字段、两个下字段|当前红线表示写入，颜色语义另有约定时统一改|
|`interval` 570×112|**外层起点和恢复可见**。五段共边，下方括线连续跨越中间三段。示意宽度不代表实测时长。|`begin hold nested back finish span` 依次为五段和括线说明|阶段名后加 `Info` 为上方注释，如 `backInfo`。`cuts` 可改六个边界，`spanWidth` 改括线中央净空。|

**整图超出上述结构时**，按下面的方式重新组织，别把同一图块反复粘贴。

- 只有共享终点时分别接入。确有中介实体时才加入中间通道，把目标放在通道下方，用多个独立落点，别让分类框跨过共同目标。
- 主入口可略高，分支条件贴近各自路径。指向同一数据结构的读和写，分别落到目标格的不同高度。
- 反馈回路留出一条不穿过标签的外侧通道。返回调用者和重新判断的线分开走。每一条线只在末段加箭头。

## 复用方法

[figures.mjs](../scripts/figures.mjs) 不读文件、不访问网络。适用于已有兼容 `@oai/artifact-tool` 的空白幻灯片或目标页。采用当前工具允许的编辑方式，优先相对导入，路径按调用文件所在位置解析。会话不支持导入本地文件时，按上表和源码在受支持的工具中复现可编辑对象。没有必要为此更换用户的交付平台。

```js
// 在调用方模块里先从本技能 scripts/figures.mjs 导入 motif、ink。
// 下面的英文仅演示一次调用。真实画图用用户要求的语言和材料。
const parts = motif(slide, 'select', {
  other:'Clip 1', chosen:'Clip 2',
  gate:'Verify clip ID',
  result:'Assign copies', effect:'Send the same clip to A and B.'
}, {
  id:'assignment', x:56, y:404, boundary:false,
  adjust:{ effect:{rect:[224,123,304,28],align:'right'} }
});
```

- `ink(slide,{id,x,y,scale,cjk,latin,colors,adjust})` 提供 `box(key,text,x,y,w,h,style)`、`line(key,x1,y1,x2,y2,style)` 和 `rule(...)`。`box` 默认无边无底，可作独立说明，`text=null` 可作容器。`line` 默认末端开口箭头，`rule` 无箭头，可表达图内边界、字段或刻度。不要用 `rule` 在 PPT 内容块之间划线。参照[原生示例](../../research-ppt/references/transfer.mjs)的 `peerPageMode` 先为整页选择排法，再用 `peerHeading` 依次排同级标题。`groupBrace` 只用于上位概念包含若干下位项，尖端指向上位概念，开口朝下位项。`id` 每个局部唯一。每次返回原生对象，可按软件能力分组。
- `adjust` 按局部对象名覆盖样式。`rect:[x,y,w,h]`、`points:[x1,y1,x2,y2]` 分别改框和线，单位 px。可改 `pt`、`bold`、`fill`、`edge`、`weight`、`color`、`dash`、`align`。`colors` 替换角色色。`cjk` 默认 Songti SC，按环境显式传 SimSun 或 Noto Serif CJK SC，拉丁字母与数字默认 Times New Roman。其他文字按需指定 `font`。`scale` 同步缩放几何和字号，阅读困难时重排。
- 线端采用明确坐标，移动框时**同步调整相关线端**，不会自动吸附。不要直接套用不匹配的分支数或字段数。文本关闭自动缩字和自动折行，按语义加入 `\n`，较长标签应加宽或加高并重新走线。比对翻译前后所有起点、终点和条件。
- `pause` 和 `select` 中的界线只表达真实域边界，跨域时传 `boundary:true`。`exchange` 的收发属于同一实体，只有确需显示内部分格时传 `rowDivider:true`。已用图中位置标明动作时，允许省略 `outgoing` 和 `incoming` 旁注。
- 跨主题的整页用法见 [英文示例](../../research-ppt/references/transfer-en.png) 和 [源码](../../research-ppt/references/transfer.mjs)。绘图技能独立使用时无需加载 PPT 整稿流程。

## 只用 Node.js 的 SVG 输出

在工作目录复制本技能的 `scripts` 文件夹，在副本旁新建 `demo.mjs`，运行 `node demo.mjs`。也可在自己的项目中修改下方相对导入路径。示例使用 Node.js 18 或以上版本，只有标准库。更换字体时重新检查文字边界。

```js
import {writeFileSync} from 'node:fs';
import {svgCanvas} from './scripts/svg.mjs';
import {ink} from './scripts/figures.mjs';
const {slide,render}=svgCanvas(640,210);
const {box,line}=ink(slide,{id:'clip',latin:'Liberation Serif'});
const cell={edge:'ink',pt:18};
box('one','Clip A',40,38,156,65,cell);
box('two','Clip B',40,103,156,65,{...cell,fill:'green'});
line('read',197,136,369,103);
box('reader','Review',370,71,202,65,cell);
writeFileSync('clip.svg',render('Review clip B'),{flag:'wx'});
```

此接口实现 `ink`、六种 `motif`、分题与大括号所需的图元。用不同的 `id` 和对象键名标识各局部。SVG 是带文本的矢量图，无法替代原生 PPTX 图表。它不导入、修改或导出幻灯片文件。程序不嵌入字体，不自动量字或避让。颜色请用六位十六进制或 `none`。在演示稿中应用时按用户要求和编辑器能力使用原生对象。
