<template>
  <div
    class="place-item"
    :class="{ focused }"
    :style="itemStyle"
    @click="$emit('focus', place)"
  >
    <div class="place-info-col">
      <span class="place-category">{{ place.category }}</span>
      <h4 class="place-title">{{ place.name }}</h4>
      <span class="place-subinfo">{{ place.address }}</span>
      <slot name="meta" />
    </div>
    <div class="place-actions">
      <!-- 핀(오늘의 픽) 버튼 -->
      <button
        class="heart-button pin-button"
        :class="{ active: pinned }"
        :style="pinned ? 'filter: none;' : ''"
        @click.stop="$emit('toggle-pin', place)"
        title="핵심 장소로 핀 설정"
      >
        📍
      </button>
      <!-- 하트/그룹 액션은 슬롯으로 주입 (탭별로 다른 버튼) -->
      <slot name="heart" />
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue';

const props = defineProps({
  place: { type: Object, required: true },
  focused: { type: Boolean, default: false },
  pinned: { type: Boolean, default: false },
  // 왼쪽 색상 보더 (그룹/개인 찜 구분)
  borderColor: { type: String, default: '' },
});
defineEmits(['focus', 'toggle-pin']);

const itemStyle = computed(() =>
  props.borderColor ? { borderLeft: `4px solid ${props.borderColor}` } : {},
);
</script>

<style scoped>
.place-item {
  background: white;
  border: 1px solid rgba(0, 0, 0, 0.03);
  border-radius: var(--border-radius-md);
  padding: 1.25rem;
  display: flex;
  justify-content: space-between;
  align-items: center;
  box-shadow: 0 4px 15px rgba(0, 0, 0, 0.01);
  transition: all 0.25s ease;
  cursor: pointer;
}
.place-item:hover {
  transform: translateY(-2px);
  box-shadow: 0 6px 20px rgba(0, 0, 0, 0.03);
  border-color: rgba(74, 154, 205, 0.16);
}
.place-item.focused {
  border-color: var(--accent-color);
  box-shadow: 0 4px 15px rgba(74, 154, 205, 0.08);
}
.place-info-col {
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
  max-width: 80%;
}
.place-title {
  font-size: 1rem;
  font-weight: 700;
  color: var(--text-primary);
  line-height: 1.2;
}
.place-subinfo {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  font-size: 0.75rem;
  color: var(--text-secondary);
}
.place-category {
  font-weight: 700;
  color: var(--accent-color);
}
.place-actions {
  display: flex;
  gap: 8px;
  align-items: center;
}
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
.pin-button {
  background: transparent;
  border: none;
  font-size: 1.2rem;
  cursor: pointer;
  filter: grayscale(100%);
  transition: filter 0.2s;
}
@media (max-width: 1023px) {
  .place-item {
    padding: 1rem;
  }
}
</style>
