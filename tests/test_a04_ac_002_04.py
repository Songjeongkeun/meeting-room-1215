def test_AC_002_04_purpose_optional_and_max_30_chars(client):
    date = "2026-12-14"
    base = {
        "room": "A회의실",
        "date": date,
        "reserver_name": "홍길동",
        "cancel_password": "1234",
    }

    # 1. 회의 목적 생략 시 저장 가능하며 purpose는 null
    res_omitted = client.post(
        "/api/reservations",
        json={**base, "start_time": "09:00", "end_time": "10:00"},
    )
    assert res_omitted.status_code == 201
    assert res_omitted.json()["purpose"] is None

    # 2. null, 빈 문자열, 공백만 입력한 경우에도 저장 가능하며 purpose는 null
    for idx, blank_purpose in enumerate([None, "", "   "]):
        start_hour = 10 + idx
        res_blank = client.post(
            "/api/reservations",
            json={
                **base,
                "start_time": f"{start_hour:02d}:00",
                "end_time": f"{start_hour + 1:02d}:00",
                "purpose": blank_purpose,
            },
        )
        assert res_blank.status_code == 201
        assert res_blank.json()["purpose"] is None

    # 3. 30자 이하(정확히 30자) 입력 시 정상 저장
    purpose_30 = "가" * 30
    res_max = client.post(
        "/api/reservations",
        json={
            **base,
            "start_time": "13:00",
            "end_time": "14:00",
            "purpose": purpose_30,
        },
    )
    assert res_max.status_code == 201
    assert res_max.json()["purpose"] == purpose_30

    # 4. 30자 초과(31자) 입력 시 422 오류 반환 및 저장되지 않음
    res_over = client.post(
        "/api/reservations",
        json={
            **base,
            "start_time": "14:00",
            "end_time": "15:00",
            "purpose": "가" * 31,
        },
    )
    assert res_over.status_code == 422
    assert res_over.json()["message"] == "회의 목적은 30자 이하로 입력해 주세요"

    # 5. 조회 API 결과에서도 저장된 5건과 각 purpose 값 확인
    list_res = client.get("/api/reservations", params={"date": date})
    assert list_res.status_code == 200
    room_a = list_res.json()["rooms"][0]
    assert room_a["count"] == 5
    assert [item["purpose"] for item in room_a["reservations"]] == [
        None,
        None,
        None,
        None,
        purpose_30,
    ]
