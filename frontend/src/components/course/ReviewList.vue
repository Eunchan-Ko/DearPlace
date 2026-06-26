<template>
  <section class="review-section-card">
    <div class="review-community-header">
      <h3 class="review-section-title">💬 코스 커뮤니티</h3>
      <span class="review-count-badge">후기 {{ reviews.length }}개</span>
    </div>

    <!-- Write a review -->
    <div class="review-write-box">
      <!-- Rating selection -->
      <div class="stars-selection-row">
        <button
          class="star-input-btn"
          v-for="star in 5"
          :key="star"
          :class="{ active: star <= rating }"
          @click="$emit('update:rating', star)"
        >★</button>
        <span style="font-size: 0.85rem; font-weight: 700; color: var(--text-secondary); margin-left: 0.5rem;">{{ rating }}점</span>
      </div>

      <!-- Input comments -->
      <textarea
        class="review-textarea"
        :value="content"
        @input="$emit('update:content', $event.target.value)"
        placeholder="이 코스의 분위기나 동선에 대한 피드백을 자유롭게 남겨주세요. 후기 작성 시 +1p 적립!"
      ></textarea>

      <div class="review-write-actions">
        <label class="anonymous-checkbox-row">
          <input
            type="checkbox"
            :checked="anonymous"
            @change="$emit('update:anonymous', $event.target.checked)"
          >
          <span>익명으로 후기 등록</span>
        </label>

        <button
          class="btn btn-primary review-submit-btn"
          @click="$emit('submit')"
          :disabled="submitting || !content"
        >
          <span v-if="!submitting">후기 작성 완료 (+1p)</span>
          <span v-else class="spinner" style="width: 1.25rem; height: 1.25rem; border-width: 2px;"></span>
        </button>
      </div>
    </div>

    <!-- Reviews List Feed (최신순) -->
    <ul class="review-feed" v-if="sortedReviews.length > 0">
      <li class="review-item fade-in" v-for="rev in sortedReviews" :key="rev.id">
        <div class="review-avatar" :class="{ anon: rev.is_anonymous }" aria-hidden="true">
          <img
            v-if="showPhoto(rev)"
            class="review-avatar-img"
            :src="rev.profile_image_url"
            alt=""
            @error="onAvatarError(rev)"
          >
          <span v-else>{{ reviewerInitial(rev) }}</span>
        </div>
        <div class="review-body">
          <div class="review-meta">
            <span class="reviewer-name">{{ reviewerName(rev) }}</span>
            <span class="reviewer-stars" :aria-label="`${rev.rating}점`">
              <span class="star-filled">{{ filledStars(rev) }}</span><span class="star-empty">{{ emptyStars(rev) }}</span>
            </span>
            <time
              class="review-time"
              v-if="rev.created_at"
              :datetime="rev.created_at"
              :title="absoluteTime(rev.created_at)"
            >{{ formatReviewTime(rev.created_at) }}</time>
          </div>
          <p class="review-text">{{ rev.content }}</p>
        </div>
      </li>
    </ul>
    <p class="review-empty" v-else>아직 후기가 없어요. 이 코스의 첫 후기를 남겨보세요! ✍️</p>
  </section>
</template>

<script setup>
import { ref, computed } from 'vue';

const props = defineProps({
  reviews: { type: Array, default: () => [] },
  rating: { type: Number, default: 5 },
  content: { type: String, default: '' },
  anonymous: { type: Boolean, default: false },
  submitting: { type: Boolean, default: false },
});

defineEmits(['update:rating', 'update:content', 'update:anonymous', 'submit']);

// 최신 후기가 위로 오도록 정렬(작성 시간 desc, 동률이면 id desc)
const sortedReviews = computed(() =>
  [...props.reviews].sort((a, b) => {
    const tb = new Date(b.created_at || 0).getTime();
    const ta = new Date(a.created_at || 0).getTime();
    return tb - ta || (b.id || 0) - (a.id || 0);
  }),
);

function clampRating(rev) {
  return Math.max(0, Math.min(5, Number(rev.rating) || 0));
}
function filledStars(rev) {
  return '★'.repeat(clampRating(rev));
}
function emptyStars(rev) {
  return '★'.repeat(5 - clampRating(rev));
}

function reviewerName(rev) {
  if (rev.is_anonymous) return '익명회원';
  return rev.display_name || rev.username || '회원';
}
function reviewerInitial(rev) {
  const name = reviewerName(rev).trim();
  return name ? name.charAt(0).toUpperCase() : '?';
}

// 프로필 사진이 있고(익명 아님), 로딩에 실패하지 않았으면 사진을, 아니면 이니셜을 보여준다.
const failedAvatars = ref({});
function showPhoto(rev) {
  return Boolean(rev.profile_image_url) && !rev.is_anonymous && !failedAvatars.value[rev.id];
}
function onAvatarError(rev) {
  failedAvatars.value = { ...failedAvatars.value, [rev.id]: true };
}

const pad = (n) => String(n).padStart(2, '0');

// 7일 이내는 상대 시간(방금 전/N분 전/N시간 전/N일 전), 그 이후는 절대 날짜
function formatReviewTime(iso) {
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return '';
  const diffMin = Math.floor((Date.now() - d.getTime()) / 60000);
  if (diffMin < 1) return '방금 전';
  if (diffMin < 60) return `${diffMin}분 전`;
  const diffHr = Math.floor(diffMin / 60);
  if (diffHr < 24) return `${diffHr}시간 전`;
  const diffDay = Math.floor(diffHr / 24);
  if (diffDay < 7) return `${diffDay}일 전`;
  return `${d.getFullYear()}.${pad(d.getMonth() + 1)}.${pad(d.getDate())}`;
}

function absoluteTime(iso) {
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return '';
  return `${d.getFullYear()}.${pad(d.getMonth() + 1)}.${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`;
}
</script>

<style scoped>
/* Reviews and ratings container */
.review-section-card {
  background: var(--glass-bg);
  backdrop-filter: blur(20px);
  border: 1px solid var(--glass-border);
  box-shadow: var(--glass-shadow);
  border-radius: var(--border-radius-lg);
  padding: 1.85rem 2rem;
  margin-top: 1.75rem;
  width: 100%;
}

.review-community-header {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  margin-bottom: 1.35rem;
  padding-bottom: 1rem;
  border-bottom: 1px solid rgba(0, 0, 0, 0.06);
}

.review-section-title {
  font-size: 1.25rem;
  font-weight: 800;
  color: var(--text-primary);
}

.review-count-badge {
  font-size: 0.8rem;
  font-weight: 700;
  color: var(--text-secondary);
  background: rgba(0, 0, 0, 0.05);
  padding: 0.2rem 0.7rem;
  border-radius: 999px;
}

/* Write box */
.review-write-box {
  background: rgba(255, 255, 255, 0.5);
  border: 1px solid rgba(0, 0, 0, 0.05);
  border-radius: var(--border-radius-md);
  padding: 1.25rem;
  margin-bottom: 1.5rem;
}

.review-write-actions {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
  flex-wrap: wrap;
}

.review-submit-btn {
  min-width: 180px;
}

/* Stars rating selection */
.stars-selection-row {
  display: flex;
  gap: 0.4rem;
  margin-bottom: 1.15rem;
  align-items: center;
}

.star-input-btn {
  background: none;
  border: none;
  cursor: pointer;
  font-size: 1.5rem;
  color: var(--text-muted);
  transition: all 0.15s ease;
}

.star-input-btn:hover,
.star-input-btn.active {
  color: #ecc94b;
  transform: scale(1.1);
}

/* Feedback text fields */
.review-textarea {
  width: 100%;
  min-height: 80px;
  padding: 0.75rem 1rem;
  border-radius: var(--border-radius-md);
  border: 1px solid rgba(0, 0, 0, 0.08);
  outline: none;
  resize: none;
  font-family: inherit;
  font-size: 0.9rem;
  margin-bottom: 0.85rem;
  background: rgba(255, 255, 255, 0.75);
}

.review-textarea:focus {
  border-color: var(--accent-color);
  background: white;
}

.anonymous-checkbox-row {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  font-size: 0.8rem;
  font-weight: 600;
  color: var(--text-secondary);
  cursor: pointer;
  user-select: none;
}

.anonymous-checkbox-row input {
  accent-color: var(--accent-color);
  cursor: pointer;
}

/* Reviews feed — vertical comment list */
.review-feed {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
}

.review-item {
  display: flex;
  gap: 0.85rem;
  padding: 1.05rem 0.25rem;
  border-top: 1px solid rgba(0, 0, 0, 0.06);
}

.review-item:first-child {
  border-top: none;
  padding-top: 0.35rem;
}

.review-avatar {
  flex: 0 0 auto;
  width: 2.4rem;
  height: 2.4rem;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 800;
  font-size: 0.95rem;
  color: #fff;
  background: linear-gradient(135deg, #f6a5b8, #e86f86);
  box-shadow: 0 3px 8px rgba(232, 111, 134, 0.22);
  user-select: none;
}

.review-avatar.anon {
  background: linear-gradient(135deg, #c7ccd6, #9aa3b2);
  box-shadow: 0 3px 8px rgba(154, 163, 178, 0.22);
}

.review-avatar-img {
  width: 100%;
  height: 100%;
  border-radius: 50%;
  object-fit: cover;
  display: block;
}

.review-body {
  flex: 1;
  min-width: 0;
}

.review-meta {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  flex-wrap: wrap;
  margin-bottom: 0.3rem;
}

.reviewer-name {
  font-weight: 800;
  font-size: 0.9rem;
  color: var(--text-primary);
}

.reviewer-stars {
  font-size: 0.85rem;
  letter-spacing: 0.5px;
  line-height: 1;
}

.reviewer-stars .star-filled {
  color: #ecc94b;
}

.reviewer-stars .star-empty {
  color: rgba(0, 0, 0, 0.16);
}

.review-time {
  margin-left: auto;
  font-size: 0.74rem;
  font-weight: 600;
  color: var(--text-muted);
  white-space: nowrap;
}

.review-text {
  font-size: 0.9rem;
  color: #4a5568;
  line-height: 1.55;
  white-space: pre-wrap;
  word-break: break-word;
}

.review-empty {
  text-align: center;
  color: var(--text-secondary);
  font-size: 0.9rem;
  font-weight: 600;
  padding: 2.5rem 1rem;
  background: rgba(255, 255, 255, 0.4);
  border-radius: var(--border-radius-md);
  border: 1px dashed rgba(0, 0, 0, 0.08);
}

@media (max-width: 640px) {
  .review-section-card {
    padding: 1.4rem 1.15rem;
  }
  .review-time {
    margin-left: 0;
    width: 100%;
  }
}
</style>
