import re
from pathlib import Path

FORM_PAGE_PATH = (
    Path(__file__).resolve().parent.parent
    / "frontend"
    / "src"
    / "pages"
    / "ReservationFormPage.jsx"
)


def test_AC_002_04_form_page_purpose_optional_and_max_length():
    text = FORM_PAGE_PATH.read_text(encoding="utf-8")

    # 회의 목적 최대 길이 상수(30자)가 정의되어 있어야 한다.
    assert "PURPOSE_MAX_LENGTH = 30" in text

    # 회의 목적 라벨에 선택 입력임이 표시되어야 한다.
    assert '<label htmlFor="purpose">회의 목적 (선택)</label>' in text

    # 회의 목적 입력 필드에 30자 이하 제한(maxLength)과 안내 문구가 있어야 한다.
    input_match = re.search(
        r'<input\b(?:[^>]|=>)*?id="purpose"(?:[^>]|=>)*?/>',
        text,
        re.DOTALL,
    )
    assert input_match is not None
    input_tag = input_match.group(0)
    assert "maxLength={PURPOSE_MAX_LENGTH}" in input_tag
    assert "30자 이하" in input_tag

    # 필수 입력 검증 조건에 회의 목적(purpose)이 포함되지 않아야 한다.
    validation_match = re.search(
        r"if\s*\(([^)]+)\)\s*\{\s*setMessage\(INVALID_INPUT\)",
        text,
    )
    assert validation_match is not None
    assert "purpose" not in validation_match.group(1)

    # 제출 시 회의 목적이 비어 있으면 null로 전달해 선택 입력을 지원해야 한다.
    assert "purpose: purpose.trim() ? purpose.trim() : null" in text
