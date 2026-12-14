import pytest

DATE = "2026-12-14"


def post(client, **over):
    body = {"room": "A회의실", "date": DATE, "start_time": "10:00", "end_time": "11:00",
            "reserver_name": "홍길동", "cancel_password": "1234"}
    body.update(over)
    return client.post("/api/reservations", json=body)


def get_day(client, date):
    res = client.get("/api/reservations", params={"date": date})
    assert res.status_code == 200
    return res.json()


def test_AC_001_01_only_selected_date_is_listed(client):
    post(client, date="2026-12-14", reserver_name="김민지")
    post(client, date="2026-12-15", reserver_name="박준호")
    body = get_day(client, "2026-12-14")
    assert body["date"] == "2026-12-14"
    assert [r["room"] for r in body["rooms"]] == ["A회의실", "B회의실", "C회의실"]
    assert body["rooms"][0]["count"] == 1
    assert body["rooms"][0]["reservations"][0]["reserver_name"] == "김민지"
    assert "박준호" not in str(body)
    assert "password" not in str(body)


def test_AC_001_01_sorted_by_start_time_and_cancelled_excluded(client):
    post(client, start_time="13:00", end_time="14:00", reserver_name="나중")
    post(client, start_time="09:00", end_time="10:00", reserver_name="먼저")
    gone = post(client, start_time="15:00", end_time="16:00", reserver_name="취소").json()
    client.post(f"/api/reservations/{gone['id']}/cancel", json={"cancel_password": "1234"})
    room_a = get_day(client, DATE)["rooms"][0]
    assert room_a["count"] == 2
    assert [i["reserver_name"] for i in room_a["reservations"]] == ["먼저", "나중"]


def test_AC_001_02_date_without_reservations_has_all_rooms_with_count_zero(client):
    body = get_day(client, "2030-01-01")
    assert len(body["rooms"]) == 3
    assert all(r["count"] == 0 and r["reservations"] == [] for r in body["rooms"])


def test_AC_001_03_response_includes_purpose_or_null(client):
    post(client, purpose="주간 업무 회의")
    post(client, start_time="12:00", end_time="13:00", reserver_name="목적없음")
    items = get_day(client, DATE)["rooms"][0]["reservations"]
    assert items[0]["purpose"] == "주간 업무 회의"
    assert items[0]["reserver_name"] == "홍길동"
    assert items[1]["purpose"] is None
    assert set(items[0]) == {"id", "start_time", "end_time", "reserver_name", "purpose"}


@pytest.mark.parametrize("params", [{}, {"date": "2026-13-40"}, {"date": "abc"}, {"date": "20261214"}])
def test_list_with_bad_date_is_422(client, params):
    res = client.get("/api/reservations", params=params)
    assert res.status_code == 422
    assert res.json()["message"] == "날짜 형식이 올바르지 않습니다"
