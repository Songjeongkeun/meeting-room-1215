DATE = "2026-12-14"


def _post(client, start_time, end_time, **over):
    payload = {
        "room": "A회의실",
        "date": DATE,
        "start_time": start_time,
        "end_time": end_time,
        "reserver_name": "홍길동",
        "cancel_password": "1234",
    }
    payload.update(over)
    return client.post("/api/reservations", json=payload)


def test_AC_002_04_purpose_optional_and_max_30_chars(client):
    omitted = _post(client, "09:00", "10:00")
    assert omitted.status_code == 201
    assert omitted.json()["purpose"] is None

    null_purpose = _post(client, "10:00", "11:00", purpose=None)
    assert null_purpose.status_code == 201
    assert null_purpose.json()["purpose"] is None

    empty_purpose = _post(client, "11:00", "12:00", purpose="")
    assert empty_purpose.status_code == 201
    assert empty_purpose.json()["purpose"] is None

    blank_purpose = _post(client, "12:00", "13:00", purpose="   ")
    assert blank_purpose.status_code == 201
    assert blank_purpose.json()["purpose"] is None

    max_purpose = "가" * 30
    within_limit = _post(client, "13:00", "14:00", purpose=max_purpose)
    assert within_limit.status_code == 201
    assert within_limit.json()["purpose"] == max_purpose

    too_long = _post(client, "14:00", "15:00", purpose="가" * 31)
    assert too_long.status_code == 422
    assert too_long.json()["message"] == "회의 목적은 30자 이하로 입력해 주세요"

    listed = client.get("/api/reservations", params={"date": DATE})
    assert listed.status_code == 200
    room_a = listed.json()["rooms"][0]
    assert room_a["count"] == 5
    assert [item["purpose"] for item in room_a["reservations"]] == [
        None,
        None,
        None,
        None,
        max_purpose,
    ]
    assert [item["start_time"] for item in room_a["reservations"]] == [
        "09:00",
        "10:00",
        "11:00",
        "12:00",
        "13:00",
    ]
