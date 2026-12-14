def test_AC_001_02_api_empty_date_returns_empty_rooms(client):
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

    empty_date = "2030-01-01"
    res = client.get("/api/reservations", params={"date": empty_date})

    assert res.status_code == 200
    body = res.json()
    assert body["date"] == empty_date
    assert [r["room"] for r in body["rooms"]] == ["A회의실", "B회의실", "C회의실"]
    assert all(r["count"] == 0 and r["reservations"] == [] for r in body["rooms"])
