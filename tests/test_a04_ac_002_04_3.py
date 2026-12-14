import re
from pathlib import Path

FORM_SRC = (
    Path(__file__).resolve().parent.parent
    / "frontend"
    / "src"
    / "pages"
    / "ReservationFormPage.jsx"
)


def test_AC_002_04_form_purpose_optional_max_30_chars():
    text = FORM_SRC.read_text(encoding="utf-8")

    # 30자 상수 및 초기 빈 상태 정의 확인
    assert "const PURPOSE_MAX_LENGTH = 30;" in text
    assert "const [purpose, setPurpose] = useState('');" in text

    # 회의 목적 입력 필드: 선택 안내 라벨, text 입력, 30자 maxLength 제한
    assert '<label htmlFor="purpose">회의 목적 (선택)</label>' in text
    # 태그 안에 화살표 함수(=>)가 있으므로 '>'를 그대로 허용하되 '/>'에서 끝나도록 한다.
    purpose_input_match = re.search(
        r'<input\b(?:[^>]|=>)*?id="purpose"(?:[^>]|=>)*?/>', text, re.DOTALL
    )
    assert purpose_input_match is not None
    purpose_input = purpose_input_match.group(0)
    assert 'type="text"' in purpose_input
    assert "maxLength={PURPOSE_MAX_LENGTH}" in purpose_input
    assert 'placeholder="회의 목적 입력 (30자 이하)"' in purpose_input
    assert "value={purpose}" in purpose_input
    assert "onChange={(e) => setPurpose(e.target.value)}" in purpose_input

    # 제출 시 회의 목적이 비어 있어도 필수 입력 검증에 걸리지 않고 null로 전송됨
    submit_block = text[text.index("async function handleSubmit") :]
    assert "!purpose" not in submit_block
    assert "if (!date || !name.trim() || !/^[0-9]{4}$/.test(password))" in submit_block
    assert "purpose: purpose.trim() ? purpose.trim() : null" in submit_block
