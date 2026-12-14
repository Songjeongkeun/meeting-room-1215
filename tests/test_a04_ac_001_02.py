def test_AC_001_02_list_reservations_empty_date(client):
    create_res = client.post(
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
    assert create_res.status_code == 201

    cancelled_res = client.post(
        "/api/reservations",
        json={
            "room": "B회의실",
            "date": "2026-12-15",
            "start_time": "14:00",
            "end_time": "15:00",
            "reserver_name": "이두리",
            "cancel_password": "5678",
        },
    )
    assert cancelled_res.status_code == 201
    cancel_action = client.post(
        f"/api/reservations/{cancelled_res.json()['id']}/cancel",
        json={"cancel_password": "5678"},
    )
    assert cancel_action.status_code == 200

    res = client.get("/api/reservations", params={"date": "2026-12-15"})
    assert res.status_code == 200

    body = res.json()
    assert body["date"] == "2026-12-15"
    assert [room["room"] for room in body["rooms"]] == ["A회의실", "B회의실", "C회의실"]
    assert all(room["count"] == 0 for room in body["rooms"])
    assert all(room["reservations"] == [] for room in body["rooms"])

    empty_res = client.get("/api/reservations", params={"date": "2026-12-20"})
    assert empty_res.status_code == 200
    empty_body = empty_res.json()
    assert empty_body["date"] == "2026-12-20"
    assert empty_body["rooms"] == [
        {"room": "A회의실", "count": 0, "reservations": []},
        {"room": "B회의실", "count": 0, "reservations": []},
        {"room": "C회의실", "count": 0, "reservations": []},
    ]
