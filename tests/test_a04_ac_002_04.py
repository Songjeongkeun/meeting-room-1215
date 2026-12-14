def test_AC_002_04_optional_purpose_max_30_chars(client):
    date = "2026-12-14"
    base_payload = {
        "room": "A회의실",
        "date": date,
        "reserver_name": "홍길동",
        "cancel_password": "1234",
    }

    # 1. 회의 목적 생략 시 저장 성공 및 purpose는 null
    res_omitted = client.post(
        "/api/reservations",
        json={**base_payload, "start_time": "09:00", "end_time": "10:00"},
    )
    assert res_omitted.status_code == 201
    assert res_omitted.json()["purpose"] is None

    # 2. null, 빈 문자열, 공백 문자열 입력 시 저장 성공 및 purpose는 null
    for idx, empty_purpose in enumerate((None, "", "   ")):
        start_hour = 10 + idx
        res_empty = client.post(
            "/api/reservations",
            json={
                **base_payload,
                "start_time": f"{start_hour:02d}:00",
                "end_time": f"{start_hour + 1:02d}:00",
                "purpose": empty_purpose,
            },
        )
        assert res_empty.status_code == 201
        assert res_empty.json()["purpose"] is None

    # 3. 정확히 30자인 회의 목적은 정상 저장
    purpose_30 = "가" * 30
    res_30 = client.post(
        "/api/reservations",
        json={
            **base_payload,
            "start_time": "13:00",
            "end_time": "14:00",
            "purpose": purpose_30,
        },
    )
    assert res_30.status_code == 201
    assert res_30.json()["purpose"] == purpose_30

    # 4. 31자 이상인 회의 목적은 422로 거절되고 저장되지 않음
    purpose_31 = "가" * 31
    res_31 = client.post(
        "/api/reservations",
        json={
            **base_payload,
            "start_time": "14:00",
            "end_time": "15:00",
            "purpose": purpose_31,
        },
    )
    assert res_31.status_code == 422
    assert res_31.json()["message"] == "회의 목적은 30자 이하로 입력해 주세요"

    # 5. 조회 결과 검증 (5건만 저장되어 있고, 마지막 건의 목적은 30자)
    list_res = client.get("/api/reservations", params={"date": date})
    assert list_res.status_code == 200
    room_a = list_res.json()["rooms"][0]
    assert room_a["room"] == "A회의실"
    assert room_a["count"] == 5
    assert [item["purpose"] for item in room_a["reservations"]] == [
        None,
        None,
        None,
        None,
        purpose_30,
    ]
