<template>
  <BaseModal v-model="open" max-width="420px">
    <h3 class="modal-title">로그인</h3>
    <p class="modal-desc">사용자 이름과 비밀번호로 DearPlace에 로그인하세요.</p>
    <div class="input-group" style="margin-top: 1rem;">
      <label>아이디</label>
      <input type="text" v-model="username" placeholder="아이디를 입력하세요" @keyup.enter="submit" />
    </div>
    <div class="input-group" style="margin-top: 0.75rem;">
      <label>비밀번호</label>
      <input type="password" v-model="password" placeholder="비밀번호를 입력하세요" @keyup.enter="submit" />
    </div>
    <div v-if="error" style="color: #d32f2f; margin-top: 0.75rem; font-size: 0.95rem;">{{ error }}</div>
    <div class="modal-actions" style="margin-top: 1.5rem; justify-content: flex-end;">
      <button class="btn btn-secondary" @click="close">취소</button>
      <button class="btn btn-primary" @click="submit" :disabled="loading">
        {{ loading ? '로그인 중...' : '로그인' }}
      </button>
    </div>

    <div style="display: flex; align-items: center; gap: 1rem; margin-top: 1.5rem; opacity: 0.5;">
      <div style="flex: 1; height: 1px; background: #ddd;"></div>
      <span style="font-size: 0.85rem; color: var(--text-secondary);">또는</span>
      <div style="flex: 1; height: 1px; background: #ddd;"></div>
    </div>

    <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 0.75rem; margin-top: 1rem;">
      <button class="social-btn" @click="socialLogin('google')" title="구글로 로그인">
        <svg viewBox="0 0 24 24" style="width: 1.2rem; height: 1.2rem;" fill="currentColor"><path d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z" fill="#4285F4"/><path d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z" fill="#34A853"/><path d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l2.85-2.22.81-.62z" fill="#FBBC05"/><path d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z" fill="#EA4335"/></svg>
        Google
      </button>
      <button class="social-btn" @click="socialLogin('kakao')" title="카카오로 로그인">
        <svg viewBox="0 0 24 24" style="width: 1.2rem; height: 1.2rem;" fill="currentColor"><path d="M12 2C6.48 2 2 5.58 2 10c0 2.54 1.27 4.84 3.25 6.36L4 20l5.5-3.15C11 17.5 11.5 17.5 12 17.5c5.52 0 10-3.58 10-8s-4.48-8-10-8z" fill="#FFE812"/><text x="12" y="12" text-anchor="middle" dy=".3em" fill="#000" font-size="8" font-weight="bold">카</text></svg>
        Kakao
      </button>
    </div>

    <div style="text-align: center; margin-top: 1rem; font-size: 0.9rem; color: var(--text-secondary);">
      계정이 없으신가요?
      <a href="/signup/" style="color: var(--primary-color); font-weight: 700; text-decoration: none;">회원가입</a>
    </div>
  </BaseModal>
</template>

<script setup>
import { ref, computed } from 'vue';
import BaseModal from '@/components/common/BaseModal.vue';
import { useAuthStore } from '@/stores/auth';
import { useUiStore } from '@/stores/ui';
import { socialLoginUrl } from '@/api/users';

const auth = useAuthStore();
const ui = useUiStore();

const open = computed({
  get: () => ui.modals.login,
  set: (v) => (v ? ui.openModal('login') : ui.closeModal('login')),
});

const username = ref('');
const password = ref('');
const error = ref('');
const loading = ref(false);

function close() {
  ui.closeModal('login');
}

async function submit() {
  error.value = '';
  if (!username.value || !password.value) {
    error.value = '아이디와 비밀번호를 입력해주세요.';
    return;
  }
  loading.value = true;
  try {
    await auth.login(username.value, password.value);
    ui.closeModal('login');
    window.location.reload();
  } catch (e) {
    error.value = e.message || '로그인에 실패했습니다.';
  } finally {
    loading.value = false;
  }
}

function socialLogin(provider) {
  window.location.href = socialLoginUrl(provider);
}
</script>

<style scoped>
.social-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 0.5rem;
  padding: 1rem;
  border: 1px solid #ddd;
  border-radius: 12px;
  background: white;
  cursor: pointer;
  font-weight: 600;
  transition: all 0.3s ease;
  font-size: 0.9rem;
  font-family: inherit;
}
.social-btn:hover {
  border-color: var(--text-muted);
  background: #fffaf6;
}
</style>
