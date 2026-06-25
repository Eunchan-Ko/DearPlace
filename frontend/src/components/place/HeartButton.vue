<template>
  <button class="heart-button" :class="{ active }" @click.stop="$emit('toggle')">
    <svg
      style="width: 1.1rem; height: 1.1rem;"
      viewBox="0 0 24 24"
      :fill="filled ? 'currentColor' : 'none'"
      stroke="currentColor"
      stroke-width="2"
    >
      <path d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78l1.06 1.06L12 21.23l7.78-7.78 1.06-1.06a5.5 5.5 0 0 0 0-7.78z" />
    </svg>
  </button>
</template>

<script setup>
defineProps({
  active: { type: Boolean, default: false },
  // svg fill 여부 (그룹 모드 등에서 active와 별개로 채움 제어)
  filled: { type: Boolean, default: false },
});
defineEmits(['toggle']);
</script>

<style scoped>
.heart-button {
  background: none;
  border: none;
  cursor: pointer;
  width: 2.25rem;
  height: 2.25rem;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 50%;
  color: var(--text-muted);
  transition: all 0.2s ease;
  background: rgba(0, 0, 0, 0.02);
}
.heart-button:hover {
  color: var(--accent-color);
  background: rgba(255, 230, 234, 0.48);
  transform: scale(1.1);
}
.heart-button.active {
  color: var(--accent-color);
  background: rgba(255, 230, 234, 0.56);
}
.heart-button.active svg {
  fill: var(--accent-color);
}
</style>
