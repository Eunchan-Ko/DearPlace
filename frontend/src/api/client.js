/*
 * 단일 HTTP 클라이언트.
 * 기존 5개 파일에 흩어져 있던 getCsrfToken() + fetch('/api/...') 보일러플레이트를 여기로 통합.
 * - csrftoken 쿠키를 읽어 안전하지 않은 메서드에 X-CSRFToken 헤더를 자동 첨부
 * - JSON 파싱 + 실패 시 백엔드의 { error } 메시지를 담은 Error throw
 */

const BASE = '/api';
const SAFE_METHODS = /^(GET|HEAD|OPTIONS)$/i;

export function getCookie(name) {
  const match = document.cookie.match(new RegExp('(?:^|; )' + name + '=([^;]+)'));
  return match ? decodeURIComponent(match[1]) : '';
}

async function request(method, path, body, options = {}) {
  const headers = { ...(options.headers || {}) };
  const isForm = body instanceof FormData;

  if (body !== undefined && body !== null && !isForm) {
    headers['Content-Type'] = 'application/json';
  }
  if (!SAFE_METHODS.test(method)) {
    headers['X-CSRFToken'] = getCookie('csrftoken');
  }

  const res = await fetch(BASE + path, {
    method,
    headers,
    credentials: 'same-origin',
    body: body === undefined || body === null
      ? undefined
      : (isForm ? body : JSON.stringify(body)),
  });

  const text = await res.text();
  let data = null;
  if (text) {
    try { data = JSON.parse(text); } catch { data = text; }
  }

  if (!res.ok) {
    const message =
      (data && data.error) ||
      (data && data.detail) ||
      `요청에 실패했습니다. (${res.status})`;
    const err = new Error(message);
    err.status = res.status;
    err.data = data;
    throw err;
  }
  return data;
}

export const api = {
  get: (path, options) => request('GET', path, undefined, options),
  post: (path, body, options) => request('POST', path, body ?? {}, options),
  put: (path, body, options) => request('PUT', path, body ?? {}, options),
  patch: (path, body, options) => request('PATCH', path, body ?? {}, options),
  delete: (path, body, options) => request('DELETE', path, body, options),
};
