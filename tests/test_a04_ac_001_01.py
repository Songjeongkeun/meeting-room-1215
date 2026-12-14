def test_AC_001_01_get_reservations_filters_by_date(client):
    res_14_a_late = client.post(
        "/api/reservations",
        json={
            "room": "A회의실",
            "date": "2026-12-14",
            "start_time": "14:00",
            "end_time": "15:00",
            "reserver_name": "김민지",
            "cancel_password": "1234",
        },
    )
    assert res_14_a_late.status_code == 201

    res_14_a_early = client.post(
        "/api/reservations",
        json={
            "room": "A회의실",
            "date": "2026-12-14",
            "start_time": "09:00",
            "end_time": "10:00",
            "reserver_name": "이서연",
            "cancel_password": "1234",
        },
    )
    assert res_14_a_early.status_code == 201

    res_14_b_cancelled = client.post(
        "/api/reservations",
        json={
            "room": "B회의실",
            "date": "2026-12-14",
            "start_time": "11:00",
            "end_time": "12:00",
            "reserver_name": "최유진",
            "cancel_password": "5678",
        },
    )
    assert res_14_b_cancelled.status_code == 201
    cancelled_id = res_14_b_cancelled.json()["id"]
    assert (
        client.post(
            f"/api/reservations/{cancelled_id}/cancel",
            json={"cancel_password": "5678"},
        ).status_code
        == 200
    )

    res_15_b = client.post(
        "/api/reservations",
        json={
            "room": "B회의실",
            "date": "2026-12-15",
            "start_time": "10:00",
            "end_time": "11:00",
            "reserver_name": "박준호",
            "cancel_password": "9999",
        },
    )
    assert res_15_b.status_code == 201

    response = client.get("/api/reservations", params={"date": "2026-12-14"})
    assert response.status_code == 200
    body = response.json()

    assert body["date"] == "2026-12-14"
    assert [room["room"] for room in body["rooms"]] == ["A회의실", "B회의실", "C회의실"]

    room_a, room_b, room_c = body["rooms"]
    assert room_a["count"] == 2
    assert [item["reserver_name"] for item in room_a["reservations"]] == ["이서연", "김민지"]
    assert [item["start_time"] for item in room_a["reservations"]] == ["09:00", "14:00"]
    assert [item["end_time"] for item in room_a["reservations"]] == ["10:00", "15:00"]
    for item in room_a["reservations"]:
        assert set(item.keys()) == {"id", "start_time", "end_time", "reserver_name"}

    assert room_b["count"] == 0
    assert room_b["reservations"] == []
    assert room_c["count"] == 0
    assert room_c["reservations"] == []

    assert "박준호" not in response.text
    assert "최유진" not in response.text
    assert "password" not in response.text

    response_15 = client.get("/api/reservations", params={"date": "2026-12-15"})
    assert response_15.status_code == 200
    body_15 = response_15.json()
    assert body_15["date"] == "2026-12-15"
    assert body_15["rooms"][0]["count"] == 0
    assert body_15["rooms"][1]["count"] == 1
    assert body_15["rooms"][1]["reservations"][0]["reserver_name"] == "박준호"
    assert "김민지" not in response_15.text
    assert "이서연" not in response_15.text
