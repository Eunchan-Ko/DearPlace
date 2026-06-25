<template>
  <div class="modal-overlay" v-if="modelValue" @click.self="onOverlay">
    <div class="modal-content fade-in" :style="{ maxWidth }">
      <slot />
    </div>
  </div>
</template>

<script setup>
const props = defineProps({
  modelValue: { type: Boolean, default: false },
  maxWidth: { type: String, default: '440px' },
  closeOnOverlay: { type: Boolean, default: true },
});
const emit = defineEmits(['update:modelValue', 'close']);

function onOverlay() {
  if (!props.closeOnOverlay) return;
  emit('update:modelValue', false);
  emit('close');
}
</script>

<style scoped>
/* 전역 common.css에도 동일 규칙이 있으나, BaseModal을 self-contained로 굳혀
   전역 CSS 로드 순서/누락과 무관하게 항상 화면 중앙 고정 오버레이로 뜨게 한다. */
.modal-overlay {
  position: fixed;
  inset: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgba(45, 55, 72, 0.4);
  backdrop-filter: blur(8px);
  z-index: 1000;
  padding: 1rem;
}

.modal-content {
  width: 100%;
  background: #fff;
  border-radius: var(--border-radius-lg, 20px);
  padding: 2.25rem;
  box-shadow: 0 20px 45px rgba(0, 0, 0, 0.15);
  border: 1px solid rgba(255, 255, 255, 0.8);
  position: relative;
  max-height: calc(100vh - 2rem);
  overflow-y: auto;
}

.fade-in {
  animation: dp-modal-fade-in 0.32s cubic-bezier(0.16, 1, 0.3, 1) forwards;
}

@keyframes dp-modal-fade-in {
  from { opacity: 0; transform: translateY(15px); }
  to { opacity: 1; transform: translateY(0); }
}
</style>
