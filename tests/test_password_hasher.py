from app.password_hasher import hash_password, verify_password


def test_AC_003_01_hash_differs_from_plain_and_verifies_correct_password():
    # AC-003-01: 맞는 비밀번호는 검증을 통과한다
    stored = hash_password("1234")
    assert stored != "1234"
    assert "1234" not in stored.split("$")[-1]
    assert verify_password("1234", stored) is True


def test_AC_003_02_wrong_password_is_rejected():
    # AC-003-02: 틀린 비밀번호는 검증에 실패한다
    stored = hash_password("1234")
    assert verify_password("4321", stored) is False
    assert verify_password("", stored) is False


def test_same_password_gets_different_salt():
    assert hash_password("1234") != hash_password("1234")


def test_malformed_stored_value_is_rejected():
    assert verify_password("1234", "garbage") is False
