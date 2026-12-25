# Research Slide Skills · 科研幻灯片与绘图

两项可配合使用的 Skill，面向论文解读、技术讨论、实验分析、教学和其他科研材料。语言、模板和讲述方式由当前任务决定。已有论文原图时优先保留。需要解释新机制时，用对象的位置、字段与连线表达关系。

Use [research-ppt](skills/research-ppt/SKILL.md) for slide structure and [research-figures](skills/research-figures/SKILL.md) for scientific diagrams and tables. Install both as siblings, or build the combined package below. The instructions are in Chinese. Slide content follows your requested language. No private context or network access is needed to run the examples.

![多个局部在同一页中的组合](skills/research-figures/references/relations.png)

## 选择一种使用方式

| 环境 | 使用方法 |
| --- | --- |
| 支持本地 Skill 目录 | 将 `skills` 下的 `research-ppt` 和 `research-figures` 两个完整目录复制到宿主读取的 Skill 根目录。保持同级和原名，保留子目录。 |
| 每次只能导入一个 Skill，或禁止读取相邻目录 | 在仓库根目录运行 `python3 tools/bundle.py dist`。将生成的 `dist/research-slides` 作为单个 Skill 安装，或在要求压缩包根目录含 `SKILL.md` 的环境导入 `dist/research-slides.zip`。若宿主要求顶层文件夹，则压缩整个生成目录。 |
| 只支持文本提示 | 复制 [PORTABLE.md](PORTABLE.md) 的完整内容，再给出材料和任务。支持图片时可以附一张相近样图。 |
| 能读取本地项目，无法安装 | 直接让模型阅读 [PPT 入口](skills/research-ppt/SKILL.md)，涉及配图时再读[绘图入口](skills/research-figures/SKILL.md)。 |

只选一种安装方式，避免重复触发。已有同名目录时先保留旧版，避免混装。两个入口共用资源，单独复制其中一个会丢失部分引用。两个目录中的 `agents/openai.yaml` 仅提供可选界面信息。新建会话并显式点名所选入口，确认宿主能读到它和引用文件。文本环境不需要安装 Python 或 Node.js。

例如，在使用 `~/.codex/skills` 作为个人 Skill 根目录的环境中，安装后应能在该目录下直接找到 `research-ppt/SKILL.md` 和 `research-figures/SKILL.md`。只导入合并版时，入口是 `research-slides/SKILL.md`。

## 给模型的任务示例

> 用 research-ppt 和 research-figures 把我附的材料整理成两页英文科研讨论稿。先让读者看懂处理流程，再比较实验结果。保留原图、数据、单位和不确定性。只使用材料支持的事实。

> 请用 research-figures 重排这张图。保持术语、字段和箭头含义，区分共享对象与各自的写入位置。保留可编辑文字。

合并版请把名称换成 `research-slides`。只有文字输入时直接描述目标。建议说明用途、语言、必须保留的材料和交付格式。

## 设计示例

- [对齐同一个事件](skills/research-figures/references/timing.png)便于比较等待区间。图中的长度只表示先后。
- [短中文侧题](skills/research-ppt/references/side.png)、[英文横题](skills/research-ppt/references/transfer-en.png)和[分图题注](skills/research-ppt/references/transfer-caption.png)展示了怎样让同一页内的同级分组保持一致。
- [表格样张](skills/research-figures/references/tables.png)比较灰白间行和浅蓝表头。样例为教学构造，不用于实证引用。

## 在本地运行

以下命令都从仓库根目录执行。示例与测试只需要相应语言的标准库，无需安装 npm 或 pip 包。Windows 上可按本机环境把 `python3` 换成 `py -3`。

```sh
python3 tools/check.py
node examples/render.mjs rendered
```

- **检查。** 建议 Python 3.9 或更高版本。检查入口、相对链接、PPTX 只读检查及文字比较。能找到 Node.js 时也检查绘图、分组、字号和 SVG 结构。`python3 tools/check.py --require-node` 要求两部分都通过。
- **复现。** 建议 Node.js 18 或更高版本。用[示例源码](examples/render.mjs)生成四张带可编辑文字的 SVG。为避免覆盖已有文件，每次指定一个新目录。英文横题与题注的参考图另附在技能内。SVG 输出展示图形与表格的外观，表格由文字和线条组成。
- **字体。** 中文优先用宋体、Songti SC 或 SimSun，缺失可试 Noto Serif CJK SC。拉丁字符优先 Times New Roman，缺失可试 Liberation Serif。生成器可通过 `CJK_FONT` 和 `LATIN_FONT` 指定已安装的字体。字体文件不随包分发。换字体或演示软件后，请复核字宽、断行和箭头附近的文字。
- **制作与审阅。** 制作原生 PPTX 需要宿主提供编辑能力。[图形与连线](skills/research-figures/references/motifs.md)和[表格样式](skills/research-figures/references/tables.md)说明了可选接口。没有兼容对象时，使用当前编辑器的等效图元。检查现有文件可用[只读脚本](skills/research-ppt/references/checks.md)。只读脚本不依赖办公软件，不能判断所有遮挡和字体回退。
- **验证迁移。** 用[同题测试](tests/acceptance.md)在不同模型的新会话里独立运行。脚本校验文件结构和已定义的规则，无法估计模型审美一致性。模型、可用工具、字体及渲染器会影响具体成稿。

## 仓库结构

`skills/` 是可安装的两项技能。`examples/` 存放可运行示例。`tests/` 存放手动验收题和脚本测试。`tools/` 包含本地检查与单包构建工具。`PORTABLE.md` 是不依赖其他文件的精简使用说明。
