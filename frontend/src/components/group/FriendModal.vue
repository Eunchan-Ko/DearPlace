<template>
  <BaseModal v-model="open" max-width="460px" :close-on-overlay="true" @close="onClose">
    <h3 class="modal-title">친구 추가</h3>
    <p class="modal-desc">친구 닉네임을 검색해서 그룹에 초대할 친구를 먼저 추가하세요.</p>

    <div class="input-group friend-search-box">
      <label>친구 닉네임</label>
      <div class="friend-search-row">
        <input type="text" v-model="friendSearchQuery" placeholder="닉네임을 입력하세요" @keyup.enter="searchFriendsForAdd">
        <button class="btn-mini btn-primary" @click="searchFriendsForAdd" :disabled="friendSearchLoading || !friendSearchQuery.trim()">검색</button>
      </div>
    </div>

    <p v-if="friendAddMessage" class="friend-add-message">{{ friendAddMessage }}</p>

    <div class="friend-search-results" v-if="friendSearchResults.length">
      <div class="friend-search-result" v-for="result in friendSearchResults" :key="result.user.id">
        <div class="friend-result-copy">
          <strong>{{ result.user.display_name || result.user.nickname || result.user.username }}</strong>
          <span>@{{ result.user.username }}</span>
        </div>
        <button class="btn-mini"
                :class="result.is_friend ? 'btn-secondary' : 'btn-primary'"
                :disabled="result.is_friend || friendAddingUsername === result.user.username"
                @click="addFriendFromSearch(result)">
          {{ result.is_friend ? '추가됨' : '친구 추가' }}
        </button>
      </div>
    </div>
    <p v-else-if="friendSearchPerformed && !friendSearchLoading" class="friend-empty-text">검색 결과가 없습니다.</p>

    <div class="modal-actions">
      <button class="btn btn-secondary" @click="close">닫기</button>
      <button class="btn btn-primary" @click="close">완료</button>
    </div>
  </BaseModal>
</template>

<script setup>
import { ref, computed, watch } from 'vue';
import BaseModal from '@/components/common/BaseModal.vue';
import { usersApi, friendsApi } from '@/api/users';

const props = defineProps({
  modelValue: { type: Boolean, default: false },
});
const emit = defineEmits(['update:modelValue', 'closed']);

const open = computed({
  get: () => props.modelValue,
  set: (v) => emit('update:modelValue', v),
});

const friendSearchQuery = ref('');
const friendSearchResults = ref([]);
const friendSearchPerformed = ref(false);
const friendSearchLoading = ref(false);
const friendAddMessage = ref('');
const friendAddingUsername = ref('');

// 모달이 열릴 때 검색 상태 초기화
watch(
  () => props.modelValue,
  (v) => {
    if (v) {
      friendSearchQuery.value = '';
      friendSearchResults.value = [];
      friendSearchPerformed.value = false;
      friendAddMessage.value = '';
    }
  },
);

function close() {
  emit('update:modelValue', false);
}

// BaseModal overlay close 및 버튼 close 모두 부모에 알린다
function onClose() {
  emit('closed');
}

async function searchFriendsForAdd() {
  const query = friendSearchQuery.value.trim();
  if (!query) return;
  friendSearchLoading.value = true;
  friendAddMessage.value = '';
  try {
    const data = await usersApi.search(query);
    friendSearchResults.value = data;
    friendSearchPerformed.value = true;
  } catch (err) {
    friendAddMessage.value = err.message || '친구 검색에 실패했습니다.';
    friendSearchResults.value = [];
    friendSearchPerformed.value = true;
  } finally {
    friendSearchLoading.value = false;
  }
}

async function addFriendFromSearch(result) {
  if (!result || result.is_friend) return;
  const nickname = result.user.nickname || result.user.display_name || result.user.username;
  friendAddingUsername.value = result.user.username;
  friendAddMessage.value = '';
  try {
    const data = await friendsApi.add(nickname);
    result.is_friend = true;
    result.relationship = { state: 'friend' };
    friendAddMessage.value = data.message || '친구로 추가했습니다.';
    emit('closed', { silent: true });
  } catch (err) {
    friendAddMessage.value = err.message || '친구 추가에 실패했습니다.';
  } finally {
    friendAddingUsername.value = '';
  }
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

.friend-search-box {
  margin-top: 1rem;
}

.friend-search-row {
  display: flex;
  gap: 0.5rem;
  align-items: stretch;
}

.friend-search-row input {
  flex: 1;
  min-width: 0;
}

.friend-search-row .btn-mini {
  flex: 0 0 auto;
  min-width: 4.5rem;
}

.friend-add-message {
  margin: 0.8rem 0 0;
  color: var(--accent-color);
  font-size: 0.9rem;
  font-weight: 700;
}

.friend-search-results {
  display: flex;
  flex-direction: column;
  gap: 0.55rem;
  margin-top: 1rem;
  max-height: 220px;
  overflow-y: auto;
}

.friend-search-result {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  padding: 0.7rem 0.75rem;
  border: 1px solid rgba(232, 111, 134, 0.14);
  border-radius: 14px;
  background: rgba(255, 255, 255, 0.78);
}

.friend-result-copy {
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 0.15rem;
}

.friend-result-copy strong,
.friend-result-copy span {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.friend-result-copy strong {
  color: var(--text-primary);
  font-size: 0.95rem;
}

.friend-result-copy span {
  color: var(--text-secondary);
  font-size: 0.78rem;
}

.friend-empty-text {
  margin: 1rem 0 0;
  color: var(--text-secondary);
  font-size: 0.9rem;
}

@media (max-width: 768px) {
  .friend-search-row {
    flex-direction: column;
  }
}
</style>
