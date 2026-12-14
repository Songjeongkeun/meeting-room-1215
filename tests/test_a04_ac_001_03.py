DATE = "2026-12-14"


def test_AC_001_03_list_reservations_includes_purpose(client):
    create_with_purpose = client.post(
        "/api/reservations",
        json={
            "room": "A회의실",
            "date": DATE,
            "start_time": "09:00",
            "end_time": "10:00",
            "reserver_name": "김민지",
            "cancel_password": "1234",
            "purpose": "주간 업무 회의",
        },
    )
    assert create_with_purpose.status_code == 201

    create_without_purpose = client.post(
        "/api/reservations",
        json={
            "room": "A회의실",
            "date": DATE,
            "start_time": "11:00",
            "end_time": "12:00",
            "reserver_name": "홍길동",
            "cancel_password": "5678",
        },
    )
    assert create_without_purpose.status_code == 201

    create_other_room = client.post(
        "/api/reservations",
        json={
            "room": "B회의실",
            "date": DATE,
            "start_time": "14:00",
            "end_time": "15:00",
            "reserver_name": "이영희",
            "cancel_password": "9012",
            "purpose": "분기 계획 리뷰",
        },
    )
    assert create_other_room.status_code == 201

    res = client.get("/api/reservations", params={"date": DATE})
    assert res.status_code == 200
    body = res.json()
    assert body["date"] == DATE

    rooms = {room["room"]: room for room in body["rooms"]}
    room_a_items = rooms["A회의실"]["reservations"]
    assert rooms["A회의실"]["count"] == 2
    assert room_a_items[0]["reserver_name"] == "김민지"
    assert room_a_items[0]["purpose"] == "주간 업무 회의"
    assert set(room_a_items[0].keys()) == {"id", "start_time", "end_time", "reserver_name", "purpose"}
    assert room_a_items[1]["reserver_name"] == "홍길동"
    assert room_a_items[1]["purpose"] is None

    room_b_items = rooms["B회의실"]["reservations"]
    assert rooms["B회의실"]["count"] == 1
    assert room_b_items[0]["reserver_name"] == "이영희"
    assert room_b_items[0]["purpose"] == "분기 계획 리뷰"
    assert "password" not in res.text
