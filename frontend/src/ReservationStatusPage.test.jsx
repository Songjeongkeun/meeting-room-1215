import { useState } from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { vi, describe, it, expect, beforeEach } from 'vitest';
import * as api from './api.js';
import ReservationStatusPage from './ReservationStatusPage.jsx';

vi.mock('./api.js');

function daily(date, items = {}) {
  return {
    date,
    rooms: ['A회의실', 'B회의실', 'C회의실'].map((room) => ({
      room,
      count: (items[room] || []).length,
      reservations: items[room] || [],
    })),
  };
}

const DEC14 = daily('2026-12-14', {
  A회의실: [{ id: 1, start_time: '09:00', end_time: '10:00', reserver_name: '김민지' }],
});
const DEC15 = daily('2026-12-15', {
  B회의실: [{ id: 2, start_time: '14:00', end_time: '15:00', reserver_name: '정현우' }],
});

function Wrapper({ initial = '2026-12-14', onReserve = () => {} }) {
  const [date, setDate] = useState(initial);
  return <ReservationStatusPage date={date} onDateChange={setDate} onReserve={onReserve} />;
}

beforeEach(() => {
  vi.resetAllMocks();
});

describe('ReservationStatusPage', () => {
  it('AC-001-01: 날짜를 고르면 그 날짜의 예약만 나타난다', async () => {
    api.fetchReservations.mockImplementation(async (d) => (d === '2026-12-14' ? DEC14 : DEC15));
    render(<Wrapper />);
    expect(await screen.findByText('김민지')).toBeTruthy();
    expect(screen.getByText('09:00 – 10:00')).toBeTruthy();
    expect(screen.getByText('1건')).toBeTruthy();

    fireEvent.change(screen.getByLabelText('날짜'), { target: { value: '2026-12-15' } });
    expect(await screen.findByText('정현우')).toBeTruthy();
    await waitFor(() => expect(screen.queryByText('김민지')).toBeNull());
    expect(api.fetchReservations).toHaveBeenLastCalledWith('2026-12-15');
  });

  it('AC-001-02: 예약이 없는 날짜를 고르면 "예약이 없습니다"가 나타난다', async () => {
    api.fetchReservations.mockImplementation(async (d) =>
      d === '2026-12-14' ? DEC14 : daily(d),
    );
    render(<Wrapper />);
    await screen.findByText('김민지');
    expect(screen.queryByText('예약이 없습니다')).toBeNull();

    fireEvent.change(screen.getByLabelText('날짜'), { target: { value: '2030-01-01' } });
    expect(await screen.findByText('예약이 없습니다')).toBeTruthy();
    expect(screen.queryByText('김민지')).toBeNull();
  });

  it('날짜를 지우면 이전 예약과 취소 버튼을 없애고 "날짜를 골라 주세요"를 보여 준다', async () => {
    api.fetchReservations.mockResolvedValue(DEC14);
    render(<Wrapper />);
    await screen.findByText('김민지');

    fireEvent.change(screen.getByLabelText('날짜'), { target: { value: '' } });
    expect(await screen.findByText('날짜를 골라 주세요')).toBeTruthy();
    expect(screen.queryByText('김민지')).toBeNull();
    expect(screen.queryByRole('button', { name: '취소' })).toBeNull();
    expect(screen.queryByText('예약이 없습니다')).toBeNull();
  });

  it('빈 날짜 상태로 화면에 다시 들어와도 "날짜를 골라 주세요"를 보여 준다', () => {
    render(<Wrapper initial="" />);
    expect(screen.getByText('날짜를 골라 주세요')).toBeTruthy();
    expect(api.fetchReservations).not.toHaveBeenCalled();
  });

  it('날짜를 지웠다가 다시 고르면 그 날짜의 예약이 나타난다', async () => {
    api.fetchReservations.mockImplementation(async (d) => (d === '2026-12-14' ? DEC14 : DEC15));
    render(<Wrapper />);
    await screen.findByText('김민지');
    fireEvent.change(screen.getByLabelText('날짜'), { target: { value: '' } });
    await screen.findByText('날짜를 골라 주세요');
    fireEvent.change(screen.getByLabelText('날짜'), { target: { value: '2026-12-15' } });
    expect(await screen.findByText('정현우')).toBeTruthy();
    expect(screen.queryByText('날짜를 골라 주세요')).toBeNull();
    expect(screen.queryByText('김민지')).toBeNull();
  });

  it('AC-003-01: 비밀번호가 맞으면 예약이 예약 현황에서 사라진다', async () => {
    api.fetchReservations.mockResolvedValueOnce(DEC14).mockResolvedValue(daily('2026-12-14'));
    api.cancelReservation.mockResolvedValue({ id: 1, status: '취소됨' });
    render(<Wrapper />);
    await screen.findByText('김민지');

    fireEvent.change(screen.getByLabelText(/취소 비밀번호 \(숫자 4자리\)/), {
      target: { value: '1234' },
    });
    fireEvent.click(screen.getByRole('button', { name: '취소' }));

    expect(await screen.findByText('예약이 없습니다')).toBeTruthy();
    expect(api.cancelReservation).toHaveBeenCalledWith(1, '1234');
    expect(screen.queryByText('김민지')).toBeNull();
  });

  it('AC-003-02: 비밀번호가 틀리면 안내가 나오고 예약이 그대로 남는다', async () => {
    api.fetchReservations.mockResolvedValue(DEC14);
    api.cancelReservation.mockRejectedValue(
      Object.assign(new Error('비밀번호가 맞지 않습니다'), { status: 403 }),
    );
    render(<Wrapper />);
    await screen.findByText('김민지');

    const input = screen.getByLabelText(/취소 비밀번호 \(숫자 4자리\)/);
    fireEvent.change(input, { target: { value: '0000' } });
    fireEvent.click(screen.getByRole('button', { name: '취소' }));

    expect(await screen.findByText('비밀번호가 맞지 않습니다')).toBeTruthy();
    expect(screen.getByText('김민지')).toBeTruthy();
    expect(input.value).toBe(''); // 다시 입력하게 비운다
  });

  it('예약하기 버튼을 누르면 예약 입력 화면으로 이동하는 콜백을 부른다', async () => {
    api.fetchReservations.mockResolvedValue(DEC14);
    const onReserve = vi.fn();
    render(<Wrapper onReserve={onReserve} />);
    await screen.findByText('김민지');
    fireEvent.click(screen.getByRole('button', { name: '예약하기' }));
    expect(onReserve).toHaveBeenCalled();
  });

  it('조회에 실패하면 기존 목록을 유지하고 오류 안내를 보여 준다', async () => {
    api.fetchReservations.mockResolvedValueOnce(DEC14).mockRejectedValue(new Error('x'));
    render(<Wrapper />);
    await screen.findByText('김민지');
    fireEvent.change(screen.getByLabelText('날짜'), { target: { value: '2026-12-16' } });
    expect(await screen.findByText(/불러오지 못했습니다/)).toBeTruthy();
    expect(screen.getByText('김민지')).toBeTruthy();
  });
});
