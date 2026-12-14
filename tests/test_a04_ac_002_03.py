def test_AC_002_03_adjacent_reservation_succeeds(client):
    date = "2026-12-14"
    first_payload = {
        "room": "A회의실",
        "date": date,
        "start_time": "10:00",
        "end_time": "11:00",
        "reserver_name": "홍길동",
        "cancel_password": "1234",
        "purpose": "오전 회의",
    }
    first_res = client.post("/api/reservations", json=first_payload)
    assert first_res.status_code == 201
    first_body = first_res.json()
    assert first_body["status"] == "예약됨"

    adjacent_payload = {
        "room": "A회의실",
        "date": date,
        "start_time": "11:00",
        "end_time": "12:00",
        "reserver_name": "김철수",
        "cancel_password": "5678",
        "purpose": "후속 회의",
    }
    second_res = client.post("/api/reservations", json=adjacent_payload)
    assert second_res.status_code == 201
    second_body = second_res.json()
    assert second_body["room"] == "A회의실"
    assert second_body["date"] == date
    assert second_body["start_time"] == "11:00"
    assert second_body["end_time"] == "12:00"
    assert second_body["reserver_name"] == "김철수"
    assert second_body["purpose"] == "후속 회의"
    assert second_body["status"] == "예약됨"

    list_res = client.get("/api/reservations", params={"date": date})
    assert list_res.status_code == 200
    room_a = list_res.json()["rooms"][0]
    assert room_a["room"] == "A회의실"
    assert room_a["count"] == 2
    assert [item["id"] for item in room_a["reservations"]] == [
        first_body["id"],
        second_body["id"],
    ]
    assert [(item["start_time"], item["end_time"]) for item in room_a["reservations"]] == [
        ("10:00", "11:00"),
        ("11:00", "12:00"),
    ]
