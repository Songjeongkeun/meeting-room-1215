import re
from pathlib import Path

FORM_PAGE_PATH = (
    Path(__file__).resolve().parent.parent
    / "frontend"
    / "src"
    / "pages"
    / "ReservationFormPage.jsx"
)


def test_AC_002_04_form_purpose_input_optional_max_30():
    assert FORM_PAGE_PATH.is_file()
    source = FORM_PAGE_PATH.read_text(encoding="utf-8")

    assert "const PURPOSE_MAX_LENGTH = 30;" in source
    assert '<label htmlFor="purpose">회의 목적 (선택)</label>' in source
    assert "const [purpose, setPurpose] = useState('');" in source

    match = re.search(
        r'<input\b(?:[^>]|=>)*?id="purpose"(?:[^>]|=>)*?/>',
        source,
        re.DOTALL,
    )
    assert match is not None
    purpose_input = match.group(0)

    assert 'type="text"' in purpose_input
    assert "maxLength={PURPOSE_MAX_LENGTH}" in purpose_input
    assert 'placeholder="회의 목적 입력 (30자 이하)"' in purpose_input
    assert "value={purpose}" in purpose_input
    assert "onChange={(e) => setPurpose(e.target.value)}" in purpose_input
    assert "required" not in purpose_input

    validation_match = re.search(
        r"if\s*\(([^)]+)\)\s*\{\s*setMessage\(INVALID_INPUT\);",
        source,
        re.DOTALL,
    )
    assert validation_match is not None
    assert "purpose" not in validation_match.group(1)

    assert "purpose: purpose.trim() ? purpose.trim() : null" in source
