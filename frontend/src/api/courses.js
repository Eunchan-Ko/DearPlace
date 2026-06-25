import { api } from './client';

export const coursesApi = {
  popular: (limit) =>
    api.get('/courses/popular/' + (limit != null ? `?limit=${limit}` : '')),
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
