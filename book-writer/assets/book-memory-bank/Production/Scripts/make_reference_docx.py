#!/usr/bin/env python3
"""Builds reference-zh.docx: Pandoc's default Word template patched for Chinese books.

    python3 make_reference_docx.py reference-zh.docx

Standard library only; needs Pandoc on PATH to read the default template.
Changes: body text uses 宋体, headings use 黑体, theme language is zh-CN, every
body paragraph gets a two-character first-line indent with 1.5 line spacing and
justified alignment, and chapter headings are centred and black.
"""

import io
import re
import subprocess
import sys
import zipfile
from pathlib import Path

BODY_FONT = "宋体"
HEADING_FONT = "黑体"
PARAGRAPH_PPR = (
    '<w:pPr><w:spacing w:before="0" w:after="0" w:line="360" w:lineRule="auto" />'
    '<w:ind w:firstLineChars="200" w:firstLine="480" />'
    '<w:jc w:val="both" /></w:pPr>'
)


def patch_theme(xml):
    counter = [0]

    def replace(_match):
        counter[0] += 1
        return '<a:ea typeface="%s"/>' % (HEADING_FONT if counter[0] == 1 else BODY_FONT)

    return re.sub(r'<a:ea typeface=""/>', replace, xml, count=2)


def patch_settings(xml):
    return re.sub(r"<w:themeFontLang[^>]*/>", '<w:themeFontLang w:val="zh-CN" w:eastAsia="zh-CN" />', xml)


def set_paragraph_style(xml, style_id, ppr):
    pattern = re.compile(r'<w:style [^>]*w:styleId="%s".*?</w:style>' % style_id, re.S)
    match = pattern.search(xml)
    if not match:
        return xml
    block = match.group(0)
    if "<w:pPr>" in block:
        block = re.sub(r"<w:pPr>.*?</w:pPr>", ppr, block, flags=re.S)
    else:
        block = block.replace("</w:style>", ppr + "</w:style>")
    return xml[:match.start()] + block + xml[match.end():]


def edit_style(xml, style_id, editor):
    pattern = re.compile(r'<w:style [^>]*w:styleId="%s".*?</w:style>' % style_id, re.S)
    return pattern.sub(lambda match: editor(match.group(0)), xml)


def _centre_heading(block):
    block = re.sub(r'<w:jc [^>]*/>', "", block)
    if "<w:jc " in block:
        return block
    if "<w:outlineLvl" in block:
        return block.replace("<w:outlineLvl", '<w:jc w:val="center" /><w:outlineLvl', 1)
    return block.replace("</w:pPr>", '<w:jc w:val="center" /></w:pPr>', 1)


def _blacken(block):
    return re.sub(r"<w:color[^>]*/>", '<w:color w:val="000000" />', block)


def patch_styles(xml):
    xml = xml.replace('<w:lang w:val="en-US" w:eastAsia="zh-CN" w:bidi="ar-SA" />',
                      '<w:lang w:val="zh-CN" w:eastAsia="zh-CN" w:bidi="ar-SA" />')
    for style_id in ("BodyText", "Compact"):
        xml = set_paragraph_style(xml, style_id, PARAGRAPH_PPR)
    xml = edit_style(xml, "Heading1", _centre_heading)
    for level in range(1, 10):
        xml = edit_style(xml, "Heading%d" % level, _blacken)
    return xml


PATCHES = {
    "word/theme/theme1.xml": patch_theme,
    "word/settings.xml": patch_settings,
    "word/styles.xml": patch_styles,
}


def build(output):
    if not subprocess.run(["pandoc", "--version"], capture_output=True, check=False).returncode == 0:
        raise SystemExit("Pandoc is needed to build the template: https://pandoc.org/installing.html")
    base = subprocess.run(["pandoc", "--print-default-data-file=reference.docx"],
                          capture_output=True, check=True).stdout
    source = zipfile.ZipFile(io.BytesIO(base))
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as target:
        for item in source.infolist():
            data = source.read(item.filename)
            patch = PATCHES.get(item.filename)
            if patch:
                data = patch(data.decode("utf-8")).encode("utf-8")
            target.writestr(item, data)
    Path(output).write_bytes(out.getvalue())
    return Path(output)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) > 1 or (argv and argv[0] in {"-h", "--help"}):
        print(__doc__.strip())
        return 0
    target = Path(argv[0]) if argv else Path(__file__).resolve().parent / "reference-zh.docx"
    build(target)
    print(f"Wrote {target}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
