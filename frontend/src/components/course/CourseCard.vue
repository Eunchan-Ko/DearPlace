<template>
  <article class="popular-course-card" :class="{ wide }" @click="$emit('open', course)">
    <div class="mini-map-preview">
      <span class="mini-map-region">{{ region }}</span>
      <svg class="mini-map-route" viewBox="0 0 100 100" preserveAspectRatio="none">
        <polyline :points="polyline" />
      </svg>
      <span
        class="mini-map-dot"
        v-for="(point, idx) in points"
        :key="idx"
        :style="{ left: point.x + '%', top: point.y + '%' }"
      >{{ idx + 1 }}</span>
    </div>
    <div class="popular-title">{{ course.llm_title }}</div>
    <p class="popular-desc">{{ course.llm_description }}</p>
    <div class="popular-meta">
      <span>{{ course.details ? course.details.length : 0 }}곳</span>
      <span>{{ course.creator_display_name || course.creator_username || 'DearPlace' }}</span>
      <button
        type="button"
        class="popular-like-btn"
        :class="{ active: course.is_liked }"
        @click.stop="$emit('toggle-like', course)"
      >
        <span class="like-thumb" aria-hidden="true">
          <svg viewBox="0 0 24 24">
            <path class="thumb-fill" d="M9 20.5h8.05c1.15 0 2.14-.8 2.38-1.92l1.1-5.15A2.05 2.05 0 0 0 18.52 11H15.2l.46-2.7c.2-1.2-.2-2.42-1.08-3.26L13.8 4.3a.9.9 0 0 0-1.45.28L9.6 11H8.4v8.6c.2.58.22.9.6.9Z"/>
            <path d="M8.4 20.5h8.65c1.15 0 2.14-.8 2.38-1.92l1.1-5.15A2.05 2.05 0 0 0 18.52 11H15.2l.46-2.7c.2-1.2-.2-2.42-1.08-3.26L13.8 4.3a.9.9 0 0 0-1.45.28L9.6 11H8.4"/>
            <path d="M3.5 10.6h4.9v9.9H3.5z"/>
          </svg>
        </span>
        <strong>{{ course.like_count || 0 }}</strong>
      </button>
    </div>
  </article>
</template>

<script setup>
import { computed } from 'vue';
import { getCourseRegion, getMiniMapPoints, getMiniMapPolyline } from '@/utils/courseMap';

const props = defineProps({
  course: { type: Object, required: true },
  wide: { type: Boolean, default: true },
});
defineEmits(['open', 'toggle-like']);

const region = computed(() => getCourseRegion(props.course));
const points = computed(() => getMiniMapPoints(props.course));
const polyline = computed(() => getMiniMapPolyline(props.course));
</script>

<style scoped>
.popular-course-card {
  background: white;
  border: 1px solid rgba(0, 0, 0, 0.03);
  border-radius: var(--border-radius-md);
  padding: 1.25rem;
  cursor: pointer;
  transition: all 0.25s ease;
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
  box-shadow: 0 4px 15px rgba(0, 0, 0, 0.01);
}
.popular-course-card:hover {
  transform: translateY(-2px);
  border-color: rgba(255, 230, 234, 0.36);
  box-shadow: 0 6px 20px rgba(230, 126, 148, 0.11);
}

.mini-map-preview {
  position: relative;
  height: 112px;
  border-radius: 14px;
  overflow: hidden;
  background:
    radial-gradient(circle at 28% 34%, rgba(255, 255, 255, 0.72) 0 2px, transparent 3px),
    radial-gradient(circle at 68% 64%, rgba(255, 255, 255, 0.58) 0 2px, transparent 3px),
    linear-gradient(90deg, rgba(255, 255, 255, 0.32) 1px, transparent 1px),
    linear-gradient(rgba(255, 255, 255, 0.32) 1px, transparent 1px),
    linear-gradient(135deg, #fff8fa 0%, #ffe6ea 48%, #e7f8ee 100%);
  background-size: auto, auto, 24px 24px, 24px 24px, auto;
  border: 1px solid rgba(232, 111, 134, 0.12);
  margin-bottom: 0.85rem;
}
.mini-map-preview::before {
  content: '';
  position: absolute;
  inset: 0;
  background:
    linear-gradient(138deg, transparent 18%, rgba(255, 255, 255, 0.42) 18% 20%, transparent 20% 56%, rgba(255, 255, 255, 0.34) 56% 58%, transparent 58%),
    linear-gradient(34deg, transparent 12%, rgba(255, 255, 255, 0.36) 12% 14%, transparent 14% 72%, rgba(255, 255, 255, 0.28) 72% 74%, transparent 74%);
  pointer-events: none;
}
.mini-map-region {
  position: absolute;
  left: 0.65rem;
  top: 0.55rem;
  z-index: 3;
  max-width: calc(100% - 1.3rem);
  padding: 0.25rem 0.55rem;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.82);
  color: var(--text-primary);
  font-size: 0.72rem;
  font-weight: 800;
  box-shadow: 0 3px 10px rgba(230, 126, 148, 0.08);
}
.mini-map-route {
  position: absolute;
  inset: 0;
  z-index: 1;
  width: 100%;
  height: 100%;
  overflow: visible;
}
.mini-map-route polyline {
  fill: none;
  stroke: #e86f86;
  stroke-width: 3.4;
  stroke-linecap: round;
  stroke-linejoin: round;
  stroke-dasharray: 2 2;
  opacity: 0.75;
  filter: drop-shadow(0 2px 3px rgba(232, 111, 134, 0.18));
}
.mini-map-dot {
  position: absolute;
  z-index: 2;
  width: 20px;
  height: 20px;
  border-radius: 50%;
  background: var(--accent-color);
  border: 3px solid #fff;
  box-shadow: 0 4px 12px rgba(230, 126, 148, 0.22);
  transform: translate(-50%, -50%);
  color: #fff;
  font-size: 0.62rem;
  font-weight: 900;
  display: flex;
  align-items: center;
  justify-content: center;
}
.mini-map-dot:nth-of-type(3n) {
  background: #f3ad79;
}
.mini-map-dot:nth-of-type(3n + 1) {
  background: #8ccfa5;
}

.popular-title {
  font-size: 1.05rem;
  font-weight: 800;
  color: var(--text-primary);
}
.popular-desc {
  font-size: 0.85rem;
  color: var(--text-secondary);
  line-height: 1.45;
}
.popular-meta {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 1rem;
  font-size: 0.75rem;
  font-weight: 700;
  color: var(--accent-color);
}
.popular-meta span,
.popular-like-btn {
  background: rgba(255, 230, 234, 0.32);
  padding: 0.25rem 0.6rem;
  border-radius: 12px;
}
.popular-like-btn {
  display: inline-flex;
  align-items: center;
  gap: 0.3rem;
  border: 1px solid rgba(232, 111, 134, 0.14);
  color: var(--accent-color);
  font: inherit;
  cursor: pointer;
  transition: transform 0.16s ease, background 0.16s ease, box-shadow 0.16s ease;
}
.popular-like-btn:hover {
  transform: translateY(-1px);
  background: #fff;
  box-shadow: 0 6px 16px rgba(230, 126, 148, 0.12);
}
.popular-like-btn.active {
  background: var(--accent-color);
  color: #fff;
  border-color: var(--accent-color);
}
.popular-like-btn .like-thumb {
  background: transparent;
  padding: 0;
  border-radius: 0;
}
</style>
