def test_AC_002_02_reject_overlapping_reservation(client):
    date = "2026-12-14"
    first_res = client.post(
        "/api/reservations",
        json={
            "room": "A회의실",
            "date": date,
            "start_time": "10:00",
            "end_time": "11:00",
            "reserver_name": "홍길동",
            "cancel_password": "1234",
            "purpose": "기존 회의",
        },
    )
    assert first_res.status_code == 201
    first_id = first_res.json()["id"]

    overlapping_ranges = [
        ("10:00", "11:00"),
        ("10:30", "11:30"),
        ("09:30", "10:30"),
        ("10:00", "10:30"),
        ("09:00", "12:00"),
    ]
    for start_time, end_time in overlapping_ranges:
        res = client.post(
            "/api/reservations",
            json={
                "room": "A회의실",
                "date": date,
                "start_time": start_time,
                "end_time": end_time,
                "reserver_name": "김철수",
                "cancel_password": "5678",
                "purpose": "겹치는 회의",
            },
        )
        assert res.status_code == 409
        assert res.json()["message"] == "이미 예약된 시간입니다"

    other_room_res = client.post(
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
    assert other_room_res.status_code == 201

    list_res = client.get("/api/reservations", params={"date": date})
    assert list_res.status_code == 200
    rooms = {r["room"]: r for r in list_res.json()["rooms"]}

    assert rooms["A회의실"]["count"] == 1
    assert len(rooms["A회의실"]["reservations"]) == 1
    saved = rooms["A회의실"]["reservations"][0]
    assert saved["id"] == first_id
    assert saved["start_time"] == "10:00"
    assert saved["end_time"] == "11:00"
    assert saved["reserver_name"] == "홍길동"
    assert saved["purpose"] == "기존 회의"
    assert rooms["B회의실"]["count"] == 1
