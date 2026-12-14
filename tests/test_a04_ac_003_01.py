def test_AC_003_01_cancel_with_valid_password_removes_from_list(client):
    date = "2026-12-14"
    create_res = client.post(
        "/api/reservations",
        json={
            "room": "A회의실",
            "date": date,
            "start_time": "10:00",
            "end_time": "11:00",
            "reserver_name": "홍길동",
            "cancel_password": "1234",
            "purpose": "주간 업무 회의",
        },
    )
    assert create_res.status_code == 201
    reservation_id = create_res.json()["id"]

    before_res = client.get("/api/reservations", params={"date": date})
    assert before_res.status_code == 200
    before_room_a = next(r for r in before_res.json()["rooms"] if r["room"] == "A회의실")
    assert before_room_a["count"] == 1
    assert [item["id"] for item in before_room_a["reservations"]] == [reservation_id]

    cancel_res = client.post(
        f"/api/reservations/{reservation_id}/cancel",
        json={"cancel_password": "1234"},
    )
    assert cancel_res.status_code == 200
    assert cancel_res.json() == {"id": reservation_id, "status": "취소됨"}

    after_res = client.get("/api/reservations", params={"date": date})
    assert after_res.status_code == 200
    after_room_a = next(r for r in after_res.json()["rooms"] if r["room"] == "A회의실")
    assert after_room_a["count"] == 0
    assert after_room_a["reservations"] == []
