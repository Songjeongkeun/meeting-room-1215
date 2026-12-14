def _create_reservation(client, **overrides):
    payload = {
        "room": "A회의실",
        "date": "2026-12-14",
        "start_time": "10:00",
        "end_time": "11:00",
        "reserver_name": "김민지",
        "cancel_password": "1234",
        "purpose": "주간 업무 회의",
    }
    payload.update(overrides)
    res = client.post("/api/reservations", json=payload)
    assert res.status_code == 201
    return res.json()


def test_AC_001_01_list_reservations_filters_by_date(client):
    r1 = _create_reservation(
        client,
        room="A회의실",
        date="2026-12-14",
        start_time="13:00",
        end_time="14:00",
        reserver_name="이서연",
        purpose="스프린트 리뷰",
    )
    r2 = _create_reservation(
        client,
        room="A회의실",
        date="2026-12-14",
        start_time="09:00",
        end_time="10:00",
        reserver_name="김민지",
        purpose=None,
    )
    r3 = _create_reservation(
        client,
        room="B회의실",
        date="2026-12-14",
        start_time="11:00",
        end_time="12:00",
        reserver_name="최유진",
        purpose="디자인 검토",
    )
    cancelled = _create_reservation(
        client,
        room="C회의실",
        date="2026-12-14",
        start_time="15:00",
        end_time="16:00",
        reserver_name="취소자",
        purpose="취소될 회의",
    )
    cancel_res = client.post(
        f"/api/reservations/{cancelled['id']}/cancel",
        json={"cancel_password": "1234"},
    )
    assert cancel_res.status_code == 200

    other_day = _create_reservation(
        client,
        room="A회의실",
        date="2026-12-15",
        start_time="10:00",
        end_time="11:00",
        reserver_name="박준호",
        purpose="다음날 회의",
    )

    res_dec14 = client.get("/api/reservations", params={"date": "2026-12-14"})
    assert res_dec14.status_code == 200
    body_14 = res_dec14.json()

    assert body_14["date"] == "2026-12-14"
    assert [room["room"] for room in body_14["rooms"]] == ["A회의실", "B회의실", "C회의실"]

    room_a, room_b, room_c = body_14["rooms"]
    assert room_a["count"] == 2
    assert room_a["reservations"] == [
        {
            "id": r2["id"],
            "start_time": "09:00",
            "end_time": "10:00",
            "reserver_name": "김민지",
            "purpose": None,
        },
        {
            "id": r1["id"],
            "start_time": "13:00",
            "end_time": "14:00",
            "reserver_name": "이서연",
            "purpose": "스프린트 리뷰",
        },
    ]

    assert room_b["count"] == 1
    assert room_b["reservations"] == [
        {
            "id": r3["id"],
            "start_time": "11:00",
            "end_time": "12:00",
            "reserver_name": "최유진",
            "purpose": "디자인 검토",
        }
    ]

    assert room_c["count"] == 0
    assert room_c["reservations"] == []

    all_ids_14 = [item["id"] for room in body_14["rooms"] for item in room["reservations"]]
    assert other_day["id"] not in all_ids_14
    assert cancelled["id"] not in all_ids_14
    assert "박준호" not in res_dec14.text
    assert "password" not in res_dec14.text

    res_dec15 = client.get("/api/reservations", params={"date": "2026-12-15"})
    assert res_dec15.status_code == 200
    body_15 = res_dec15.json()
    assert body_15["date"] == "2026-12-15"
    assert body_15["rooms"][0]["count"] == 1
    assert [item["id"] for item in body_15["rooms"][0]["reservations"]] == [other_day["id"]]
    assert body_15["rooms"][1]["count"] == 0
    assert body_15["rooms"][2]["count"] == 0
