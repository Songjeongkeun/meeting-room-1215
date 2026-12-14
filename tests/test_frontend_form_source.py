from pathlib import Path

SRC = Path(__file__).resolve().parent.parent / "frontend" / "src" / "pages" / "ReservationFormPage.jsx"


def source():
    return SRC.read_text(encoding="utf-8")


def test_AC_002_error_messages_present():
    text = source()
    assert "끝 시간은 시작 시간보다 늦어야 합니다" in text
    assert "저장에 실패했습니다. 다시 시도해 주세요" in text
    # 이미 예약된 시간입니다는 서버 메시지(409)를 그대로 보여 준다
    assert "err.message" in text


def test_AC_002_04_purpose_optional_with_30_char_limit():
    text = source()
    assert "회의 목적 (선택)" in text
    assert "회의 목적 입력 (30자 이하)" in text
    assert "maxLength={PURPOSE_MAX_LENGTH}" in text
    assert "PURPOSE_MAX_LENGTH = 30" in text
    assert "purpose:" in text


def test_AC_002_01_time_options_09_to_18_every_30_minutes():
    text = source()
    assert "9 * 60" in text and "18 * 60" in text and "minutes += 30" in text


def test_AC_002_inputs_kept_on_error_and_move_on_success():
    text = source()
    assert "onDone(date)" in text
    # 오류 시 입력 상태를 초기화하는 호출이 없어야 한다
    catch_block = text[text.index("catch (err)"):text.index("finally")]
    assert "setName" not in catch_block and "setPurpose" not in catch_block
