import { createRouter, createWebHistory } from 'vue-router';

// 페이지 단위로 점진 이식한다. 아직 이식하지 않은 경로는 Django 템플릿이 담당하므로
// 라우터에는 이식 완료된 뷰만 등록한다.
const routes = [
  {
    path: '/',
    name: 'home',
    component: () => import('@/views/HomeView.vue'),
  },
  {
    path: '/search/',
    name: 'search',
    component: () => import('@/views/SearchView.vue'),
  },
  {
    path: '/courses/:courseId/',
    name: 'course-detail',
    component: () => import('@/views/CourseDetailView.vue'),
  },
  {
    path: '/popular-courses/',
    name: 'popular-courses',
    component: () => import('@/views/PopularCoursesView.vue'),
  },
  {
    path: '/signup/',
    name: 'signup',
    component: () => import('@/views/SignupView.vue'),
  },
  {
    // 마이페이지 — Django의 /<username>/ 캐치올에 대응. 정적 라우트보다 뒤, not-found보다 앞.
    path: '/:username',
    name: 'mypage',
    component: () => import('@/views/MyPageView.vue'),
  },
  {
    // 아직 SPA로 이식되지 않은 경로는 Django가 템플릿으로 처리한다.
    // dev: Vite(:5173)가 모든 경로에 index.html을 주므로 Django(:8000)로 명시적으로 넘긴다.
    // prod: 동일 출처이므로 같은 경로로 두면 Django가 템플릿(or spa_view)을 렌더한다.
    path: '/:pathMatch(.*)*',
    name: 'not-found',
    beforeEnter: () => {
      // :5173(Vite 단독)에서 미이식 경로면 Django(:8000)로. 그 외(:8000 django-vite, 운영)는 동일 출처 새로고침.
      const origin = window.location.port === '5173' ? 'http://localhost:8000' : '';
      window.location.href = origin + window.location.pathname + window.location.search;
      return false;
    },
    component: { render: () => null },
  },
];

const router = createRouter({
  history: createWebHistory('/'),
  routes,
  scrollBehavior() {
    return { top: 0 };
  },
});

export default router;
