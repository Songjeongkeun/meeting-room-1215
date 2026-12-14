def test_AC_001_03_list_includes_purpose_or_null(client):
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
    created_with_purpose = res_with_purpose.json()
    assert created_with_purpose["purpose"] == "주간 업무 회의"

    res_without_purpose = client.post(
        "/api/reservations",
        json={
            "room": "A회의실",
            "date": date,
            "start_time": "11:00",
            "end_time": "12:00",
            "reserver_name": "박준호",
            "cancel_password": "5678",
        },
    )
    assert res_without_purpose.status_code == 201
    created_without_purpose = res_without_purpose.json()
    assert created_without_purpose["purpose"] is None

    res_blank_purpose = client.post(
        "/api/reservations",
        json={
            "room": "B회의실",
            "date": date,
            "start_time": "14:00",
            "end_time": "15:00",
            "reserver_name": "이서연",
            "cancel_password": "9012",
            "purpose": "   ",
        },
    )
    assert res_blank_purpose.status_code == 201
    created_blank_purpose = res_blank_purpose.json()
    assert created_blank_purpose["purpose"] is None

    list_res = client.get("/api/reservations", params={"date": date})
    assert list_res.status_code == 200
    body = list_res.json()
    assert body["date"] == date

    rooms = {r["room"]: r for r in body["rooms"]}
    assert list(rooms.keys()) == ["A회의실", "B회의실", "C회의실"]

    room_a_items = rooms["A회의실"]["reservations"]
    assert rooms["A회의실"]["count"] == 2
    assert len(room_a_items) == 2

    assert room_a_items[0] == {
        "id": created_with_purpose["id"],
        "start_time": "09:00",
        "end_time": "10:00",
        "reserver_name": "김민지",
        "purpose": "주간 업무 회의",
    }
    assert room_a_items[1] == {
        "id": created_without_purpose["id"],
        "start_time": "11:00",
        "end_time": "12:00",
        "reserver_name": "박준호",
        "purpose": None,
    }

    room_b_items = rooms["B회의실"]["reservations"]
    assert rooms["B회의실"]["count"] == 1
    assert room_b_items[0] == {
        "id": created_blank_purpose["id"],
        "start_time": "14:00",
        "end_time": "15:00",
        "reserver_name": "이서연",
        "purpose": None,
    }

    assert "password" not in list_res.text
    assert "1234" not in list_res.text
