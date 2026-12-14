def test_AC_002_04_purpose_over_30_chars_rejected(client):
    date = "2026-12-14"
    base_payload = {
        "room": "A회의실",
        "date": date,
        "start_time": "10:00",
        "end_time": "11:00",
        "reserver_name": "홍길동",
        "cancel_password": "1234",
    }

    over_res = client.post(
        "/api/reservations",
        json={**base_payload, "purpose": "가" * 31},
    )
    assert over_res.status_code == 422
    assert over_res.json()["message"] == "회의 목적은 30자 이하로 입력해 주세요"

    list_after_reject = client.get("/api/reservations", params={"date": date})
    assert list_after_reject.status_code == 200
    assert list_after_reject.json()["rooms"][0]["count"] == 0

    max_res = client.post(
        "/api/reservations",
        json={**base_payload, "purpose": "가" * 30},
    )
    assert max_res.status_code == 201
    assert max_res.json()["purpose"] == "가" * 30

    list_after_accept = client.get("/api/reservations", params={"date": date})
    assert list_after_accept.status_code == 200
    room_a = list_after_accept.json()["rooms"][0]
    assert room_a["count"] == 1
    assert room_a["reservations"][0]["purpose"] == "가" * 30
