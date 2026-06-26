<template>
  <main class="app-container">
    <AppHeader />

    <section class="popular-page-shell">
      <div class="popular-page-head">
        <div>
          <span class="header-tag">Popular Courses</span>
          <h1>인기 코스 전체보기</h1>
          <p class="subtitle">좋아요가 많은 공개 코스 순서로 모아봤어요.</p>
        </div>
        <a class="back-home-link" href="/">홈으로</a>
      </div>

      <div class="popular-page-grid" v-if="popularCourses.length">
        <CourseCard
          v-for="c in popularCourses"
          :key="c.id"
          :course="c"
          @open="viewCourse"
          @toggle-like="toggleCourseLike"
        />
      </div>
      <div class="popular-loading" v-else-if="loading">불러오는 중…</div>
      <div class="empty-popular-strip" v-else>아직 공개된 코스가 없습니다.</div>

      <div class="popular-page-foot" v-if="popularCourses.length">
        <button
          v-if="hasNext"
          class="load-more-btn"
          @click="loadMore"
          :disabled="loading"
        >
          {{ loading ? '불러오는 중…' : '더보기' }}
        </button>
        <p class="popular-count">{{ popularCourses.length }}개 표시 · 전체 {{ total }}개</p>
      </div>
    </section>
  </main>
</template>

<script setup>
import { ref, onMounted } from 'vue';
import AppHeader from '@/components/layout/AppHeader.vue';
import CourseCard from '@/components/course/CourseCard.vue';
import { coursesApi } from '@/api/courses';
import { useAuthStore } from '@/stores/auth';
import { useUiStore } from '@/stores/ui';

const auth = useAuthStore();
const ui = useUiStore();
const popularCourses = ref([]);
const page = ref(0);
const hasNext = ref(false);
const loading = ref(false);
const total = ref(0);
const PAGE_SIZE = 12;

onMounted(loadMore);

async function loadMore() {
  // 이미 로딩 중이거나 다음 페이지가 없으면(첫 로드는 page 0이라 예외) 중단
  if (loading.value || (page.value > 0 && !hasNext.value)) return;
  loading.value = true;
  try {
    const data = await coursesApi.popularPaged(page.value + 1, PAGE_SIZE);
    popularCourses.value.push(...(data.results || []));
    page.value = data.page;
    hasNext.value = data.has_next;
    total.value = data.count;
  } catch (e) {
    console.error('인기 코스 로드 실패:', e);
    ui.showToast('인기 코스를 불러오지 못했습니다.');
  } finally {
    loading.value = false;
  }
}

function viewCourse(course) {
  window.location.href = `/courses/${course.id}/?view=1`;
}

async function toggleCourseLike(course) {
  if (!auth.authenticated) {
    ui.openModal('login');
    return;
  }
  try {
    const data = await coursesApi.toggleLike(course.id);
    course.is_liked = data.is_liked;
    course.like_count = data.like_count;
    popularCourses.value.sort(
      (a, b) => (b.like_count || 0) - (a.like_count || 0) || b.id - a.id,
    );
  } catch (e) {
    ui.showToast(e.message || '좋아요 처리에 실패했습니다.');
  }
}
</script>

<style scoped>
.popular-page-shell {
  width: min(1100px, 100%);
  margin: 0 auto;
}
.popular-page-head {
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
  gap: 1rem;
  margin-bottom: 1.5rem;
}
.popular-page-head h1 {
  margin: 0.5rem 0 0.35rem;
}
.popular-page-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 1rem;
}
.back-home-link {
  color: var(--accent-color);
  text-decoration: none;
  font-weight: 800;
}
.empty-popular-strip {
  padding: 1.5rem;
  border-radius: var(--border-radius-md);
  background: rgba(255, 255, 255, 0.62);
  color: var(--text-secondary);
  text-align: center;
}
.popular-loading {
  padding: 2.5rem 1.5rem;
  text-align: center;
  color: var(--text-secondary);
  font-weight: 700;
}
.popular-page-foot {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.75rem;
  margin-top: 1.75rem;
}
.load-more-btn {
  padding: 0.75rem 2.25rem;
  border-radius: 999px;
  border: 1px solid rgba(232, 111, 134, 0.28);
  background: rgba(255, 255, 255, 0.82);
  color: var(--accent-color);
  font-weight: 800;
  font-size: 0.95rem;
  cursor: pointer;
  box-shadow: 0 6px 16px rgba(230, 126, 148, 0.08);
  transition: transform 0.16s ease, background 0.16s ease, box-shadow 0.16s ease;
}
.load-more-btn:hover:not(:disabled) {
  transform: translateY(-1px);
  background: #fff;
  box-shadow: 0 8px 20px rgba(230, 126, 148, 0.14);
}
.load-more-btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}
.popular-count {
  margin: 0;
  font-size: 0.82rem;
  color: var(--text-secondary);
  font-weight: 700;
}
</style>
