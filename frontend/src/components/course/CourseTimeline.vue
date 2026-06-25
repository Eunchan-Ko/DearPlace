<template>
  <div>
    <!-- Timeline of stages -->
    <div class="course-timeline">
      <CourseStep
        v-for="(detail, idx) in details"
        :key="detail.id != null ? detail.id : 'idx-' + idx"
        :detail="detail"
        :index="idx"
        :total="details.length"
        :editable="editable"
        :focused="focusedIndex === idx"
        :dragging="draggedIndex === idx"
        :drag-over="dragOverIndex === idx"
        @dragstart="(i, e) => $emit('dragstart', i, e)"
        @dragover="(i) => $emit('dragover', i)"
        @drop="(i) => $emit('drop', i)"
        @dragend="$emit('dragend')"
        @touchstart="(i, e) => $emit('touchstart', i, e)"
        @touchmove="(e) => $emit('touchmove', e)"
        @touchend="$emit('touchend')"
        @stage-click="(place) => $emit('stage-click', place)"
        @move-up="(i) => $emit('move-up', i)"
        @move-down="(i) => $emit('move-down', i)"
        @delete="(i) => $emit('delete', i)"
      />
    </div>

    <div class="timeline-item-row timeline-add-row" v-if="editable">
      <div class="step-indicator-bubble add-place-bubble">
        <span>＋</span>
      </div>
      <button type="button" class="timeline-add-card" @click="$emit('add')">
        <span class="timeline-add-icon">＋</span>
        <span>장소 추가하기</span>
      </button>
    </div>
  </div>
</template>

<script setup>
import CourseStep from '@/components/course/CourseStep.vue';

defineProps({
  details: { type: Array, required: true },
  editable: { type: Boolean, default: false },
  focusedIndex: { type: Number, default: 0 },
  draggedIndex: { type: Number, default: null },
  dragOverIndex: { type: Number, default: null },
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
  'add',
]);
</script>

<style scoped>
.course-timeline {
  display: flex;
  flex-direction: column;
  gap: 0;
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

.add-place-bubble {
  background: rgba(255, 255, 255, 0.72);
  border-color: rgba(232, 111, 134, 0.18);
  color: rgba(232, 111, 134, 0.72);
}

.timeline-add-row {
  margin-top: 0.85rem;
}

.timeline-add-card {
  flex-grow: 1;
  min-height: 4.4rem;
  border: 1px dashed rgba(111, 104, 109, 0.22);
  border-radius: var(--border-radius-md);
  background: rgba(255, 255, 255, 0.54);
  color: var(--text-secondary);
  font-family: inherit;
  font-size: 0.95rem;
  font-weight: 800;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 0.45rem;
  cursor: pointer;
  transition: all 0.2s ease;
  box-shadow: 0 4px 18px rgba(230, 126, 148, 0.04);
}

.timeline-add-card:hover {
  background: rgba(255, 230, 234, 0.58);
  border-color: rgba(232, 111, 134, 0.35);
  color: var(--accent-color);
  box-shadow: 0 8px 22px rgba(230, 126, 148, 0.08);
}

.timeline-add-icon {
  font-size: 1.15rem;
  line-height: 1;
}
</style>
