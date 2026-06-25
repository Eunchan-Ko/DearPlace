<template>
  <BaseModal v-model="open" max-width="420px">
    <div class="members-modal">
      <h3 class="modal-title">{{ groupName || '그룹' }} 멤버</h3>

      <p v-if="loading" class="members-empty">불러오는 중...</p>

      <template v-else>
        <div class="members-section">
          <label class="members-label">참여 중 ({{ members.length }})</label>
          <ul v-if="members.length" class="members-list">
            <li v-for="m in members" :key="'a' + m.id" class="member-row">
              <span class="member-avatar">👤</span>
              <span class="member-name">{{ m.display_name || m.nickname || m.username }}</span>
            </li>
          </ul>
          <p v-else class="members-empty">참여 중인 멤버가 없습니다.</p>
        </div>

        <div class="members-section" v-if="pending.length">
          <label class="members-label">초대 중 ({{ pending.length }})</label>
          <ul class="members-list">
            <li v-for="m in pending" :key="'p' + m.id" class="member-row pending">
              <span class="member-avatar">👤</span>
              <span class="member-name">{{ m.display_name || m.nickname || m.username }}</span>
              <span class="member-tag">대기 중</span>
            </li>
          </ul>
        </div>
      </template>

      <div class="members-actions">
        <button class="btn btn-primary" @click="close">닫기</button>
      </div>
    </div>
  </BaseModal>
</template>

<script setup>
import { ref, computed, watch } from 'vue';
import BaseModal from '@/components/common/BaseModal.vue';
import { groupsApi } from '@/api/groups';

const props = defineProps({
  modelValue: { type: Boolean, default: false },
  groupId: { type: [Number, String], default: null },
});
const emit = defineEmits(['update:modelValue']);

const open = computed({
  get: () => props.modelValue,
  set: (v) => emit('update:modelValue', v),
});

const loading = ref(false);
const members = ref([]);
const pending = ref([]);
const groupName = ref('');

watch(
  () => [props.modelValue, props.groupId],
  ([isOpen, gid]) => {
    if (isOpen && gid != null) loadMembers(gid);
  },
  { immediate: true },
);

async function loadMembers(gid) {
  loading.value = true;
  members.value = [];
  pending.value = [];
  groupName.value = '';
  try {
    const data = await groupsApi.members(gid);
    members.value = data.members || [];
    pending.value = data.pending_members || [];
    groupName.value = data.group ? data.group.name : '';
  } catch (e) {
    console.error('그룹 멤버 조회 실패:', e);
  } finally {
    loading.value = false;
  }
}

function close() {
  emit('update:modelValue', false);
}
</script>

<style scoped>
.modal-title {
  font-size: 1.5rem;
  font-weight: 800;
  margin-bottom: 1.1rem;
  color: var(--text-primary);
}

.members-section {
  margin-bottom: 1.1rem;
}

.members-label {
  display: block;
  font-size: 0.82rem;
  font-weight: 700;
  color: var(--text-secondary);
  margin-bottom: 0.5rem;
}

.members-list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 0.4rem;
}

.member-row {
  display: flex;
  align-items: center;
  gap: 0.6rem;
  padding: 0.55rem 0.7rem;
  border-radius: 12px;
  background: rgba(255, 248, 250, 0.7);
  border: 1px solid rgba(232, 111, 134, 0.12);
}

.member-row.pending {
  background: rgba(245, 245, 247, 0.7);
  border-color: rgba(0, 0, 0, 0.06);
}

.member-avatar {
  width: 1.9rem;
  height: 1.9rem;
  flex: 0 0 1.9rem;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border-radius: 50%;
  background: #fff;
  border: 1px solid rgba(232, 111, 134, 0.16);
  font-size: 0.95rem;
}

.member-name {
  flex: 1;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-weight: 700;
  color: var(--text-primary);
}

.member-tag {
  flex: 0 0 auto;
  font-size: 0.72rem;
  font-weight: 700;
  color: var(--text-secondary);
  background: rgba(0, 0, 0, 0.05);
  border-radius: 999px;
  padding: 0.15rem 0.55rem;
}

.members-empty {
  font-size: 0.9rem;
  color: var(--text-secondary);
  margin: 0.25rem 0;
}

.members-actions {
  margin-top: 1.25rem;
}

.members-actions .btn {
  width: 100%;
  padding: 0.8rem 1.25rem;
  font-size: 0.95rem;
}
</style>
