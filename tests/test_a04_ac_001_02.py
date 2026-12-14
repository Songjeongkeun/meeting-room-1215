def test_AC_001_02_empty_date_returns_zero_counts(client):
    other_res = client.post(
        "/api/reservations",
        json={
            "room": "A회의실",
            "date": "2026-12-14",
            "start_time": "10:00",
            "end_time": "11:00",
            "reserver_name": "홍길동",
            "cancel_password": "1234",
        },
    )
    assert other_res.status_code == 201

    empty_res = client.get("/api/reservations", params={"date": "2026-12-15"})
    assert empty_res.status_code == 200
    empty_body = empty_res.json()
    assert empty_body["date"] == "2026-12-15"
    assert [r["room"] for r in empty_body["rooms"]] == ["A회의실", "B회의실", "C회의실"]
    assert all(r["count"] == 0 and r["reservations"] == [] for r in empty_body["rooms"])

    created = client.post(
        "/api/reservations",
        json={
            "room": "B회의실",
            "date": "2026-12-16",
            "start_time": "14:00",
            "end_time": "15:00",
            "reserver_name": "김민지",
            "cancel_password": "5678",
        },
    )
    assert created.status_code == 201
    rid = created.json()["id"]
    cancelled = client.post(
        f"/api/reservations/{rid}/cancel",
        json={"cancel_password": "5678"},
    )
    assert cancelled.status_code == 200

    after_cancel_res = client.get("/api/reservations", params={"date": "2026-12-16"})
    assert after_cancel_res.status_code == 200
    after_cancel_body = after_cancel_res.json()
    assert after_cancel_body["date"] == "2026-12-16"
    assert [r["room"] for r in after_cancel_body["rooms"]] == ["A회의실", "B회의실", "C회의실"]
    assert all(r["count"] == 0 and r["reservations"] == [] for r in after_cancel_body["rooms"])
