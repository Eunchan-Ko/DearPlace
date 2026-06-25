<template>
  <BaseModal v-model="open" max-width="440px">
    <div class="modal-title-row">
      <h3 class="modal-title">새 그룹 만들기</h3>
      <button class="btn-mini btn-secondary" @click="$emit('add-friend')">+ 친구 추가</button>
    </div>
    <p class="modal-desc">그룹을 만들고 함께할 친구를 초대하세요.</p>

    <div class="input-group" style="margin-bottom: 0.75rem;">
      <label>그룹 이름</label>
      <input type="text" v-model="newGroupName" placeholder="예: 성수동 주말 나들이">
    </div>
    <div class="input-group" style="margin-bottom: 0.75rem;">
      <label>그룹 유형</label>
      <select class="user-select-dropdown" style="width: 100%; padding: 0.75rem;" v-model="newGroupType">
        <option value="couple">💑 연인 데이트</option>
        <option value="friends">🍻 친구들과 모임</option>
        <option value="family">👨‍👩‍👧‍👦 가족 나들이</option>
      </select>
    </div>

    <div class="input-group">
      <label style="font-size: 0.8rem; color: var(--text-secondary); display:block; margin-bottom: 0.4rem;">친구 초대 (선택)</label>
      <div v-if="friends.length" class="friend-invite-list">
        <label v-for="f in friends" :key="f.id" class="friend-invite-row">
          <input class="friend-check" type="checkbox" :checked="selectedInvitees.includes(f.username)" @change="toggleInvitee(f.username)">
          <span class="friend-nickname">{{ f.display_name || f.nickname || f.username }}</span>
        </label>
      </div>
      <p v-else style="font-size:0.8rem; color:var(--text-secondary); margin:0;">초대할 친구가 없습니다. 마이페이지에서 친구를 먼저 추가하세요.</p>
    </div>

    <div class="modal-actions">
      <button class="btn btn-secondary" @click="close">닫기</button>
      <button class="btn btn-primary" @click="create" :disabled="!newGroupName">새 그룹 만들기</button>
    </div>
  </BaseModal>
</template>

<script setup>
import { ref, computed, watch } from 'vue';
import BaseModal from '@/components/common/BaseModal.vue';

const props = defineProps({
  modelValue: { type: Boolean, default: false },
  friends: { type: Array, default: () => [] },
});
const emit = defineEmits(['update:modelValue', 'add-friend', 'create']);

const open = computed({
  get: () => props.modelValue,
  set: (v) => emit('update:modelValue', v),
});

const newGroupName = ref('');
const newGroupType = ref('couple');
const selectedInvitees = ref([]);

// 모달이 열릴 때 입력 상태 초기화
watch(
  () => props.modelValue,
  (v) => {
    if (v) {
      newGroupName.value = '';
      newGroupType.value = 'couple';
      selectedInvitees.value = [];
    }
  },
);

function close() {
  emit('update:modelValue', false);
}

function toggleInvitee(username) {
  const idx = selectedInvitees.value.indexOf(username);
  if (idx > -1) selectedInvitees.value.splice(idx, 1);
  else selectedInvitees.value.push(username);
}

function create() {
  if (!newGroupName.value) return;
  emit('create', {
    name: newGroupName.value,
    type: newGroupType.value,
    invitee_usernames: [...selectedInvitees.value],
  });
}
</script>

<style scoped>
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

.input-group {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.input-group label {
  font-size: 0.95rem;
  font-weight: 600;
  color: #4a5568;
}

.input-group input {
  width: 100%;
  padding: 1.1rem 1.25rem;
  border: 1px solid rgba(0, 0, 0, 0.08);
  border-radius: var(--border-radius-md);
  background: rgba(255, 255, 255, 0.7);
  font-size: 1.05rem;
  color: var(--text-primary);
  transition: all 0.3s ease;
  font-family: inherit;
}

.input-group input:focus {
  outline: none;
  background: #ffffff;
  border-color: var(--accent-color);
  box-shadow: 0 0 0 4px rgba(255, 230, 234, 0.22);
}

.user-select-dropdown {
  padding: 0.35rem 0.75rem;
  border-radius: 20px;
  border: 1px solid rgba(0, 0, 0, 0.08);
  background: rgba(255, 255, 255, 0.7);
  font-family: inherit;
  font-size: 0.8rem;
  font-weight: 600;
  cursor: pointer;
  outline: none;
}

.btn-mini {
  padding: 0.4rem 0.8rem;
  font-size: 0.8rem;
  border-radius: 20px;
  font-weight: 700;
  border: none;
  cursor: pointer;
  background: var(--accent-color);
  color: white;
  box-shadow: 0 3px 8px rgba(230, 126, 148, 0.2);
  transition: all 0.2s ease;
}

.btn-mini:hover {
  transform: translateY(-1px);
  box-shadow: 0 5px 12px rgba(230, 126, 148, 0.24);
}

.btn-mini.btn-secondary {
  background: #ffffff;
  color: var(--text-primary);
  border: 1px solid rgba(0, 0, 0, 0.08);
}

.modal-title-row {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 1rem;
  margin-bottom: 0.75rem;
}

.modal-title-row .modal-title {
  margin-bottom: 0;
}

.modal-title-row .btn-mini {
  flex: 0 0 auto;
}

.friend-invite-list {
  max-height: 150px;
  overflow-y: auto;
  border: 1px solid rgba(232, 111, 134, 0.14);
  border-radius: 14px;
  padding: 0.45rem;
  background: rgba(255, 255, 255, 0.76);
}

.friend-invite-row {
  display: flex;
  align-items: center;
  gap: 0.65rem;
  min-height: 2.35rem;
  padding: 0.38rem 0.5rem;
  cursor: pointer;
  border-radius: 12px;
  font-size: 0.92rem;
  transition: background 0.16s ease;
}

.friend-invite-row:hover {
  background: rgba(255, 230, 234, 0.36);
}

.friend-check {
  width: 1.05rem;
  height: 1.05rem;
  flex: 0 0 1.05rem;
  accent-color: var(--accent-color);
}

.friend-nickname {
  flex: 1;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  color: var(--text-primary);
  font-weight: 700;
}

@media (max-width: 768px) {
  .modal-title-row {
    align-items: center;
    gap: 0.75rem;
  }
}
</style>
