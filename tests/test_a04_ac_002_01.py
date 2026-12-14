def test_AC_002_01_create_reservation_appears_in_list(client):
    target_date = "2026-12-14"

    before_res = client.get("/api/reservations", params={"date": target_date})
    assert before_res.status_code == 200
    before_body = before_res.json()
    assert all(room["count"] == 0 and room["reservations"] == [] for room in before_body["rooms"])

    payload = {
        "room": "B회의실",
        "date": target_date,
        "start_time": "14:00",
        "end_time": "15:30",
        "reserver_name": "김하나",
        "cancel_password": "4321",
        "purpose": "스프린트 계획 회의",
    }
    create_res = client.post("/api/reservations", json=payload)
    assert create_res.status_code == 201
    created = create_res.json()
    assert created == {
        "id": created["id"],
        "room": "B회의실",
        "date": target_date,
        "start_time": "14:00",
        "end_time": "15:30",
        "reserver_name": "김하나",
        "purpose": "스프린트 계획 회의",
        "status": "예약됨",
    }
    assert "4321" not in create_res.text
    assert "password" not in create_res.text

    list_res = client.get("/api/reservations", params={"date": target_date})
    assert list_res.status_code == 200
    list_body = list_res.json()
    assert list_body["date"] == target_date
    assert "4321" not in list_res.text
    assert "password" not in list_res.text

    rooms_by_name = {room["room"]: room for room in list_body["rooms"]}
    assert rooms_by_name["A회의실"]["count"] == 0
    assert rooms_by_name["A회의실"]["reservations"] == []
    assert rooms_by_name["C회의실"]["count"] == 0
    assert rooms_by_name["C회의실"]["reservations"] == []

    room_b = rooms_by_name["B회의실"]
    assert room_b["count"] == 1
    assert room_b["reservations"] == [
        {
            "id": created["id"],
            "start_time": "14:00",
            "end_time": "15:30",
            "reserver_name": "김하나",
            "purpose": "스프린트 계획 회의",
        }
    ]
