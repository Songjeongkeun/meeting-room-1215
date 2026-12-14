import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { vi, describe, it, expect, beforeEach } from 'vitest';
import * as api from './api.js';
import ReservationFormPage from './ReservationFormPage.jsx';

vi.mock('./api.js');

function fill({ start = '10:00', end = '11:00' } = {}) {
  fireEvent.change(screen.getByLabelText('시작 시간'), { target: { value: start } });
  fireEvent.change(screen.getByLabelText('끝 시간'), { target: { value: end } });
  fireEvent.change(screen.getByLabelText('예약자 이름'), { target: { value: '홍길동' } });
  fireEvent.change(screen.getByLabelText('취소 비밀번호'), { target: { value: '1234' } });
}

function submit() {
  fireEvent.click(screen.getByRole('button', { name: '예약' }));
}

beforeEach(() => {
  vi.resetAllMocks();
});

describe('ReservationFormPage', () => {
  it('AC-002-01: 빈 시간에 예약하면 저장하고 예약 현황으로 돌아간다', async () => {
    api.createReservation.mockResolvedValue({ id: 1, status: '예약됨' });
    const onDone = vi.fn();
    render(<ReservationFormPage initialDate="2026-12-14" onDone={onDone} />);
    fill();
    submit();
    await waitFor(() => expect(onDone).toHaveBeenCalledWith('2026-12-14'));
    expect(api.createReservation).toHaveBeenCalledWith({
      room: 'A회의실',
      date: '2026-12-14',
      start_time: '10:00',
      end_time: '11:00',
      reserver_name: '홍길동',
      cancel_password: '1234',
    });
  });

  it('AC-002-02: 겹치는 예약이면 안내를 보여 주고 입력값을 유지한다', async () => {
    api.createReservation.mockRejectedValue(
      Object.assign(new Error('이미 예약된 시간입니다'), { status: 409 }),
    );
    const onDone = vi.fn();
    render(<ReservationFormPage initialDate="2026-12-14" onDone={onDone} />);
    fill();
    submit();
    expect(await screen.findByText('이미 예약된 시간입니다')).toBeTruthy();
    expect(onDone).not.toHaveBeenCalled();
    expect(screen.getByLabelText('예약자 이름').value).toBe('홍길동');
    expect(screen.getByLabelText('취소 비밀번호').value).toBe('1234');
    expect(screen.getByLabelText('시작 시간').value).toBe('10:00');
    expect(screen.getByLabelText('끝 시간').value).toBe('11:00');
  });

  it('AC-002-03: 앞 예약이 끝나는 시간에 시작하는 예약도 저장 요청되어 이동한다', async () => {
    api.createReservation.mockResolvedValue({ id: 2, status: '예약됨' });
    const onDone = vi.fn();
    render(<ReservationFormPage initialDate="2026-12-14" onDone={onDone} />);
    fill({ start: '11:00', end: '12:00' });
    submit();
    await waitFor(() => expect(onDone).toHaveBeenCalled());
    expect(api.createReservation.mock.calls[0][0]).toMatchObject({
      start_time: '11:00',
      end_time: '12:00',
    });
  });

  it('끝 시간이 시작 시간보다 늦지 않으면 안내하고 저장하지 않는다', () => {
    render(<ReservationFormPage initialDate="2026-12-14" onDone={() => {}} />);
    fill({ start: '11:00', end: '10:00' });
    submit();
    expect(screen.getByText('끝 시간은 시작 시간보다 늦어야 합니다')).toBeTruthy();
    expect(api.createReservation).not.toHaveBeenCalled();
  });

  it('저장에 실패하면 안내를 보여 주고 입력값을 유지한다', async () => {
    api.createReservation.mockRejectedValue(
      Object.assign(new Error('저장하지 못했습니다. 다시 시도해 주세요'), { status: 500 }),
    );
    render(<ReservationFormPage initialDate="2026-12-14" onDone={() => {}} />);
    fill();
    submit();
    expect(await screen.findByText('저장하지 못했습니다. 다시 시도해 주세요')).toBeTruthy();
    expect(screen.getByLabelText('예약자 이름').value).toBe('홍길동');
  });
});
