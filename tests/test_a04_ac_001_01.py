def test_AC_001_01_list_reservations_filters_by_date(client):
    res1 = client.post(
        "/api/reservations",
        json={
            "room": "A회의실",
            "date": "2026-12-14",
            "start_time": "10:00",
            "end_time": "11:00",
            "reserver_name": "김민지",
            "cancel_password": "1234",
            "purpose": "주간 업무 회의",
        },
    )
    assert res1.status_code == 201

    res2 = client.post(
        "/api/reservations",
        json={
            "room": "B회의실",
            "date": "2026-12-14",
            "start_time": "14:00",
            "end_time": "15:00",
            "reserver_name": "이서연",
            "cancel_password": "5678",
        },
    )
    assert res2.status_code == 201

    res3 = client.post(
        "/api/reservations",
        json={
            "room": "A회의실",
            "date": "2026-12-15",
            "start_time": "10:00",
            "end_time": "11:00",
            "reserver_name": "박준호",
            "cancel_password": "4321",
            "purpose": "다른 날 회의",
        },
    )
    assert res3.status_code == 201

    day1 = client.get("/api/reservations", params={"date": "2026-12-14"})
    assert day1.status_code == 200
    body1 = day1.json()
    assert body1["date"] == "2026-12-14"
    assert [r["room"] for r in body1["rooms"]] == ["A회의실", "B회의실", "C회의실"]

    room_a1, room_b1, room_c1 = body1["rooms"]
    assert room_a1["count"] == 1
    assert len(room_a1["reservations"]) == 1
    assert room_a1["reservations"][0]["reserver_name"] == "김민지"
    assert room_a1["reservations"][0]["purpose"] == "주간 업무 회의"
    assert room_a1["reservations"][0]["start_time"] == "10:00"
    assert room_a1["reservations"][0]["end_time"] == "11:00"

    assert room_b1["count"] == 1
    assert room_b1["reservations"][0]["reserver_name"] == "이서연"
    assert room_b1["reservations"][0]["purpose"] is None

    assert room_c1["count"] == 0
    assert room_c1["reservations"] == []
    assert "박준호" not in day1.text
    assert "다른 날 회의" not in day1.text
    assert "password" not in day1.text

    day2 = client.get("/api/reservations", params={"date": "2026-12-15"})
    assert day2.status_code == 200
    body2 = day2.json()
    assert body2["date"] == "2026-12-15"
    room_a2, room_b2, room_c2 = body2["rooms"]
    assert room_a2["count"] == 1
    assert room_a2["reservations"][0]["reserver_name"] == "박준호"
    assert room_a2["reservations"][0]["purpose"] == "다른 날 회의"
    assert room_b2["count"] == 0 and room_b2["reservations"] == []
    assert room_c2["count"] == 0 and room_c2["reservations"] == []
    assert "김민지" not in day2.text
    assert "이서연" not in day2.text
