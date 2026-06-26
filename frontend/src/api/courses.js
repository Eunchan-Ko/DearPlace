import { api } from './client';

export const coursesApi = {
  popular: (limit) =>
    api.get('/courses/popular/' + (limit != null ? `?limit=${limit}` : '')),
  // 페이지네이션 응답: { results, count, page, num_pages, has_next, ... }
  popularPaged: (page = 1, pageSize = 12) =>
    api.get(`/courses/popular/?page=${page}&page_size=${pageSize}`),
  recommended: () => api.get('/courses/recommended/'),
  saved: () => api.get('/courses/saved/'),
  created: () => api.get('/courses/created/'),
  detail: (id) => api.get(`/courses/${id}/`),
  toggleLike: (id) => api.post(`/courses/${id}/like/`),
  trackView: (id) => api.post(`/courses/${id}/track-view/`),
  update: (id, payload) => api.post(`/courses/${id}/update/`, payload),
  hide: (id) => api.post(`/courses/${id}/hide/`),
  clone: (id) => api.post(`/courses/${id}/clone/`),
  review: (payload) => api.post('/courses/review/', payload),
  draft: (payload) => api.post('/courses/draft/', payload),
  recommendNext: (payload) => api.post('/courses/recommend-next/', payload),
  generatePersonalized: (payload) => api.post('/generate-course-personalized/', payload),
};
