def test_AC_002_03_allow_adjacent_start_and_end_time(client):
    date = "2026-12-14"
    first_res = client.post(
        "/api/reservations",
        json={
            "room": "A회의실",
            "date": date,
            "start_time": "10:00",
            "end_time": "11:00",
            "reserver_name": "김민지",
            "cancel_password": "1234",
            "purpose": "주간 업무 회의",
        },
    )
    assert first_res.status_code == 201
    first_body = first_res.json()
    assert first_body["status"] == "예약됨"

    adjacent_res = client.post(
        "/api/reservations",
        json={
            "room": "A회의실",
            "date": date,
            "start_time": "11:00",
            "end_time": "12:00",
            "reserver_name": "홍길동",
            "cancel_password": "5678",
            "purpose": "프로젝트 점검",
        },
    )
    assert adjacent_res.status_code == 201
    adjacent_body = adjacent_res.json()
    assert adjacent_body["room"] == "A회의실"
    assert adjacent_body["date"] == date
    assert adjacent_body["start_time"] == "11:00"
    assert adjacent_body["end_time"] == "12:00"
    assert adjacent_body["reserver_name"] == "홍길동"
    assert adjacent_body["purpose"] == "프로젝트 점검"
    assert adjacent_body["status"] == "예약됨"

    list_res = client.get("/api/reservations", params={"date": date})
    assert list_res.status_code == 200
    room_a = next(r for r in list_res.json()["rooms"] if r["room"] == "A회의실")
    assert room_a["count"] == 2
    assert [
        (item["id"], item["start_time"], item["end_time"], item["reserver_name"])
        for item in room_a["reservations"]
    ] == [
        (first_body["id"], "10:00", "11:00", "김민지"),
        (adjacent_body["id"], "11:00", "12:00", "홍길동"),
    ]
