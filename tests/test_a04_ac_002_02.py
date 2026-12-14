import sqlite3


def test_AC_002_02_api_overlapping_reservation_rejected(client, db_path):
    date = "2026-12-14"
    base_payload = {
        "room": "A회의실",
        "date": date,
        "start_time": "10:00",
        "end_time": "11:00",
        "reserver_name": "홍길동",
        "cancel_password": "1234",
    }

    first_res = client.post("/api/reservations", json=base_payload)
    assert first_res.status_code == 201
    first_id = first_res.json()["id"]

    overlapping_ranges = [
        ("10:00", "11:00"),
        ("10:30", "11:30"),
        ("09:30", "10:30"),
        ("10:30", "11:00"),
        ("09:00", "12:00"),
    ]

    for start_time, end_time in overlapping_ranges:
        res = client.post(
            "/api/reservations",
            json={
                "room": "A회의실",
                "date": date,
                "start_time": start_time,
                "end_time": end_time,
                "reserver_name": "김철수",
                "cancel_password": "5678",
            },
        )
        assert res.status_code == 409
        assert res.json()["message"] == "이미 예약된 시간입니다"

    list_res = client.get("/api/reservations", params={"date": date})
    assert list_res.status_code == 200
    rooms = list_res.json()["rooms"]
    room_a = next(r for r in rooms if r["room"] == "A회의실")
    assert room_a["count"] == 1
    assert room_a["reservations"] == [
        {
            "id": first_id,
            "start_time": "10:00",
            "end_time": "11:00",
            "reserver_name": "홍길동",
        }
    ]

    conn = sqlite3.connect(db_path)
    try:
        count = conn.execute("SELECT COUNT(*) FROM reservations").fetchone()[0]
    finally:
        conn.close()
    assert count == 1
