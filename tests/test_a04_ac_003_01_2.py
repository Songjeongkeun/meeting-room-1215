from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATUS_PAGE = ROOT / "frontend" / "src" / "pages" / "ReservationStatusPage.jsx"
API_JS = ROOT / "frontend" / "src" / "api.js"


def test_AC_003_01_status_page_cancels_and_refreshes_list():
    status_src = STATUS_PAGE.read_text(encoding="utf-8")
    api_src = API_JS.read_text(encoding="utf-8")

    # 예약 항목마다 취소 비밀번호 입력과 취소 버튼이 있다.
    assert "id={`cancel-pw-${item.id}`}" in status_src
    assert "onChange={(e) => setPassword(item.id, e.target.value)}" in status_src
    assert "onClick={() => handleCancel(item.id)}" in status_src
    assert "취소" in status_src

    # 취소 성공 시 API 호출 후 reloadKey를 증가시켜 목록을 다시 불러온다.
    try_start = status_src.index("await api.cancelReservation(id, password);")
    catch_start = status_src.index("} catch (err) {", try_start)
    success_block = status_src[try_start:catch_start]
    assert "setPasswords((prev) => ({ ...prev, [id]: '' }));" in success_block
    assert "setReloadKey((k) => k + 1);" in success_block

    # reloadKey가 바뀌면 fetchReservations(date)로 목록을 갱신하고 setData로 반영한다.
    assert "const [reloadKey, setReloadKey] = useState(0);" in status_src
    assert ".fetchReservations(date)" in status_src
    assert "setData(result);" in status_src
    assert "}, [date, reloadKey]);" in status_src

    # 마지막 예약까지 취소되어 건수가 0이 되면 빈 상태 문구를 표시한다.
    assert "rooms.every((r) => r.count === 0)" in status_src
    assert "예약이 없습니다" in status_src

    # API 클라이언트가 취소 요청과 목록 재조회 엔드포인트를 올바르게 호출한다.
    assert "export function cancelReservation(id, cancelPassword)" in api_src
    assert "`/api/reservations/${id}/cancel`" in api_src
    assert "{ cancel_password: cancelPassword }" in api_src
    assert "export function fetchReservations(date)" in api_src
    assert "`/api/reservations?date=${encodeURIComponent(date)}`" in api_src
