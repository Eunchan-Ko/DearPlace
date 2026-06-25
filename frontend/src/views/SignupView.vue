<template>
  <main class="app-container">
    <header class="app-header">
      <a href="/" class="logo">
        <svg class="logo-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <path d="M12 2a8 8 0 0 0-8 8c0 5.25 8 12 8 12s8-6.75 8-12a8 8 0 0 0-8-8z" />
          <circle cx="12" cy="10" r="3" />
        </svg>
        <span class="logo-text">DearPlace</span>
      </a>
      <a class="btn-mini btn-secondary" href="/">홈으로</a>
    </header>

    <section class="auth-page">
      <div class="auth-copy">
        <span class="header-tag">Course Planner</span>
        <h1>새 계정 만들기</h1>
        <p>장소를 찜하고, 사용자 취향을 반영한 맞춤 코스를 생성해 보세요.</p>
      </div>

      <div class="card signup-card fade-in">
        <h2>회원가입</h2>
        <p class="signup-desc">아이디와 비밀번호를 입력해 DearPlace를 시작하세요.</p>

        <div class="input-group">
          <label>아이디</label>
          <div class="inline-field">
            <input type="text" v-model="username" placeholder="아이디를 입력하세요" />
            <button class="btn btn-secondary" @click="checkUsername" :disabled="checkingUsername">중복확인</button>
          </div>
          <div v-if="usernameMessage" :class="usernameChecked ? 'form-message success' : 'form-message error'">{{ usernameMessage }}</div>
        </div>

        <div class="input-group">
          <label>닉네임</label>
          <div class="inline-field">
            <input type="text" v-model="nickname" placeholder="화면에 표시될 닉네임을 입력하세요" />
            <button class="btn btn-secondary" @click="checkNickname" :disabled="checkingNickname">중복확인</button>
          </div>
          <div v-if="nicknameMessage" :class="nicknameChecked ? 'form-message success' : 'form-message error'">{{ nicknameMessage }}</div>
        </div>

        <div class="name-row">
          <div class="input-group">
            <label>성</label>
            <input type="text" v-model="lastName" placeholder="성" />
          </div>
          <div class="input-group">
            <label>이름</label>
            <input type="text" v-model="firstName" placeholder="이름" />
          </div>
        </div>

        <div class="input-group">
          <label>이메일 (선택)</label>
          <input type="email" v-model="email" placeholder="이메일을 입력하세요" />
        </div>

        <div class="input-group">
          <label>상태 메시지 (선택)</label>
          <input type="text" v-model="statusMessage" placeholder="예: 여행을 좋아하는 사용자" />
        </div>

        <div class="input-group">
          <label>비밀번호</label>
          <input type="password" v-model="password" placeholder="비밀번호를 입력하세요" />
        </div>

        <div class="input-group">
          <label>비밀번호 확인</label>
          <input type="password" v-model="passwordConfirm" placeholder="비밀번호를 다시 입력하세요" />
        </div>

        <div v-if="error" class="form-message error">{{ error }}</div>

        <button class="btn btn-primary btn-block" @click="signup">회원가입</button>

        <div class="auth-switch">
          이미 계정이 있으신가요?
          <button @click="goLogin">로그인</button>
        </div>
      </div>
    </section>

    <AppFooter />
  </main>
</template>

<script setup>
import { ref, watch } from 'vue';
import AppFooter from '@/components/layout/AppFooter.vue';
import { usersApi } from '@/api/users';

const username = ref('');
const nickname = ref('');
const lastName = ref('');
const firstName = ref('');
const email = ref('');
const statusMessage = ref('');
const password = ref('');
const passwordConfirm = ref('');

const error = ref('');
const usernameChecked = ref(false);
const nicknameChecked = ref(false);
const checkingUsername = ref(false);
const checkingNickname = ref(false);
const usernameMessage = ref('');
const nicknameMessage = ref('');

// 입력이 바뀌면 중복확인 결과를 무효화 (기존 동작 유지)
watch(username, () => { usernameChecked.value = false; usernameMessage.value = ''; });
watch(nickname, () => { nicknameChecked.value = false; nicknameMessage.value = ''; });

async function checkUsername() {
  error.value = '';
  usernameChecked.value = false;
  usernameMessage.value = '';
  const value = username.value.trim();
  if (!value) {
    usernameMessage.value = '아이디를 입력해주세요.';
    return;
  }
  checkingUsername.value = true;
  try {
    const data = await usersApi.checkUsername(value);
    usernameChecked.value = data.available;
    usernameMessage.value = data.message;
  } catch (e) {
    usernameChecked.value = false;
    usernameMessage.value = e.message || '중복확인에 실패했습니다.';
  } finally {
    checkingUsername.value = false;
  }
}

async function checkNickname() {
  error.value = '';
  nicknameChecked.value = false;
  nicknameMessage.value = '';
  const value = nickname.value.trim();
  if (!value) {
    nicknameMessage.value = '닉네임을 입력해주세요.';
    return;
  }
  checkingNickname.value = true;
  try {
    const data = await usersApi.checkNickname(value);
    nicknameChecked.value = data.available;
    nicknameMessage.value = data.message;
  } catch (e) {
    nicknameChecked.value = false;
    nicknameMessage.value = e.message || '닉네임 중복확인에 실패했습니다.';
  } finally {
    checkingNickname.value = false;
  }
}

async function signup() {
  error.value = '';
  if (!username.value || !nickname.value || !password.value || !passwordConfirm.value) {
    error.value = '아이디, 닉네임, 비밀번호, 비밀번호 확인이 모두 필요합니다.';
    return;
  }
  if (!usernameChecked.value) {
    error.value = '아이디 중복확인을 진행해주세요.';
    return;
  }
  if (!nicknameChecked.value) {
    error.value = '닉네임 중복확인을 진행해주세요.';
    return;
  }
  if (password.value !== passwordConfirm.value) {
    error.value = '비밀번호가 일치하지 않습니다.';
    return;
  }
  try {
    await usersApi.signup({
      username: username.value,
      nickname: nickname.value,
      password: password.value,
      password_confirm: passwordConfirm.value,
      email: email.value,
      status: statusMessage.value,
      last_name: lastName.value,
      first_name: firstName.value,
    });
    window.location.href = '/';
  } catch (e) {
    error.value = e.message || '회원가입에 실패했습니다.';
  }
}

function goLogin() {
  window.location.href = '/?login=1';
}
</script>

<style scoped>
.auth-page {
  display: grid;
  grid-template-columns: minmax(0, 0.9fr) minmax(360px, 1fr);
  gap: 2rem;
  align-items: center;
  width: 100%;
  max-width: 980px;
  margin: 0 auto;
}
.auth-copy h1 {
  margin-top: 1rem;
  font-size: 2.4rem;
  line-height: 1.2;
  color: var(--text-primary);
}
.auth-copy p {
  margin-top: 1rem;
  color: var(--text-secondary);
  line-height: 1.6;
  font-size: 1rem;
}
.signup-card {
  padding: 2rem;
}
.signup-card h2 {
  font-size: 1.7rem;
  margin-bottom: 0.5rem;
}
.signup-desc {
  color: var(--text-secondary);
  margin-bottom: 1.5rem;
  line-height: 1.5;
}
.input-group {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
  margin-bottom: 1rem;
}
.input-group label {
  font-weight: 700;
  color: var(--text-primary);
  font-size: 0.95rem;
}
.input-group input {
  width: 100%;
  padding: 0.95rem 1rem;
  border-radius: var(--border-radius-md);
  border: 1px solid rgba(0, 0, 0, 0.08);
  background: rgba(255, 255, 255, 0.82);
  font-family: inherit;
  font-size: 0.95rem;
  outline: none;
  transition: all 0.2s ease;
}
.input-group input:focus {
  border-color: var(--accent-color);
  box-shadow: 0 0 0 4px rgba(74, 154, 205, 0.12);
  background: #fff;
}
.inline-field {
  display: grid;
  grid-template-columns: 1fr auto;
  gap: 0.5rem;
}
.inline-field .btn {
  padding: 0.85rem 1rem;
  font-size: 0.9rem;
  white-space: nowrap;
}
.name-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 0.75rem;
}
.form-message {
  font-size: 0.88rem;
  font-weight: 700;
}
.form-message.success {
  color: #2f855a;
}
.form-message.error {
  color: #d32f2f;
}
.auth-switch {
  text-align: center;
  color: var(--text-secondary);
  margin-top: 1rem;
  font-size: 0.92rem;
}
.auth-switch button {
  background: none;
  border: none;
  color: var(--accent-color);
  font-weight: 800;
  cursor: pointer;
  font-family: inherit;
}
@media (max-width: 820px) {
  .auth-page {
    grid-template-columns: 1fr;
  }
  .auth-copy {
    text-align: center;
  }
}
@media (max-width: 520px) {
  .name-row,
  .inline-field {
    grid-template-columns: 1fr;
  }
  .auth-copy h1 {
    font-size: 2rem;
  }
}
</style>
