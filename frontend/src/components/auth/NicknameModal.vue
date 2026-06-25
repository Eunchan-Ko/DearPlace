<template>
  <BaseModal :model-value="ui.modals.nickname" :close-on-overlay="false" max-width="420px">
    <h3 class="modal-title">닉네임 설정</h3>
    <p class="modal-desc">DearPlace에서 사용할 고유 닉네임을 입력해주세요.</p>
    <div class="input-group" style="margin-top: 1rem;">
      <label>닉네임</label>
      <input type="text" v-model="nickname" placeholder="닉네임을 입력하세요" @keyup.enter="save" />
    </div>
    <div v-if="error" style="color: #d32f2f; margin-top: 0.75rem; font-size: 0.95rem;">{{ error }}</div>
    <div class="modal-actions nickname-actions" style="margin-top: 1.5rem;">
      <button class="btn btn-primary" @click="save" :disabled="saving">
        {{ saving ? '저장 중...' : '저장하기' }}
      </button>
    </div>
  </BaseModal>
</template>

<script setup>
import { ref } from 'vue';
import BaseModal from '@/components/common/BaseModal.vue';
import { useAuthStore } from '@/stores/auth';
import { useUiStore } from '@/stores/ui';

const auth = useAuthStore();
const ui = useUiStore();
const nickname = ref('');
const error = ref('');
const saving = ref(false);

async function save() {
  error.value = '';
  const value = nickname.value.trim();
  if (!value) {
    error.value = '닉네임을 입력해주세요.';
    return;
  }
  saving.value = true;
  try {
    await auth.setNickname(value);
    ui.closeModal('nickname');
    nickname.value = '';
  } catch (e) {
    error.value = e.message || '닉네임 설정에 실패했습니다.';
  } finally {
    saving.value = false;
  }
}
</script>
