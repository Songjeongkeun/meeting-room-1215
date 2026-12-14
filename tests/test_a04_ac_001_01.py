def test_AC_001_01_list_reservations_by_date(client):
    r1 = client.post(
        "/api/reservations",
        json={
            "room": "A회의실",
            "date": "2026-12-14",
            "start_time": "14:00",
            "end_time": "15:00",
            "reserver_name": "김민지",
            "cancel_password": "1234",
            "purpose": "주간 업무 회의",
        },
    )
    assert r1.status_code == 201

    r2 = client.post(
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
    assert r2.status_code == 201

    r3 = client.post(
        "/api/reservations",
        json={
            "room": "B회의실",
            "date": "2026-12-14",
            "start_time": "11:00",
            "end_time": "12:00",
            "reserver_name": "박도현",
            "cancel_password": "1234",
            "purpose": "디자인 리뷰",
        },
    )
    assert r3.status_code == 201

    r_cancelled = client.post(
        "/api/reservations",
        json={
            "room": "C회의실",
            "date": "2026-12-14",
            "start_time": "16:00",
            "end_time": "17:00",
            "reserver_name": "최취소",
            "cancel_password": "1234",
        },
    )
    assert r_cancelled.status_code == 201
    cancel_res = client.post(
        f"/api/reservations/{r_cancelled.json()['id']}/cancel",
        json={"cancel_password": "1234"},
    )
    assert cancel_res.status_code == 200

    r_other_day = client.post(
        "/api/reservations",
        json={
            "room": "A회의실",
            "date": "2026-12-15",
            "start_time": "10:00",
            "end_time": "11:00",
            "reserver_name": "정다른날",
            "cancel_password": "5678",
            "purpose": "다음날 회의",
        },
    )
    assert r_other_day.status_code == 201

    res_day1 = client.get("/api/reservations", params={"date": "2026-12-14"})
    assert res_day1.status_code == 200
    body_day1 = res_day1.json()
    assert body_day1["date"] == "2026-12-14"
    assert [room["room"] for room in body_day1["rooms"]] == ["A회의실", "B회의실", "C회의실"]

    room_a, room_b, room_c = body_day1["rooms"]
    assert room_a["count"] == 2
    assert [item["reserver_name"] for item in room_a["reservations"]] == ["이서연", "김민지"]
    assert [item["start_time"] for item in room_a["reservations"]] == ["09:00", "14:00"]
    assert room_a["reservations"][0]["purpose"] is None
    assert room_a["reservations"][1]["purpose"] == "주간 업무 회의"

    assert room_b["count"] == 1
    assert room_b["reservations"][0]["reserver_name"] == "박도현"
    assert room_b["reservations"][0]["purpose"] == "디자인 리뷰"

    assert room_c["count"] == 0
    assert room_c["reservations"] == []

    serialized_day1 = res_day1.text
    assert "정다른날" not in serialized_day1
    assert "최취소" not in serialized_day1
    assert "password" not in serialized_day1

    res_day2 = client.get("/api/reservations", params={"date": "2026-12-15"})
    assert res_day2.status_code == 200
    body_day2 = res_day2.json()
    assert body_day2["date"] == "2026-12-15"
    assert body_day2["rooms"][0]["count"] == 1
    assert body_day2["rooms"][0]["reservations"][0]["reserver_name"] == "정다른날"
    assert body_day2["rooms"][1]["count"] == 0
    assert body_day2["rooms"][2]["count"] == 0
    assert "김민지" not in res_day2.text
    assert "박도현" not in res_day2.text
