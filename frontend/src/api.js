export const NETWORK_ERROR_MESSAGE = '서버에 연결하지 못했습니다. 다시 시도해 주세요';

export class ApiError extends Error {
  constructor(status, message) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
  }
}

async function request(path, options) {
  let res;
  try {
    res = await fetch(path, options);
  } catch {
    throw new ApiError(0, NETWORK_ERROR_MESSAGE);
  }
  let body = null;
  try {
    body = await res.json();
  } catch {
    body = null;
  }
  if (!res.ok) {
    throw new ApiError(res.status, (body && body.message) || '요청을 처리하지 못했습니다');
  }
  return body;
}

function jsonPost(path, payload) {
  return request(path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
}

export function fetchReservations(date) {
  return request(`/api/reservations?date=${encodeURIComponent(date)}`);
}

export function createReservation(payload) {
  return jsonPost('/api/reservations', payload);
}

export function cancelReservation(id, cancelPassword) {
  return jsonPost(`/api/reservations/${id}/cancel`, { cancel_password: cancelPassword });
}
