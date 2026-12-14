def test_AC_001_02_get_reservations_returns_empty_for_unbooked_date(client):
    create_res = client.post(
        "/api/reservations",
        json={
            "room": "A회의실",
            "date": "2026-12-14",
            "start_time": "10:00",
            "end_time": "11:00",
            "reserver_name": "김민지",
            "cancel_password": "1234",
        },
    )
    assert create_res.status_code == 201

    res = client.get("/api/reservations", params={"date": "2030-01-01"})
    assert res.status_code == 200

    body = res.json()
    assert body["date"] == "2030-01-01"
    assert [room["room"] for room in body["rooms"]] == ["A회의실", "B회의실", "C회의실"]
    assert all(room["count"] == 0 and room["reservations"] == [] for room in body["rooms"])
