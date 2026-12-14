def test_AC_001_03_list_reservations_includes_purpose(client):
    date = "2026-12-14"

    res_with_purpose = client.post(
        "/api/reservations",
        json={
            "room": "A회의실",
            "date": date,
            "start_time": "09:00",
            "end_time": "10:00",
            "reserver_name": "김민지",
            "cancel_password": "1234",
            "purpose": "주간 업무 회의",
        },
    )
    assert res_with_purpose.status_code == 201

    res_without_purpose = client.post(
        "/api/reservations",
        json={
            "room": "B회의실",
            "date": date,
            "start_time": "10:00",
            "end_time": "11:00",
            "reserver_name": "홍길동",
            "cancel_password": "5678",
        },
    )
    assert res_without_purpose.status_code == 201

    res_blank_purpose = client.post(
        "/api/reservations",
        json={
            "room": "A회의실",
            "date": date,
            "start_time": "11:00",
            "end_time": "12:00",
            "reserver_name": "이영희",
            "cancel_password": "4321",
            "purpose": "",
        },
    )
    assert res_blank_purpose.status_code == 201

    res = client.get("/api/reservations", params={"date": date})
    assert res.status_code == 200
    assert "password" not in res.text

    body = res.json()
    assert body["date"] == date
    rooms_by_name = {room["room"]: room for room in body["rooms"]}
    assert list(rooms_by_name.keys()) == ["A회의실", "B회의실", "C회의실"]

    room_a_items = rooms_by_name["A회의실"]["reservations"]
    assert rooms_by_name["A회의실"]["count"] == 2
    assert set(room_a_items[0].keys()) == {
        "id",
        "start_time",
        "end_time",
        "reserver_name",
        "purpose",
    }
    assert room_a_items[0]["reserver_name"] == "김민지"
    assert room_a_items[0]["purpose"] == "주간 업무 회의"
    assert room_a_items[1]["reserver_name"] == "이영희"
    assert room_a_items[1]["purpose"] is None

    room_b_items = rooms_by_name["B회의실"]["reservations"]
    assert rooms_by_name["B회의실"]["count"] == 1
    assert room_b_items[0]["reserver_name"] == "홍길동"
    assert room_b_items[0]["purpose"] is None

    assert rooms_by_name["C회의실"]["count"] == 0
    assert rooms_by_name["C회의실"]["reservations"] == []
