def test_AC_002_03_api_adjacent_reservation_allowed(client):
    first = client.post(
        "/api/reservations",
        json={
            "room": "A회의실",
            "date": "2026-12-14",
            "start_time": "10:00",
            "end_time": "11:00",
            "reserver_name": "홍길동",
            "cancel_password": "1234",
        },
    )
    assert first.status_code == 201

    adjacent = client.post(
        "/api/reservations",
        json={
            "room": "A회의실",
            "date": "2026-12-14",
            "start_time": "11:00",
            "end_time": "12:00",
            "reserver_name": "김민지",
            "cancel_password": "5678",
        },
    )
    assert adjacent.status_code == 201
    adjacent_body = adjacent.json()
    assert adjacent_body["room"] == "A회의실"
    assert adjacent_body["date"] == "2026-12-14"
    assert adjacent_body["start_time"] == "11:00"
    assert adjacent_body["end_time"] == "12:00"
    assert adjacent_body["reserver_name"] == "김민지"
    assert adjacent_body["status"] == "예약됨"

    listing = client.get("/api/reservations", params={"date": "2026-12-14"})
    assert listing.status_code == 200
    room_a = next(r for r in listing.json()["rooms"] if r["room"] == "A회의실")
    assert room_a["count"] == 2
    assert [(item["start_time"], item["end_time"]) for item in room_a["reservations"]] == [
        ("10:00", "11:00"),
        ("11:00", "12:00"),
    ]
