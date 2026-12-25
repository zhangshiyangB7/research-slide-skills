"""Offline package smoke tests. Python 3.9+ standard library. Node.js is optional."""
from pathlib import Path
import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "skills"


def require(ok, reason):
    if not ok:
        raise RuntimeError(reason)


def check_bundle():
    count = 0
    for name in ("research-ppt", "research-figures"):
        base = SKILLS / name
        header = (base / "SKILL.md").read_text(encoding="utf-8").split("---", 2)
        require(len(header) == 3 and not header[0].strip(), name + " frontmatter")
        require("name: " + name + "\n" in header[1] and "description: " in header[1], name)
        require((base / "agents/openai.yaml").is_file(), name + " metadata")
    for doc in ROOT.rglob("*.md"):
        if doc.parent != ROOT and doc.parent != ROOT / "tests" and SKILLS not in doc.parents:
            continue
        for ref in re.findall(r"\]\(([^)#]+)(?:#[^)]*)?\)",doc.read_text(encoding="utf-8")):
            if "://" in ref:
                continue
            target = (doc.parent / ref).resolve()
            require(target.is_file() and ROOT in target.parents, f"{doc.name} -> {ref}")
            if SKILLS in doc.parents:
                require(SKILLS in target.parents, f"outside skills: {ref}")
            count += 1
    print(f"PASS  entry points and {count} local Markdown links", flush=True)


def write_fixture(dest, method):
    # Minimal internal XML parts for both read-only inspectors, not a distributable deck.
    rel = '<Relationships><Relationship Id="rId1" Type="urn:test/slide" Target="slides/slide1.xml"/></Relationships>'
    pres = '<p:presentation xmlns:p="p" xmlns:r="r"><p:sldIdLst><p:sldId id="256" r:id="rId1"/></p:sldIdLst><p:sldSz cx="12192000" cy="6858000"/></p:presentation>'
    lines = ["The reviewer hears the same sample before labeling the recording.",
             "The second reviewer sees the sample without any previous labels.",
             "The two reviewers submit their labels independently for each sample.",
             "When the labels differ a third reviewer checks both labels for method " + method + "."]
    shapes = []
    for i, text in enumerate(lines):
        shapes.append(f'<p:sp><p:nvSpPr><p:cNvPr id="{i+1}" name="Body"/><p:nvPr><p:ph type="body"/></p:nvPr></p:nvSpPr><p:spPr><a:xfrm><a:off x="571500" y="{(145+i*65)*9525}"/><a:ext cx="10858500" cy="381000"/></a:xfrm></p:spPr><p:txBody><a:p><a:r><a:rPr sz="1600"/><a:t>{text}</a:t></a:r></a:p></p:txBody></p:sp>')
    page = '<p:sld xmlns:p="p" xmlns:a="a"><p:cSld><p:spTree>' + "".join(shapes) + "</p:spTree></p:cSld></p:sld>"
    with ZipFile(dest, "w") as z:
        for item, xml in [("_rels/presentation.xml.rels", rel), ("presentation.xml",pres), ("slides/slide1.xml",page)]:
            z.writestr("ppt/" + item, xml)


def run(cwd, *args, expected=0):
    p = subprocess.run(args, cwd=cwd, env=dict(os.environ,PYTHONUTF8="1"), stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    out = p.stdout.decode("utf-8", errors="replace")
    require(p.returncode == expected, out)
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--require-node",action="store_true",help="fail instead of skipping JavaScript tests")
    args = parser.parse_args()
    check_bundle()
    with tempfile.TemporaryDirectory(prefix="slides test ") as directory:
        d = Path(directory)
        first, second = d/"原文 A.pptx", d/"修改 B.pptx"
        write_fixture(first, "A")
        write_fixture(second, "B")
        scripts = SKILLS/"research-ppt/scripts"
        inspector, compare = scripts/"inspect_pptx.py", scripts/"compare_labels.py"
        before = first.read_bytes()
        python = [sys.executable,"-B","-S","-X","utf8"]
        review = run(d,*python,inspector, first, "--review")
        require("逐行罗列复核" in review and "字号与留白复核" in review,review)
        run(d,*python,compare, first, first)
        run(d,*python,compare, first, second, expected=1)
        require(before == first.read_bytes(),"inspector changed source")
        print("PASS  read-only PPTX checks and text comparison", flush=True)
        node = shutil.which("node")
        if node is None:
            require(not args.require_node,"Node.js required")
            print("SKIP  Node.js tests")
            return
        print(run(d,node,ROOT/"tests/smoke.mjs").strip())
        run(d,node,ROOT/"examples/render.mjs",d/"output")
        names = {"relations","side","tables","timing"}
        require({f.stem for f in (d/"output").glob("*.svg")} == names,"example file list")
        for name in sorted(names):
            svg = ET.parse(d/"output"/(name+".svg")).getroot()
            ids = [t.attrib["id"] for t in svg.iter() if "id" in t.attrib]
            require(len(ids)>5 and len(set(ids))==len(ids), name+" object names")
            require(svg.tag.endswith("}svg") and svg.attrib["viewBox"] == "0 0 1280 720",name)
        print("PASS  4 sample SVG documents (structure only)")


if __name__=="__main__":
    main()
