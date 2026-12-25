"""Build one self-contained Skill for clients that cannot read sibling skills."""
import argparse
import os
from pathlib import Path
import re
import shutil
from zipfile import ZipFile, ZIP_DEFLATED

BASE = Path(__file__).resolve().parents[1] / 'skills'
ENTRY = """---
name: research-slides
description: 制作与审阅科研幻灯片、科研配图和学术表格。Design and review research slides, scientific figures, technical diagrams and tables in the requested language.
---

# 科研幻灯片与绘图

本目录同时包含两项能力，按当前任务选择。当前用户要求、指定模板、语言和允许修改的范围优先。用本次材料，不预设答辩或固定页数。按每个文件的所在目录解析相对链接。

- 制作或重排一页或整套幻灯片时，先读[整页规则](references/slides.md)。若有图、表或连线需要新画或修改，再读[绘图规则](references/figures.md)。定位证据和差异，减少逐句罗列，少字页先试放大主体和文字。
- 单独画图时读[绘图规则](references/figures.md)和[构图参数](references/drawing.md)。共用对象只画一次，起止点连到真实字段。查值表读[表格规则](references/tables.md)。
- 只审阅时不改稿，检查幻灯片可用[只读脚本](references/checks.md)。用户只允许重排时保留原文、数据、表格和图内关系。

没有看图工具时按文字参数实施。缺少可编辑的幻灯片工具时，按请求交付能完成的部分并说明限制。没有代码工具也可根据规则提供具体版式和绘图方案。只报告实际验证过的结果。
"""
META = """interface:
  display_name: "科研幻灯片与绘图"
  short_description: "按本次用途和语言制作科研演示与配图，突出关键差别，按内容试排字号"
  default_prompt: "请用 $research-slides 按本次要求整理科研材料，保留证据和限定，让图中的位置与连线说明关系，按内容试排字号。"
"""


def build(output):
    out = output.resolve()
    if out.exists():
        raise FileExistsError(f"Choose a new output directory: {out}")
    pair = {"research-ppt":"slides.md","research-figures":"figures.md"}
    mapping = {}
    for name, entry in pair.items():
        base = BASE / name
        mapping[(base / "SKILL.md").resolve()] = out / "references" / entry
        for sub in ("references","scripts"):
            for f in (base / sub).iterdir():
                if f.is_file() and not f.is_symlink() and f.suffix in {".md",".png",".mjs",".py"}:
                    mapping[f.resolve()] = out / sub / f.name
    if len(set(mapping.values())) != len(mapping):
        raise RuntimeError("Duplicate filenames in combined bundle")
    out.mkdir(parents=True)
    (out / "SKILL.md").write_text(ENTRY, encoding="utf-8")
    (out / "agents").mkdir()
    (out / "agents/openai.yaml").write_text(META, encoding="utf-8")
    for src, dst in mapping.items():
        dst.parent.mkdir(parents=True,exist_ok=True)
        if src.suffix not in (".md",".mjs"):
            shutil.copyfile(src,dst)
            continue
        s = src.read_text(encoding="utf-8")
        if src.name == "SKILL.md":
            s = s.split("---",2)[2].strip()+"\n"
        def local(m):
            old = (src.parent / m[1]).resolve()
            new = os.path.relpath(mapping[old],dst.parent).replace(os.sep,"/")
            return "](" + new + ")"
        if src.suffix == ".md":
            s = re.sub(r"\]\(([^)#]+)\)",local,s)
            s = s.replace("依赖同级科研绘图目录，需要兼容 slide 对象","需要兼容 slide 对象")
            s = s.replace("若另一目录不可读","若链接不可读")
        if src.name == "transfer.mjs":
            s = s.replace("../../research-figures/scripts/figures.mjs","../scripts/figures.mjs")
        dst.write_text(s,encoding="utf-8")
    for doc in out.rglob("*.md"):
        for ref in re.findall(r"\]\(([^)#]+)\)",doc.read_text(encoding="utf-8")):
            file = (doc.parent / ref).resolve()
            if not file.is_file() or out not in file.parents:
                raise ValueError(f"Broken link in {doc.name}: {ref}")
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("parent",type=Path,help="destination for a new research-slides folder and ZIP file")
    parent = parser.parse_args().parent
    archive = parent / "research-slides.zip"
    if archive.exists():
        parser.error("ZIP file already exists. Choose another output directory.")
    out = build(parent / "research-slides")
    with ZipFile(archive,"x",compression=ZIP_DEFLATED) as z:
        for f in sorted(out.rglob("*")):
            if f.is_file():
                z.write(f,f.relative_to(out).as_posix())
    print(out)
    print(archive)
