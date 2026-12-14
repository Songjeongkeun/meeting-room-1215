import sqlite3

DATE = "2026-12-14"


def book(client, **over):
    body = {"room": "A회의실", "date": DATE, "start_time": "10:00", "end_time": "11:00",
            "reserver_name": "홍길동", "cancel_password": "1234"}
    body.update(over)
    res = client.post("/api/reservations", json=body)
    assert res.status_code == 201
    return res.json()["id"]


def cancel(client, rid, pw="1234"):
    return client.post(f"/api/reservations/{rid}/cancel", json={"cancel_password": pw})


def room_a(client):
    return client.get("/api/reservations", params={"date": DATE}).json()["rooms"][0]


def test_AC_003_01_correct_password_removes_reservation(client, db_path):
    rid = book(client)
    res = cancel(client, rid)
    assert res.status_code == 200
    assert res.json() == {"id": rid, "status": "취소됨"}
    assert room_a(client)["reservations"] == []
    conn = sqlite3.connect(db_path)
    row = conn.execute("SELECT status, cancelled_at, password_hash FROM reservations WHERE id=?",
                       (rid,)).fetchone()
    conn.close()
    assert row[0] == "취소됨" and row[1] is not None and row[2] != "1234"  # 기록은 남는다
    # 같은 시간은 다시 예약할 수 있다
    book(client, reserver_name="새예약")
    assert room_a(client)["count"] == 1


def test_AC_003_02_wrong_password_keeps_reservation(client):
    rid = book(client, purpose="유지될 예약")
    res = cancel(client, rid, "0000")
    assert res.status_code == 403
    assert res.json()["message"] == "비밀번호가 맞지 않습니다"
    items = room_a(client)["reservations"]
    assert [i["id"] for i in items] == [rid]
    assert items[0]["purpose"] == "유지될 예약"
    assert cancel(client, rid).status_code == 200  # 다시 입력하면 취소된다


def test_cancel_not_found_format_and_already_cancelled(client):
    assert cancel(client, 999).status_code == 404
    rid = book(client)
    for bad in ["12", "abcd", "12345"]:
        res = cancel(client, rid, bad)
        assert res.status_code == 422
        assert res.json()["message"] == "취소 비밀번호는 숫자 4자리입니다"
    assert client.post(f"/api/reservations/{rid}/cancel", json={}).status_code == 422
    assert cancel(client, rid).status_code == 200
    again = cancel(client, rid)
    assert again.status_code == 409
    assert again.json()["message"] == "이미 취소된 예약입니다"


def test_cancel_storage_failure_keeps_state(client, monkeypatch):
    import app.repository as repository

    rid = book(client)

    def boom(*args, **kwargs):
        raise sqlite3.OperationalError("locked")

    monkeypatch.setattr(repository, "mark_cancelled", boom)
    res = cancel(client, rid)
    assert res.status_code == 500
    assert res.json()["message"] == "취소하지 못했습니다. 다시 시도해 주세요"
    monkeypatch.undo()
    assert room_a(client)["count"] == 1
