from xml.etree import ElementTree

import pytest

from scripts.extract_docx import MATH_NS, omml_to_latex


def parse(inner_xml: str) -> ElementTree.Element:
    return ElementTree.fromstring(f'<m:oMath xmlns:m="{MATH_NS}">{inner_xml}</m:oMath>')


def run(text: str) -> str:
    return f"<m:r><m:t>{text}</m:t></m:r>"


@pytest.mark.parametrize(
    ("inner_xml", "expected"),
    [
        (run("5×5"), r"5\times 5"),
        (f"<m:sSup><m:e>{run('A')}</m:e><m:sup>{run('T')}</m:sup></m:sSup>", "{A}^{T}"),
        (f"<m:f><m:num>{run('1')}</m:num><m:den>{run('2')}</m:den></m:f>", r"\frac{1}{2}"),
        (f"<m:acc><m:e>{run('x')}</m:e></m:acc>", r"\hat{x}"),
        (f"<m:d><m:e>{run('a')}</m:e></m:d>", r"\left( a \right)"),
        (run("Av=λv"), r"Av=\lambda v"),
    ],
)
def test_omml_structures_convert_to_latex(inner_xml: str, expected: str) -> None:
    assert omml_to_latex(parse(inner_xml)) == expected
