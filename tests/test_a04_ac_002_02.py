def test_AC_002_02_overlapping_reservation_rejected(client):
    date = "2026-12-14"
    first = client.post(
        "/api/reservations",
        json={
            "room": "A회의실",
            "date": date,
            "start_time": "10:00",
            "end_time": "11:00",
            "reserver_name": "홍길동",
            "cancel_password": "1234",
            "purpose": "주간 업무 회의",
        },
    )
    assert first.status_code == 201
    first_id = first.json()["id"]

    overlapping_slots = [
        ("10:00", "11:00"),
        ("09:30", "10:30"),
        ("10:30", "11:30"),
        ("10:30", "11:00"),
        ("09:00", "12:00"),
    ]
    for start_time, end_time in overlapping_slots:
        res = client.post(
            "/api/reservations",
            json={
                "room": "A회의실",
                "date": date,
                "start_time": start_time,
                "end_time": end_time,
                "reserver_name": "김철수",
                "cancel_password": "5678",
                "purpose": "중복 시도",
            },
        )
        assert res.status_code == 409
        assert res.json()["message"] == "이미 예약된 시간입니다"

    listed = client.get("/api/reservations", params={"date": date})
    assert listed.status_code == 200
    rooms = {r["room"]: r for r in listed.json()["rooms"]}
    assert rooms["A회의실"]["count"] == 1
    assert [item["id"] for item in rooms["A회의실"]["reservations"]] == [first_id]
    assert rooms["A회의실"]["reservations"][0]["reserver_name"] == "홍길동"

    other_room = client.post(
        "/api/reservations",
        json={
            "room": "B회의실",
            "date": date,
            "start_time": "10:00",
            "end_time": "11:00",
            "reserver_name": "이영희",
            "cancel_password": "9012",
        },
    )
    assert other_room.status_code == 201
