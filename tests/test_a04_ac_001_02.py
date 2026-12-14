def test_AC_001_02_list_empty_date_returns_zero_counts(client):
    create_res = client.post(
        "/api/reservations",
        json={
            "room": "A회의실",
            "date": "2026-12-14",
            "start_time": "10:00",
            "end_time": "11:00",
            "reserver_name": "홍길동",
            "cancel_password": "1234",
            "purpose": "주간 회의",
        },
    )
    assert create_res.status_code == 201

    empty_date = "2026-12-20"
    res = client.get("/api/reservations", params={"date": empty_date})
    assert res.status_code == 200
    body = res.json()
    assert body == {
        "date": empty_date,
        "rooms": [
            {"room": "A회의실", "count": 0, "reservations": []},
            {"room": "B회의실", "count": 0, "reservations": []},
            {"room": "C회의실", "count": 0, "reservations": []},
        ],
    }

    cancelled_only_date = "2026-12-21"
    booked = client.post(
        "/api/reservations",
        json={
            "room": "B회의실",
            "date": cancelled_only_date,
            "start_time": "14:00",
            "end_time": "15:00",
            "reserver_name": "김민지",
            "cancel_password": "5678",
        },
    )
    assert booked.status_code == 201
    rid = booked.json()["id"]
    cancel_res = client.post(
        f"/api/reservations/{rid}/cancel",
        json={"cancel_password": "5678"},
    )
    assert cancel_res.status_code == 200

    res_after_cancel = client.get(
        "/api/reservations", params={"date": cancelled_only_date}
    )
    assert res_after_cancel.status_code == 200
    body_after_cancel = res_after_cancel.json()
    assert body_after_cancel["date"] == cancelled_only_date
    assert [r["room"] for r in body_after_cancel["rooms"]] == [
        "A회의실",
        "B회의실",
        "C회의실",
    ]
    assert all(
        r["count"] == 0 and r["reservations"] == []
        for r in body_after_cancel["rooms"]
    )
