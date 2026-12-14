def test_AC_002_01_api_create_reservation_appears_in_status(client):
    target_date = "2026-12-14"
    payload = {
        "room": "A회의실",
        "date": target_date,
        "start_time": "10:00",
        "end_time": "11:00",
        "reserver_name": "홍길동",
        "cancel_password": "1234",
    }

    before_res = client.get("/api/reservations", params={"date": target_date})
    assert before_res.status_code == 200
    before_rooms = {r["room"]: r for r in before_res.json()["rooms"]}
    assert before_rooms["A회의실"]["count"] == 0

    create_res = client.post("/api/reservations", json=payload)
    assert create_res.status_code == 201
    created = create_res.json()
    assert isinstance(created["id"], int)
    assert created["room"] == "A회의실"
    assert created["date"] == target_date
    assert created["start_time"] == "10:00"
    assert created["end_time"] == "11:00"
    assert created["reserver_name"] == "홍길동"
    assert created["status"] == "예약됨"
    assert "cancel_password" not in created
    assert "password_hash" not in created
    assert "1234" not in create_res.text

    status_res = client.get("/api/reservations", params={"date": target_date})
    assert status_res.status_code == 200
    status_body = status_res.json()
    assert status_body["date"] == target_date

    rooms_by_name = {r["room"]: r for r in status_body["rooms"]}
    room_a = rooms_by_name["A회의실"]
    assert room_a["count"] == 1
    assert room_a["reservations"] == [
        {
            "id": created["id"],
            "start_time": "10:00",
            "end_time": "11:00",
            "reserver_name": "홍길동",
        }
    ]
    assert rooms_by_name["B회의실"]["count"] == 0
    assert rooms_by_name["C회의실"]["count"] == 0
    assert "password_hash" not in status_res.text
