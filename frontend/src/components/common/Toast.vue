<template>
  <transition name="dp-toast-fade">
    <div class="dp-toast" v-if="ui.toast">{{ ui.toast }}</div>
  </transition>
</template>

<script setup>
import { useUiStore } from '@/stores/ui';
const ui = useUiStore();
</script>

<style scoped>
.dp-toast {
  position: fixed;
  bottom: 2rem;
  left: 50%;
  transform: translateX(-50%);
  background: var(--text-primary);
  color: #fff;
  padding: 0.8rem 1.4rem;
  border-radius: 999px;
  font-weight: 700;
  font-size: 0.92rem;
  z-index: 2000;
  box-shadow: 0 10px 30px rgba(0, 0, 0, 0.2);
}
.dp-toast-fade-enter-active,
.dp-toast-fade-leave-active {
  transition: opacity 0.25s ease, transform 0.25s ease;
}
.dp-toast-fade-enter-from,
.dp-toast-fade-leave-to {
  opacity: 0;
  transform: translateX(-50%) translateY(10px);
}
</style>
