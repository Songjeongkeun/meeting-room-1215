def test_AC_002_03_create_adjacent_reservation_succeeds(client):
    date = "2026-12-14"
    first = client.post(
        "/api/reservations",
        json={
            "room": "A회의실",
            "date": date,
            "start_time": "10:00",
            "end_time": "11:00",
            "reserver_name": "김민지",
            "cancel_password": "1234",
            "purpose": "주간 업무 회의",
        },
    )
    assert first.status_code == 201
    first_body = first.json()

    second = client.post(
        "/api/reservations",
        json={
            "room": "A회의실",
            "date": date,
            "start_time": "11:00",
            "end_time": "12:00",
            "reserver_name": "홍길동",
            "cancel_password": "5678",
        },
    )
    assert second.status_code == 201
    second_body = second.json()
    assert second_body["room"] == "A회의실"
    assert second_body["date"] == date
    assert second_body["start_time"] == "11:00"
    assert second_body["end_time"] == "12:00"
    assert second_body["reserver_name"] == "홍길동"
    assert second_body["status"] == "예약됨"

    listed = client.get("/api/reservations", params={"date": date})
    assert listed.status_code == 200
    room_a = listed.json()["rooms"][0]
    assert room_a["room"] == "A회의실"
    assert room_a["count"] == 2
    assert [r["id"] for r in room_a["reservations"]] == [first_body["id"], second_body["id"]]
    assert [(r["start_time"], r["end_time"]) for r in room_a["reservations"]] == [
        ("10:00", "11:00"),
        ("11:00", "12:00"),
    ]
