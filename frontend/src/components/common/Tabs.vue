<template>
  <div class="tabs-header">
    <button
      v-for="tab in tabs"
      :key="tab.key"
      class="tab-btn"
      :class="{ active: modelValue === tab.key }"
      @click="$emit('update:modelValue', tab.key)"
    >
      {{ tab.label }}
    </button>
  </div>
</template>

<script setup>
defineProps({
  // [{ key, label }]
  tabs: { type: Array, required: true },
  modelValue: { type: String, required: true },
});
defineEmits(['update:modelValue']);
</script>

<style scoped>
.tabs-header {
  display: flex;
  border-bottom: 2px solid rgba(0, 0, 0, 0.04);
  gap: 1.5rem;
}
.tab-btn {
  background: none;
  border: none;
  padding: 0.6rem 0.25rem;
  font-size: 0.95rem;
  font-weight: 700;
  color: var(--text-secondary);
  cursor: pointer;
  position: relative;
  transition: all 0.2s ease;
  font-family: inherit;
}
.tab-btn:hover {
  color: var(--accent-color);
}
.tab-btn.active {
  color: var(--accent-color);
}
.tab-btn.active::after {
  content: '';
  position: absolute;
  bottom: -2px;
  left: 0;
  width: 100%;
  height: 2px;
  background: var(--accent-color);
}
</style>
