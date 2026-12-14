def test_AC_002_01_create_reservation_appears_in_status(client):
    payload = {
        "room": "A회의실",
        "date": "2026-12-14",
        "start_time": "10:00",
        "end_time": "11:00",
        "reserver_name": "홍길동",
        "cancel_password": "1234",
    }

    create_res = client.post("/api/reservations", json=payload)
    assert create_res.status_code == 201
    created = create_res.json()
    assert created["room"] == "A회의실"
    assert created["date"] == "2026-12-14"
    assert created["start_time"] == "10:00"
    assert created["end_time"] == "11:00"
    assert created["reserver_name"] == "홍길동"
    assert created["status"] == "예약됨"
    assert "cancel_password" not in created
    assert "password_hash" not in created

    status_res = client.get("/api/reservations", params={"date": "2026-12-14"})
    assert status_res.status_code == 200
    status_body = status_res.json()
    assert status_body["date"] == "2026-12-14"

    room_a = next(r for r in status_body["rooms"] if r["room"] == "A회의실")
    assert room_a["count"] == 1
    assert room_a["reservations"] == [
        {
            "id": created["id"],
            "start_time": "10:00",
            "end_time": "11:00",
            "reserver_name": "홍길동",
        }
    ]
