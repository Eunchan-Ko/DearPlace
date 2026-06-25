<template>
  <BaseModal v-model="open" max-width="440px">
    <div class="modal-title-row">
      <h3 class="modal-title">플래닝 그룹 관리</h3>
      <button class="btn-mini btn-secondary" @click="$emit('add-friend')">+ 친구 추가</button>
    </div>
    <p class="modal-desc">참여 중인 그룹을 선택하거나 친구를 초대하세요.</p>

    <!-- 받은 그룹 초대 -->
    <div v-if="invitations.length" class="group-invite-panel" style="margin-bottom: 1rem; padding: 0.75rem; background: rgba(255,116,140,0.08); border-radius: 12px;">
      <label style="font-size: 0.85rem; font-weight: 700; color: var(--text-secondary); display: block; margin-bottom: 0.5rem;">받은 그룹 초대</label>
      <div v-for="inv in invitations" :key="inv.membership_id" class="group-invite-card" style="display:flex; align-items:center; gap:0.5rem; margin-bottom:0.4rem;">
        <p class="group-invite-desc">
          <strong>{{ inv.invited_by ? (inv.invited_by.display_name || inv.invited_by.nickname || inv.invited_by.username) : '그룹장' }}님이</strong>
          {{ displayName }}님에게
          <b>{{ inv.group.name }}</b> 그룹 초대를 보냈습니다.
        </p>
        <span style="flex:1; font-size:0.9rem; font-weight:600;">{{ inv.group.name }}</span>
        <button class="btn-mini btn-primary" @click="$emit('respond', inv.membership_id, 'accept')">수락</button>
        <button class="btn-mini btn-secondary" @click="$emit('respond', inv.membership_id, 'reject')">거절</button>
      </div>
    </div>

    <!-- 내 그룹 목록 (메인) -->
    <label style="font-size: 0.85rem; font-weight: 700; color: var(--text-secondary); display: block; margin-bottom: 0.5rem;">내 그룹</label>
    <div v-if="groups.length" class="group-manage-list">
      <div v-for="g in groups" :key="g.id" class="group-manage-card" :class="{ active: g.id === activeGroupId }">
        <div class="group-manage-row">
          <button @click="$emit('view-members', g.id)" class="group-select-button" title="멤버 보기">
            <span v-if="g.id === activeGroupId" class="active-group-indicator">✓</span>
            <span class="group-select-name">{{ g.name }}</span>
            <span class="group-members-peek" aria-hidden="true">👥</span>
          </button>
          <button v-if="g.id !== activeGroupId" class="btn-mini btn-secondary" @click="$emit('select-group', g.id)">선택</button>
          <span v-else class="btn-mini current-group-pill">현재 그룹</span>
          <button class="btn-mini btn-secondary" @click="toggleInvitePanel(g.id)">친구 초대</button>
          <button v-if="g.can_delete" class="btn-mini btn-danger" @click="$emit('delete-group', g)" :disabled="deletingGroupId === g.id">
            {{ deletingGroupId === g.id ? '삭제 중...' : '삭제' }}
          </button>
        </div>

        <!-- 그룹별 친구 초대 패널 -->
        <div v-if="inviteOpenGroupId === g.id" class="group-invite-inline-panel">
          <div v-if="friends.length" class="friend-invite-list compact">
            <label v-for="f in friends" :key="f.id" class="friend-invite-row">
              <input class="friend-check" type="checkbox" :checked="existingInviteSelected.includes(f.username)" @change="toggleExistingInvitee(f.username)">
              <span class="friend-nickname">{{ f.display_name || f.nickname || f.username }}</span>
            </label>
            <button class="btn-mini btn-primary" style="margin-top:0.5rem;" :disabled="!existingInviteSelected.length" @click="invite(g.id)">선택한 친구 초대하기</button>
          </div>
          <p v-else style="font-size:0.8rem; color:var(--text-secondary); margin:0;">초대할 친구가 없습니다. 마이페이지에서 친구를 먼저 추가하세요.</p>
        </div>
      </div>
    </div>
    <p v-else style="font-size:0.85rem; color:var(--text-secondary);">아직 참여 중인 그룹이 없습니다. 새 그룹을 만들어보세요.</p>

    <div class="modal-actions">
      <button class="btn btn-secondary" @click="close">닫기</button>
      <button class="btn btn-primary" @click="$emit('new-group')">+ 새 그룹 만들기</button>
    </div>
  </BaseModal>
</template>

<script setup>
import { ref, computed, watch } from 'vue';
import BaseModal from '@/components/common/BaseModal.vue';

const props = defineProps({
  modelValue: { type: Boolean, default: false },
  groups: { type: Array, default: () => [] },
  friends: { type: Array, default: () => [] },
  invitations: { type: Array, default: () => [] },
  activeGroupId: { type: [Number, String], default: null },
  displayName: { type: String, default: '' },
  deletingGroupId: { type: [Number, String], default: null },
});
const emit = defineEmits([
  'update:modelValue',
  'add-friend',
  'new-group',
  'select-group',
  'view-members',
  'respond',
  'delete-group',
  'invite',
  'open-invite-panel',
]);

const open = computed({
  get: () => props.modelValue,
  set: (v) => emit('update:modelValue', v),
});

const inviteOpenGroupId = ref(null);
const existingInviteSelected = ref([]);

// 모달이 닫히면 인라인 초대 패널 상태도 초기화
watch(
  () => props.modelValue,
  (v) => {
    if (!v) {
      inviteOpenGroupId.value = null;
      existingInviteSelected.value = [];
    }
  },
);

function close() {
  emit('update:modelValue', false);
}

function toggleInvitePanel(groupId) {
  if (inviteOpenGroupId.value === groupId) {
    inviteOpenGroupId.value = null;
  } else {
    inviteOpenGroupId.value = groupId;
    existingInviteSelected.value = [];
    emit('open-invite-panel');
  }
}

function toggleExistingInvitee(username) {
  const idx = existingInviteSelected.value.indexOf(username);
  if (idx > -1) existingInviteSelected.value.splice(idx, 1);
  else existingInviteSelected.value.push(username);
}

function invite(groupId) {
  if (!existingInviteSelected.value.length) return;
  emit('invite', groupId, [...existingInviteSelected.value]);
  inviteOpenGroupId.value = null;
  existingInviteSelected.value = [];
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

.btn-mini:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.btn-mini.btn-danger {
  color: #b42318;
  border-color: rgba(180, 35, 24, 0.22);
  background: rgba(255, 245, 244, 0.9);
}

.btn-mini.btn-danger:hover:not(:disabled) {
  border-color: rgba(180, 35, 24, 0.42);
  background: #fff1f0;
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

.group-invite-panel {
  border: 1px solid rgba(232, 111, 134, 0.16);
  box-shadow: 0 8px 20px rgba(230, 126, 148, 0.07);
}

.group-invite-card {
  padding: 0.75rem;
  border-radius: 14px;
  background: rgba(255, 255, 255, 0.82);
  border: 1px solid rgba(255, 230, 234, 0.7);
  flex-wrap: wrap;
}

.group-invite-desc {
  flex: 1 1 100%;
  margin: 0;
  color: var(--text-secondary);
  font-size: 0.86rem;
  line-height: 1.45;
}

.group-invite-desc strong,
.group-invite-desc b {
  color: var(--text-primary);
}

.group-invite-card > span {
  display: none;
}

.group-manage-list {
  display: flex;
  flex-direction: column;
  gap: 0.55rem;
  margin-bottom: 1rem;
}

.group-manage-card {
  border: 1px solid rgba(0, 0, 0, 0.06);
  border-radius: 16px;
  padding: 0.78rem;
  background: rgba(255, 255, 255, 0.72);
  transition: border-color 0.2s ease, background 0.2s ease, box-shadow 0.2s ease;
}

.group-manage-card.active {
  border-color: rgba(232, 111, 134, 0.36);
  background: linear-gradient(135deg, rgba(255, 248, 250, 0.96), rgba(246, 243, 255, 0.82));
  box-shadow: 0 8px 20px rgba(230, 126, 148, 0.08);
}

.group-manage-row {
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.group-select-button {
  flex: 1;
  display: inline-flex;
  align-items: center;
  gap: 0.45rem;
  text-align: left;
  background: none;
  border: none;
  cursor: pointer;
  font-weight: 800;
  font-size: 0.95rem;
  color: inherit;
  min-width: 0;
}

.group-select-name {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.group-members-peek {
  flex: 0 0 auto;
  font-size: 0.85rem;
  opacity: 0.45;
}

.current-group-pill {
  background: rgba(232, 111, 134, 0.12);
  color: var(--accent-color);
  box-shadow: none;
  cursor: default;
}

.active-group-indicator {
  width: 1.45rem;
  height: 1.45rem;
  flex: 0 0 1.45rem;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border-radius: 999px;
  color: #fff;
  background: linear-gradient(135deg, #f08fa3, #c7a4e8);
  box-shadow: 0 5px 12px rgba(230, 126, 148, 0.2);
  font-size: 0.82rem;
  font-weight: 900;
}

.group-invite-inline-panel {
  margin-top: 0.65rem;
  border-top: 1px dashed rgba(232, 111, 134, 0.22);
  padding-top: 0.65rem;
}

.friend-invite-list {
  max-height: 150px;
  overflow-y: auto;
  border: 1px solid rgba(232, 111, 134, 0.14);
  border-radius: 14px;
  padding: 0.45rem;
  background: rgba(255, 255, 255, 0.76);
}

.friend-invite-list.compact {
  max-height: 126px;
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
