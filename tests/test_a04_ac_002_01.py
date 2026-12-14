def test_AC_002_01_create_reservation_appears_in_list(client):
    target_date = "2026-12-14"

    before_res = client.get("/api/reservations", params={"date": target_date})
    assert before_res.status_code == 200
    before_body = before_res.json()
    assert all(r["count"] == 0 and r["reservations"] == [] for r in before_body["rooms"])

    payload = {
        "room": "A회의실",
        "date": target_date,
        "start_time": "10:00",
        "end_time": "11:00",
        "reserver_name": "홍길동",
        "cancel_password": "1234",
        "purpose": "주간 업무 회의",
    }
    create_res = client.post("/api/reservations", json=payload)
    assert create_res.status_code == 201
    created = create_res.json()
    assert created["room"] == "A회의실"
    assert created["date"] == target_date
    assert created["start_time"] == "10:00"
    assert created["end_time"] == "11:00"
    assert created["reserver_name"] == "홍길동"
    assert created["purpose"] == "주간 업무 회의"
    assert created["status"] == "예약됨"
    assert "cancel_password" not in created
    assert "password_hash" not in created

    after_res = client.get("/api/reservations", params={"date": target_date})
    assert after_res.status_code == 200
    after_body = after_res.json()
    assert after_body["date"] == target_date

    rooms_by_name = {r["room"]: r for r in after_body["rooms"]}
    room_a = rooms_by_name["A회의실"]
    assert room_a["count"] == 1
    assert room_a["reservations"] == [
        {
            "id": created["id"],
            "start_time": "10:00",
            "end_time": "11:00",
            "reserver_name": "홍길동",
            "purpose": "주간 업무 회의",
        }
    ]
    assert rooms_by_name["B회의실"]["count"] == 0
    assert rooms_by_name["B회의실"]["reservations"] == []
    assert rooms_by_name["C회의실"]["count"] == 0
    assert rooms_by_name["C회의실"]["reservations"] == []
