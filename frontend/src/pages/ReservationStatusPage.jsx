import { useEffect, useState } from 'react';
import * as api from '../api.js';

const ROOM_CLASS = { A회의실: 'room-a', B회의실: 'room-b', C회의실: 'room-c' };
const LOAD_ERROR = '예약 현황을 불러오지 못했습니다. 다시 시도해 주세요';
const WRONG_PASSWORD = '비밀번호가 맞지 않습니다';
const PASSWORD_FORMAT = '취소 비밀번호는 숫자 4자리입니다';
const PICK_DATE = '날짜를 골라 주세요';

// SCR-001 예약 현황 (FEAT-001, FEAT-003)
export default function ReservationStatusPage({ date, onDateChange, onReserve }) {
  const [data, setData] = useState(null);
  const [loadError, setLoadError] = useState('');
  const [reloadKey, setReloadKey] = useState(0);
  const [passwords, setPasswords] = useState({});
  const [errors, setErrors] = useState({});
  const [busyId, setBusyId] = useState(null);

  useEffect(() => {
    if (!date) {
      // 날짜가 비면 이전 날짜의 예약·오류·비밀번호 입력을 모두 지운다.
      setData(null);
      setLoadError('');
      setPasswords({});
      setErrors({});
      return undefined;
    }
    let ignore = false;
    api
      .fetchReservations(date)
      .then((result) => {
        if (ignore) return;
        setData(result);
        setLoadError('');
      })
      .catch(() => {
        // 실패하면 기존 목록은 그대로 두고 안내만 보여 준다.
        if (!ignore) setLoadError(LOAD_ERROR);
      });
    return () => {
      ignore = true;
    };
  }, [date, reloadKey]);

  const noDate = !date;
  const rooms = data && !noDate ? data.rooms : [];
  const isEmpty = !noDate && data !== null && rooms.every((r) => r.count === 0);

  function setPassword(id, value) {
    setPasswords((prev) => ({ ...prev, [id]: value.replace(/[^0-9]/g, '') }));
  }

  function setError(id, message) {
    setErrors((prev) => ({ ...prev, [id]: message }));
  }

  async function handleCancel(id) {
    if (!date) return;
    const password = passwords[id] || '';
    if (!/^[0-9]{4}$/.test(password)) {
      setError(id, PASSWORD_FORMAT);
      return;
    }
    if (busyId !== null) return;
    setBusyId(id);
    setError(id, '');
    try {
      await api.cancelReservation(id, password);
      setPasswords((prev) => ({ ...prev, [id]: '' }));
      setReloadKey((k) => k + 1);
    } catch (err) {
      if (err && err.status === 403) {
        setError(id, WRONG_PASSWORD);
        setPasswords((prev) => ({ ...prev, [id]: '' })); // 비밀번호를 다시 입력하게 함
      } else {
        setError(id, (err && err.message) || '취소하지 못했습니다. 다시 시도해 주세요');
      }
    } finally {
      setBusyId(null);
    }
  }

  return (
    <main className="page">
      <div className="title-row">
        <h1 className="page-title">예약 현황</h1>
        <button type="button" className="primary-button" onClick={onReserve}>
          <span className="plus-icon" aria-hidden="true" />
          예약하기
        </button>
      </div>

      <label className="date-field">
        <span className="cal-icon" aria-hidden="true" />
        <input
          type="date"
          aria-label="날짜"
          value={date}
          onChange={(e) => onDateChange(e.target.value)}
        />
      </label>

      {noDate && <div className="empty-box">{PICK_DATE}</div>}

      {!noDate && loadError && (
        <p className="notice" role="alert">
          {loadError}
        </p>
      )}

      {isEmpty && <div className="empty-box">예약이 없습니다</div>}

      {!noDate && data && !isEmpty && (
        <div className="room-grid">
          {rooms.map((room) => (
            <section
              key={room.room}
              className={`room-card ${ROOM_CLASS[room.room] || ''}`}
              aria-label={room.room}
            >
              <div className="room-header">
                <span className="room-icon" aria-hidden="true">
                  <span className="room-icon-mark" />
                </span>
                <h2 className="room-name">{room.room}</h2>
                <span className="room-count">{room.count}건</span>
              </div>
              <ul className="reservation-list">
                {room.reservations.map((item) => (
                  <li key={item.id} className="reservation-item">
                    <div className="reservation-top">
                      <span className="reservation-time">
                        {item.start_time} – {item.end_time}
                      </span>
                      <div className="reserver-block">
                        <span className="reserver-name">{item.reserver_name}</span>
                        {item.purpose && (
                          <span className="reservation-purpose">{item.purpose}</span>
                        )}
                      </div>
                    </div>
                    <label className="cancel-label" htmlFor={`cancel-pw-${item.id}`}>
                      취소 비밀번호
                    </label>
                    <div className="cancel-row">
                      <input
                        id={`cancel-pw-${item.id}`}
                        type="password"
                        inputMode="numeric"
                        maxLength={4}
                        autoComplete="off"
                        placeholder="숫자 4자리"
                        aria-label={`취소 비밀번호 (숫자 4자리) ${item.reserver_name} ${item.start_time}`}
                        value={passwords[item.id] || ''}
                        onChange={(e) => setPassword(item.id, e.target.value)}
                      />
                      <button
                        type="button"
                        className="cancel-button"
                        disabled={busyId === item.id}
                        onClick={() => handleCancel(item.id)}
                      >
                        취소
                      </button>
                    </div>
                    {errors[item.id] && (
                      <p className="item-error" role="alert">
                        {errors[item.id]}
                      </p>
                    )}
                  </li>
                ))}
              </ul>
            </section>
          ))}
        </div>
      )}
    </main>
  );
}
