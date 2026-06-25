<template>
  <div class="review-section-card">
    <h3 class="review-section-title">✍️ 코스 평가 및 후기</h3>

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

    <label class="anonymous-checkbox-row">
      <input
        type="checkbox"
        :checked="anonymous"
        @change="$emit('update:anonymous', $event.target.checked)"
      >
      <span>익명으로 후기 등록</span>
    </label>

    <button
      class="btn btn-primary btn-block"
      @click="$emit('submit')"
      :disabled="submitting || !content"
    >
      <span v-if="!submitting">후기 작성 완료 (+1p)</span>
      <span v-else class="spinner" style="width: 1.25rem; height: 1.25rem; border-width: 2px;"></span>
    </button>

    <!-- Reviews List Feed -->
    <div class="existing-reviews-list" v-if="reviews.length > 0">
      <div class="review-card fade-in" v-for="rev in reviews" :key="rev.id">
        <div class="review-header-line">
          <span class="reviewer-name">{{ rev.is_anonymous ? '익명회원' : rev.username }}</span>
          <span class="reviewer-stars">{{ '★'.repeat(rev.rating) }}{{ '☆'.repeat(5 - rev.rating) }}</span>
        </div>
        <p class="review-body-text">{{ rev.content }}</p>
      </div>
    </div>
  </div>
</template>

<script setup>
defineProps({
  reviews: { type: Array, default: () => [] },
  rating: { type: Number, default: 5 },
  content: { type: String, default: '' },
  anonymous: { type: Boolean, default: false },
  submitting: { type: Boolean, default: false },
});

defineEmits(['update:rating', 'update:content', 'update:anonymous', 'submit']);
</script>

<style scoped>
/* Reviews and ratings container */
.review-section-card {
  background: var(--glass-bg);
  backdrop-filter: blur(20px);
  border: 1px solid var(--glass-border);
  box-shadow: var(--glass-shadow);
  border-radius: var(--border-radius-lg);
  padding: 1.65rem;
  margin-top: 1.35rem;
}

.review-section-title {
  font-size: 1.1rem;
  font-weight: 800;
  color: var(--text-primary);
  margin-bottom: 1.2rem;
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
  margin-bottom: 1rem;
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
  margin-bottom: 1.15rem;
  cursor: pointer;
  user-select: none;
}

.anonymous-checkbox-row input {
  accent-color: var(--accent-color);
  cursor: pointer;
}

/* Existing Reviews List */
.existing-reviews-list {
  display: flex;
  flex-direction: column;
  gap: 0.9rem;
  margin-top: 1.25rem;
  max-height: 250px;
  overflow-y: auto;
  padding-right: 0.25rem;
}

.review-card {
  background: white;
  border: 1px solid rgba(0, 0, 0, 0.03);
  border-radius: var(--border-radius-md);
  padding: 1rem;
  display: flex;
  flex-direction: column;
  gap: 0.35rem;
  box-shadow: 0 2px 10px rgba(0, 0, 0, 0.01);
}

.review-header-line {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 0.75rem;
  font-weight: 700;
}

.reviewer-name {
  color: var(--text-primary);
}

.reviewer-stars {
  color: #ecc94b;
}

.review-body-text {
  font-size: 0.85rem;
  color: #4a5568;
  line-height: 1.4;
}
</style>
