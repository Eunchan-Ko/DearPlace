<template>
  <div class="timeline-step-wrapper">
    <!-- Travel time indicator between stages -->
    <div class="travel-indicator-row" v-if="index > 0">
      <div class="travel-info-pill">
        <span>🚶 도보 약 {{ detail.travel_time_from_prev }}분</span>
      </div>
    </div>

    <!-- Stage timeline card -->
    <div class="timeline-item-row">
      <div class="step-indicator-bubble">
        <span>{{ index + 1 }}</span>
      </div>
      <div
        class="timeline-stage-card"
        :class="{ focused: focused, dragging: dragging, dragOver: dragOver }"
        :draggable="editable"
        @dragstart="$emit('dragstart', index, $event)"
        @dragover.prevent="$emit('dragover', index)"
        @drop.prevent="$emit('drop', index)"
        @dragend="$emit('dragend')"
        @touchstart="$emit('touchstart', index, $event)"
        @touchmove="$emit('touchmove', $event)"
        @touchend="$emit('touchend')"
        @click="$emit('stage-click', detail.place)"
      >
        <span class="stage-category">{{ detail.place.category }}</span>
        <h4 class="stage-title">{{ detail.place.name }}</h4>
        <p class="stage-address">{{ detail.place.address }}</p>

        <!-- Edit Actions overlay -->
        <div class="stage-edit-actions" v-if="editable">
          <button class="btn-stage-action" title="위로" v-if="index > 0" @click.stop="$emit('move-up', index)">▲</button>
          <button class="btn-stage-action" title="아래로" v-if="index < total - 1" @click.stop="$emit('move-down', index)">▼</button>
          <button class="btn-stage-action delete" title="삭제" :disabled="total <= 1" @click.stop="$emit('delete', index)">❌</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
defineProps({
  detail: { type: Object, required: true },
  index: { type: Number, required: true },
  total: { type: Number, required: true },
  editable: { type: Boolean, default: false },
  focused: { type: Boolean, default: false },
  dragging: { type: Boolean, default: false },
  dragOver: { type: Boolean, default: false },
});

defineEmits([
  'dragstart',
  'dragover',
  'drop',
  'dragend',
  'touchstart',
  'touchmove',
  'touchend',
  'stage-click',
  'move-up',
  'move-down',
  'delete',
]);
</script>

<style scoped>
.timeline-step-wrapper {
  display: flex;
  flex-direction: column;
  position: relative;
}

.timeline-item-row {
  display: flex;
  gap: 1.25rem;
  position: relative;
  align-items: flex-start;
}

.step-indicator-bubble {
  width: 2.5rem;
  height: 2.5rem;
  border-radius: 50%;
  background: white;
  border: 2.5px solid #dff5ff;
  box-shadow: 0 4px 10px rgba(74, 154, 205, 0.12);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 0.95rem;
  font-weight: 800;
  color: var(--accent-color);
  flex-shrink: 0;
  margin-top: 0.5rem;
  z-index: 2;
}

.timeline-stage-card {
  flex-grow: 1;
  background: white;
  border: 1px solid rgba(0, 0, 0, 0.04);
  border-radius: var(--border-radius-md);
  padding: 1.25rem;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.01);
  transition: all 0.25s ease;
  position: relative;
  cursor: pointer;
  touch-action: pan-y;
}

.timeline-stage-card:hover {
  border-color: rgba(74, 154, 205, 0.16);
  box-shadow: 0 6px 20px rgba(74, 154, 205, 0.06);
}

.timeline-stage-card.focused {
  border-color: var(--accent-color);
  box-shadow: 0 4px 15px rgba(74, 154, 205, 0.08);
}

.timeline-stage-card[draggable='true'] {
  cursor: grab;
}

.timeline-stage-card[draggable='true']:active {
  cursor: grabbing;
}

.timeline-stage-card.dragging {
  opacity: 0.56;
  transform: scale(0.985);
}

.timeline-stage-card.dragOver {
  border-color: rgba(232, 111, 134, 0.42);
  box-shadow: 0 8px 24px rgba(230, 126, 148, 0.1);
}

.stage-title {
  font-size: 1rem;
  font-weight: 700;
  color: var(--text-primary);
  line-height: 1.2;
  margin-bottom: 0.25rem;
  max-width: 80%;
}

.stage-category {
  font-size: 0.75rem;
  font-weight: 700;
  color: var(--accent-color);
  margin-bottom: 0.25rem;
}

.stage-address {
  font-size: 0.8rem;
  color: var(--text-secondary);
}

/* Edit actions on timeline stage card */
.stage-edit-actions {
  position: absolute;
  top: 1rem;
  right: 1rem;
  display: flex;
  gap: 0.35rem;
}

.btn-stage-action {
  background: rgba(0, 0, 0, 0.02);
  border: none;
  cursor: pointer;
  width: 1.85rem;
  height: 1.85rem;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--text-secondary);
  transition: all 0.2s ease;
}

.btn-stage-action:hover {
  background: rgba(74, 154, 205, 0.1);
  color: var(--accent-color);
}

.btn-stage-action.delete:hover {
  background: #fff5f5;
  color: #e53e3e;
}

.btn-stage-action:disabled,
.btn-stage-action:disabled:hover {
  cursor: not-allowed;
  opacity: 0.35;
  background: rgba(0, 0, 0, 0.02);
  color: var(--text-secondary);
}

/* Travel/Transit connector path indicator */
.travel-indicator-row {
  display: flex;
  align-items: center;
  margin-left: 1.25rem;
  padding: 0.75rem 0 0.75rem 2.5rem;
  position: relative;
}

/* 단계를 잇는 점선 세로 연결선 (기존 `background: dashed`는 유효하지 않은 CSS라 그려지지 않았음) */
.travel-indicator-row::before {
  content: '';
  position: absolute;
  top: -0.75rem;
  left: 0;
  bottom: -0.1rem;
  width: 0;
  border-left: 2px dashed rgba(74, 154, 205, 0.4);
  z-index: 1;
}

/* 연결선 끝의 방향 화살표 — 다음 단계로 이어지는 흐름을 표현 */
.travel-indicator-row::after {
  content: '';
  position: absolute;
  left: -4px;
  bottom: -0.5rem;
  width: 0;
  height: 0;
  border-left: 5px solid transparent;
  border-right: 5px solid transparent;
  border-top: 7px solid rgba(74, 154, 205, 0.55);
  z-index: 2;
}

.travel-info-pill {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  background: rgba(74, 154, 205, 0.08);
  border: 1px solid rgba(74, 154, 205, 0.14);
  border-radius: 20px;
  padding: 0.35rem 0.75rem;
  font-size: 0.75rem;
  font-weight: 700;
  color: var(--accent-color);
}
</style>
