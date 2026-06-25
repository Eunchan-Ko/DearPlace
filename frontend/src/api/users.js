import { api } from './client';

export const usersApi = {
  current: () => api.get('/users/current/'),
  login: (username, password) => api.post('/users/login/', { username, password }),
  logout: () => api.post('/users/logout/'),
  signup: (payload) => api.post('/users/signup/', payload),
  checkUsername: (username) =>
    api.get('/users/check-username/?username=' + encodeURIComponent(username)),
  checkNickname: (nickname) =>
    api.get('/users/check-nickname/?nickname=' + encodeURIComponent(nickname)),
  setNickname: (nickname) => api.post('/users/nickname/', { nickname }),
  setStatus: (status) => api.post('/users/status/', { status }),
  setProfileImage: (formData) => api.post('/users/profile-image/', formData),
  search: (query) => api.get('/users/search/?q=' + encodeURIComponent(query)),
  profile: (username) => api.get(`/users/${encodeURIComponent(username)}/profile/`),
  likedPlaces: (username) => api.get(`/users/${encodeURIComponent(username)}/hearts/`),
};

export const friendsApi = {
  list: () => api.get('/friends/'),
  // 백엔드는 nickname 으로 친구를 식별한다 (username 아님)
  add: (nickname) => api.post('/friends/add/', { nickname }),
  remove: (nickname) => api.post('/friends/remove/', { nickname }),
};

// 소셜 로그인은 리다이렉트 기반(백엔드 처리). 현재 경로로 되돌아오도록 next 전달.
export function socialLoginUrl(provider, next) {
  const target = next || (window.location.pathname + window.location.search);
  return `/api/users/social-login/${provider}/?next=${encodeURIComponent(target)}`;
}
