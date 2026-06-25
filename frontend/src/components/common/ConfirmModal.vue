<template>
  <BaseModal
    :model-value="ui.confirmBox.open"
    :close-on-overlay="false"
    max-width="400px"
    @update:model-value="(v) => { if (!v) ui.settleConfirm(false); }"
  >
    <div class="confirm-box">
      <h3 v-if="ui.confirmBox.title" class="modal-title">{{ ui.confirmBox.title }}</h3>
      <p class="modal-desc">{{ ui.confirmBox.message }}</p>
      <div class="modal-actions">
        <button class="btn btn-secondary" @click="ui.settleConfirm(false)">
          {{ ui.confirmBox.cancelText }}
        </button>
        <button
          class="btn btn-primary"
          :class="{ danger: ui.confirmBox.danger }"
          @click="ui.settleConfirm(true)"
        >
          {{ ui.confirmBox.confirmText }}
        </button>
      </div>
    </div>
  </BaseModal>
</template>

<script setup>
import BaseModal from '@/components/common/BaseModal.vue';
import { useUiStore } from '@/stores/ui';

const ui = useUiStore();
</script>

<style scoped>
.confirm-box {
  text-align: center;
}

.modal-title {
  font-size: 1.35rem;
  font-weight: 800;
  margin-bottom: 0.6rem;
  color: var(--text-primary);
}

.modal-desc {
  font-size: 1rem;
  color: var(--text-secondary);
  line-height: 1.5;
  margin-bottom: 1.5rem;
  white-space: pre-line;
}

.modal-actions {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 0.75rem;
}

.modal-actions .btn {
  padding: 0.8rem 1.25rem;
  font-size: 0.95rem;
}

.btn-primary.danger {
  background: #e5484d;
  box-shadow: 0 3px 10px rgba(229, 72, 77, 0.28);
}

.btn-primary.danger:hover {
  background: #d83a3f;
}
</style>
