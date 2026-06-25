<template>
  <div class="places-list">
    <slot />
    <div class="list-placeholder" v-if="empty">
      <slot name="placeholder" />
    </div>
  </div>
</template>

<script setup>
defineProps({
  empty: { type: Boolean, default: false },
});
</script>

<style scoped>
.places-list {
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
  flex-grow: 1;
  overflow-y: auto;
  padding-right: 0.25rem;
}
.places-list::-webkit-scrollbar {
  width: 6px;
}
.places-list::-webkit-scrollbar-thumb {
  background: rgba(0, 0, 0, 0.08);
  border-radius: 10px;
}
.list-placeholder {
  text-align: center;
  padding: 3rem 1.5rem;
  color: var(--text-secondary);
  font-size: 0.9rem;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.75rem;
}
.list-placeholder :deep(.placeholder-icon) {
  width: 2.5rem;
  height: 2.5rem;
  color: var(--text-muted);
}
</style>
