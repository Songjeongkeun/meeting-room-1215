import sqlite3


def test_AC_003_02_cancel_with_wrong_password_keeps_reservation(client, db_path):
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

    cancel_res = client.post(
        f"/api/reservations/{reservation_id}/cancel",
        json={"cancel_password": "0000"},
    )
    assert cancel_res.status_code == 403
    assert cancel_res.json()["message"] == "비밀번호가 맞지 않습니다"

    list_res = client.get("/api/reservations", params={"date": date})
    assert list_res.status_code == 200
    room_a = next(r for r in list_res.json()["rooms"] if r["room"] == "A회의실")
    assert room_a["count"] == 1
    assert room_a["reservations"] == [
        {
            "id": reservation_id,
            "start_time": "10:00",
            "end_time": "11:00",
            "reserver_name": "홍길동",
            "purpose": "주간 업무 회의",
        }
    ]

    conn = sqlite3.connect(db_path)
    try:
        row = conn.execute(
            "SELECT status, cancelled_at FROM reservations WHERE id = ?",
            (reservation_id,),
        ).fetchone()
    finally:
        conn.close()
    assert row == ("예약됨", None)

    overlap_res = client.post(
        "/api/reservations",
        json={
            "room": "A회의실",
            "date": date,
            "start_time": "10:00",
            "end_time": "11:00",
            "reserver_name": "김철수",
            "cancel_password": "5678",
        },
    )
    assert overlap_res.status_code == 409
    assert overlap_res.json()["message"] == "이미 예약된 시간입니다"
