"""One-off helper: convert article.docx into a Markdown draft with $LaTeX$ math.

A .docx file is a ZIP archive; the body lives in ``word/document.xml``.
Word equations are stored as OMML (Office Math Markup Language) XML, which plain
text extraction silently drops, so this script translates the common OMML
structures (fractions, super/subscripts, accents, delimiters, matrices) to LaTeX.

The output is a *draft* for a human to split into ``data/<module>.json`` files;
it is not used at runtime.

Usage (from backend/):
    uv run python scripts/extract_docx.py ../design/article.docx ../design/article_extracted.md
"""

from __future__ import annotations

import argparse
import zipfile
from pathlib import Path
from xml.etree import ElementTree

WORD_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
MATH_NS = "http://schemas.openxmlformats.org/officeDocument/2006/math"
W = f"{{{WORD_NS}}}"
M = f"{{{MATH_NS}}}"

HEADING_PREFIX = {"Heading1": "# ", "Heading2": "## ", "Heading3": "### ", "Heading4": "#### "}

UNICODE_TO_LATEX = {
    "×": r"\times ",
    "⋅": r"\cdot ",
    "·": r"\cdot ",
    "λ": r"\lambda ",
    "Σ": r"\Sigma ",
    "σ": r"\sigma ",
    "θ": r"\theta ",
    "≠": r"\neq ",
    "≈": r"\approx ",
    "≤": r"\leq ",
    "≥": r"\geq ",
    "∈": r"\in ",
    "→": r"\to ",
    "−": "-",
    "∥": r"\| ",
    "‖": r"\| ",
}

ACCENT_TO_LATEX = {"̂": r"\hat", "^": r"\hat", "̃": r"\tilde", "→": r"\vec", "⃗": r"\vec", "̄": r"\bar"}


def math_text(text: str) -> str:
    return "".join(UNICODE_TO_LATEX.get(char, char) for char in text)


def child(element: ElementTree.Element, tag: str) -> ElementTree.Element | None:
    return element.find(M + tag)


def omml_to_latex(element: ElementTree.Element | None) -> str:
    """Recursive descent over the OMML tree (one branch per structure type)."""
    if element is None:
        return ""
    tag = element.tag.removeprefix(M)

    def sub(name: str) -> str:
        return omml_to_latex(child(element, name))

    match tag:
        case "r":
            return math_text("".join(node.text or "" for node in element.iter(M + "t")))
        case "f":
            return rf"\frac{{{sub('num')}}}{{{sub('den')}}}"
        case "sSup":
            return f"{{{sub('e')}}}^{{{sub('sup')}}}"
        case "sSub":
            return f"{{{sub('e')}}}_{{{sub('sub')}}}"
        case "sSubSup":
            return f"{{{sub('e')}}}_{{{sub('sub')}}}^{{{sub('sup')}}}"
        case "rad":
            return rf"\sqrt{{{sub('e')}}}"
        case "bar":
            return rf"\overline{{{sub('e')}}}"
        case "acc":
            chr_node = element.find(f"{M}accPr/{M}chr")
            accent = chr_node.get(M + "val", "̂") if chr_node is not None else "̂"
            return rf"{ACCENT_TO_LATEX.get(accent, r'\hat')}{{{sub('e')}}}"
        case "d":
            properties = child(element, "dPr")
            begin, end = "(", ")"
            if properties is not None:
                begin_node, end_node = child(properties, "begChr"), child(properties, "endChr")
                begin = begin_node.get(M + "val", "(") if begin_node is not None else "("
                end = end_node.get(M + "val", ")") if end_node is not None else ")"
            inner = ", ".join(omml_to_latex(part) for part in element.findall(M + "e"))
            return rf"\left{latex_delimiter(begin)} {inner} \right{latex_delimiter(end)}"
        case "m":
            rows = [
                " & ".join(omml_to_latex(cell) for cell in row.findall(M + "e"))
                for row in element.findall(M + "mr")
            ]
            return r"\begin{bmatrix} " + r" \\ ".join(rows) + r" \end{bmatrix}"
        case "nary":
            chr_node = element.find(f"{M}naryPr/{M}chr")
            operator = {"∑": r"\sum", "∏": r"\prod"}.get(
                chr_node.get(M + "val", "∫") if chr_node is not None else "∫", r"\int"
            )
            return f"{operator}_{{{sub('sub')}}}^{{{sub('sup')}}} {sub('e')}"
        case "func":
            return f"{sub('fName')} {sub('e')}"
        case _:
            # Containers (oMath, e, num, den, box, ...) and *Pr property nodes.
            if tag.endswith("Pr"):
                return ""
            return "".join(omml_to_latex(part) for part in element)


def latex_delimiter(character: str) -> str:
    return {"{": r"\{", "}": r"\}", "|": "|", "‖": r"\|", "": "."}.get(character, character)


def paragraph_to_markdown(paragraph: ElementTree.Element) -> str:
    pieces: list[str] = []
    for node in paragraph.iter():
        if node.tag == W + "t" and not is_inside_math(node, paragraph):
            pieces.append(node.text or "")
        elif node.tag == M + "oMath":
            pieces.append(f"${omml_to_latex(node).strip()}$")
    text = "".join(pieces).strip()
    if not text:
        return ""
    style_node = paragraph.find(f"{W}pPr/{W}pStyle")
    style = style_node.get(W + "val", "") if style_node is not None else ""
    if style in HEADING_PREFIX:
        return HEADING_PREFIX[style] + text
    if style == "ListParagraph":
        return "- " + text
    return text


def is_inside_math(node: ElementTree.Element, paragraph: ElementTree.Element) -> bool:
    # ElementTree has no parent pointers, so we pre-compute a parent map lazily.
    parents = _parent_maps.setdefault(id(paragraph), {c: p for p in paragraph.iter() for c in p})
    current = parents.get(node)
    while current is not None:
        if current.tag == M + "oMath":
            return True
        current = parents.get(current)
    return False


_parent_maps: dict[int, dict[ElementTree.Element, ElementTree.Element]] = {}


def docx_to_markdown(docx_path: Path) -> str:
    with zipfile.ZipFile(docx_path) as archive:
        root = ElementTree.fromstring(archive.read("word/document.xml"))
    lines = [paragraph_to_markdown(paragraph) for paragraph in root.iter(W + "p")]
    return "\n\n".join(line for line in lines if line) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description="Convert article.docx to Markdown + LaTeX.")
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    args.destination.write_text(docx_to_markdown(args.source), encoding="utf-8")
    print(f"Wrote {args.destination}")


if __name__ == "__main__":
    main()
