<template>
  <BaseModal v-model="open" max-width="440px">
    <div class="course-complete-modal">
      <div class="complete-icon">✓</div>
      <h3 class="modal-title">코스 생성 완료</h3>
      <p class="modal-desc">
        <strong>{{ title }}</strong><br>
        비공개로 저장되어 마이페이지에서만 확인할 수 있어요.
      </p>
      <div class="modal-actions">
        <button class="btn btn-secondary" @click="close">닫기</button>
        <button class="btn btn-primary" @click="goToCourse">코스 확인하기</button>
      </div>
    </div>
  </BaseModal>
</template>

<script setup>
import { computed } from 'vue';
import BaseModal from '@/components/common/BaseModal.vue';

const props = defineProps({
  modelValue: { type: Boolean, default: false },
  courseId: { type: [Number, String], default: null },
  title: { type: String, default: '생성된 코스' },
});
const emit = defineEmits(['update:modelValue']);

const open = computed({
  get: () => props.modelValue,
  set: (v) => emit('update:modelValue', v),
});

function close() {
  emit('update:modelValue', false);
}

function goToCourse() {
  if (!props.courseId) return;
  window.location.href = `/courses/${props.courseId}/`;
}
</script>

<style scoped>
.course-complete-modal {
  text-align: center;
}

.complete-icon {
  width: 3.5rem;
  height: 3.5rem;
  border-radius: 50%;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  margin-bottom: 1rem;
  background: rgba(231, 248, 238, 0.95);
  color: #3f9d62;
  font-size: 1.7rem;
  font-weight: 900;
}

.modal-title {
  font-size: 1.6rem;
  font-weight: 800;
  margin-bottom: 0.75rem;
  color: var(--text-primary);
}

.modal-desc {
  font-size: 1rem;
  color: var(--text-secondary);
  margin-bottom: 1.5rem;
  line-height: 1.5;
}

.modal-actions {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 0.75rem;
  margin-top: 1.5rem;
}

.modal-actions .btn {
  padding: 0.8rem 1.25rem;
  font-size: 0.95rem;
}
</style>
