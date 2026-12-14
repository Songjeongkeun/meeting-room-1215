def _create_reservation(client, *, room, date, start_time, end_time, reserver_name, cancel_password="1234"):
    res = client.post(
        "/api/reservations",
        json={
            "room": room,
            "date": date,
            "start_time": start_time,
            "end_time": end_time,
            "reserver_name": reserver_name,
            "cancel_password": cancel_password,
        },
    )
    assert res.status_code == 201
    return res.json()


def test_AC_001_01_api_filter_reservations_by_date(client):
    r_dec14_late = _create_reservation(
        client,
        room="A회의실",
        date="2026-12-14",
        start_time="14:00",
        end_time="15:00",
        reserver_name="이서연",
    )
    r_dec14_early = _create_reservation(
        client,
        room="A회의실",
        date="2026-12-14",
        start_time="09:00",
        end_time="10:00",
        reserver_name="김민지",
    )
    r_dec14_room_b = _create_reservation(
        client,
        room="B회의실",
        date="2026-12-14",
        start_time="11:00",
        end_time="12:00",
        reserver_name="최유나",
    )
    r_dec14_cancelled = _create_reservation(
        client,
        room="C회의실",
        date="2026-12-14",
        start_time="13:00",
        end_time="14:00",
        reserver_name="취소자",
    )
    cancel_res = client.post(
        f"/api/reservations/{r_dec14_cancelled['id']}/cancel",
        json={"cancel_password": "1234"},
    )
    assert cancel_res.status_code == 200

    r_dec15 = _create_reservation(
        client,
        room="A회의실",
        date="2026-12-15",
        start_time="10:00",
        end_time="11:00",
        reserver_name="박준호",
    )

    res_14 = client.get("/api/reservations", params={"date": "2026-12-14"})
    assert res_14.status_code == 200
    body_14 = res_14.json()
    assert body_14["date"] == "2026-12-14"
    assert [room["room"] for room in body_14["rooms"]] == ["A회의실", "B회의실", "C회의실"]

    rooms_14 = {room["room"]: room for room in body_14["rooms"]}
    assert rooms_14["A회의실"]["count"] == 2
    assert rooms_14["A회의실"]["reservations"] == [
        {
            "id": r_dec14_early["id"],
            "start_time": "09:00",
            "end_time": "10:00",
            "reserver_name": "김민지",
        },
        {
            "id": r_dec14_late["id"],
            "start_time": "14:00",
            "end_time": "15:00",
            "reserver_name": "이서연",
        },
    ]
    assert rooms_14["B회의실"]["count"] == 1
    assert rooms_14["B회의실"]["reservations"] == [
        {
            "id": r_dec14_room_b["id"],
            "start_time": "11:00",
            "end_time": "12:00",
            "reserver_name": "최유나",
        }
    ]
    assert rooms_14["C회의실"]["count"] == 0
    assert rooms_14["C회의실"]["reservations"] == []
    assert "박준호" not in res_14.text
    assert "취소자" not in res_14.text
    assert "password" not in res_14.text

    res_15 = client.get("/api/reservations", params={"date": "2026-12-15"})
    assert res_15.status_code == 200
    body_15 = res_15.json()
    assert body_15["date"] == "2026-12-15"
    rooms_15 = {room["room"]: room for room in body_15["rooms"]}
    assert rooms_15["A회의실"]["count"] == 1
    assert rooms_15["A회의실"]["reservations"] == [
        {
            "id": r_dec15["id"],
            "start_time": "10:00",
            "end_time": "11:00",
            "reserver_name": "박준호",
        }
    ]
    assert rooms_15["B회의실"]["count"] == 0
    assert rooms_15["C회의실"]["count"] == 0
    assert "김민지" not in res_15.text
    assert "이서연" not in res_15.text
    assert "최유나" not in res_15.text
