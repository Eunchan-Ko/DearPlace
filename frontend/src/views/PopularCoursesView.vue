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
      <div class="empty-popular-strip" v-else>아직 공개된 코스가 없습니다.</div>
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

onMounted(fetchPopularCourses);

async function fetchPopularCourses() {
  try {
    popularCourses.value = await coursesApi.popular(0);
  } catch (e) {
    console.error('인기 코스 로드 실패:', e);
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
</style>
