import { useState } from 'react';
import * as api from '../api.js';

const ROOMS = ['A회의실', 'B회의실', 'C회의실'];
const SAVE_ERROR = '저장에 실패했습니다. 다시 시도해 주세요';
const END_ERROR = '끝 시간은 시작 시간보다 늦어야 합니다';
const INVALID_INPUT = '입력 내용을 확인해 주세요';
const PURPOSE_MAX_LENGTH = 30;
const PASSWORD_PATTERN = /^[0-9]{4}$/;

// 09:00부터 18:00까지 30분 단위
export const TIMES = [];
for (let minutes = 9 * 60; minutes <= 18 * 60; minutes += 30) {
  const hh = String(Math.floor(minutes / 60)).padStart(2, '0');
  const mm = String(minutes % 60).padStart(2, '0');
  TIMES.push(`${hh}:${mm}`);
}

// SCR-002 예약 입력 (FEAT-002)
export default function ReservationFormPage({ initialDate, onDone }) {
  const [room, setRoom] = useState(ROOMS[0]);
  const [date, setDate] = useState(initialDate || '');
  const [startTime, setStartTime] = useState('10:00');
  const [endTime, setEndTime] = useState('11:00');
  const [name, setName] = useState('');
  const [password, setPassword] = useState('');
  const [purpose, setPurpose] = useState('');
  const [message, setMessage] = useState('');
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    if (submitting) return;
    if (endTime <= startTime) {
      setMessage(END_ERROR);
      return;
    }
    // 회의 목적은 선택 입력이므로 필수 검사에 넣지 않는다.
    const hasName = name.trim().length > 0;
    const passwordValid = PASSWORD_PATTERN.test(password);
    if (!date || !hasName || !passwordValid) {
      setMessage(INVALID_INPUT);
      return;
    }
    setSubmitting(true);
    setMessage('');
    try {
      await api.createReservation({
        room,
        date,
        start_time: startTime,
        end_time: endTime,
        reserver_name: name.trim(),
        cancel_password: password,
        purpose: purpose.trim() ? purpose.trim() : null, // 선택 입력
      });
      onDone(date);
    } catch (err) {
      // 겹침(409)·검증(422)·저장 실패(500)여도 입력값은 그대로 둔다.
      setMessage(err && err.status && err.message ? err.message : SAVE_ERROR);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <main className="page form-page">
      <h1 className="page-title">예약 입력</h1>
      <form className="form-card" onSubmit={handleSubmit} noValidate>
        <div className="form-field">
          <label htmlFor="room">회의실</label>
          <select id="room" value={room} onChange={(e) => setRoom(e.target.value)}>
            {ROOMS.map((r) => (
              <option key={r} value={r}>
                {r}
              </option>
            ))}
          </select>
        </div>

        <div className="form-field">
          <label htmlFor="date">날짜</label>
          <input id="date" type="date" value={date} onChange={(e) => setDate(e.target.value)} />
        </div>

        <div className="form-row">
          <div className="form-field">
            <label htmlFor="start-time">시작 시간</label>
            <select
              id="start-time"
              value={startTime}
              onChange={(e) => setStartTime(e.target.value)}
            >
              {TIMES.map((t) => (
                <option key={t} value={t}>
                  {t}
                </option>
              ))}
            </select>
          </div>
          <div className="form-field">
            <label htmlFor="end-time">끝 시간</label>
            <select id="end-time" value={endTime} onChange={(e) => setEndTime(e.target.value)}>
              {TIMES.map((t) => (
                <option key={t} value={t}>
                  {t}
                </option>
              ))}
            </select>
          </div>
        </div>
        <p className="time-hint">09:00부터 18:00까지 30분 단위로 선택할 수 있습니다.</p>

        <div className="form-row">
          <div className="form-field">
            <label htmlFor="reserver-name">예약자 이름</label>
            <input
              id="reserver-name"
              type="text"
              maxLength={20}
              placeholder="이름 입력 (20자 이하)"
              value={name}
              onChange={(e) => setName(e.target.value)}
            />
          </div>
          <div className="form-field">
            <label htmlFor="cancel-password">취소 비밀번호</label>
            <input
              id="cancel-password"
              type="password"
              inputMode="numeric"
              maxLength={4}
              autoComplete="off"
              placeholder="숫자 4자리"
              value={password}
              onChange={(e) => setPassword(e.target.value.replace(/[^0-9]/g, ''))}
            />
          </div>
        </div>

        <div className="form-field">
          <label htmlFor="purpose">회의 목적 (선택)</label>
          <input
            id="purpose"
            type="text"
            maxLength={PURPOSE_MAX_LENGTH}
            placeholder="회의 목적 입력 (30자 이하)"
            value={purpose}
            onChange={(e) => setPurpose(e.target.value)}
          />
        </div>

        {message && (
          <p className="form-message" role="alert">
            {message}
          </p>
        )}

        <button type="submit" className="submit-button" disabled={submitting}>
          예약
        </button>
      </form>
    </main>
  );
}
