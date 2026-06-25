<template>
  <header class="app-header">
    <a href="/" class="logo">
      <svg class="logo-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
        <path d="M12 2a8 8 0 0 0-8 8c0 5.25 8 12 8 12s8-6.75 8-12a8 8 0 0 0-8-8z" />
        <circle cx="12" cy="10" r="3" />
      </svg>
      <span class="logo-text">DearPlace</span>
    </a>
    <div class="user-switch-bar">
      <a
        class="user-badge-mini mypage-link"
        v-if="auth.authenticated && auth.user"
        :href="'/' + auth.user.username"
        title="마이페이지"
        aria-label="마이페이지로 이동"
      >
        <span class="user-avatar-mini">
          <img v-if="auth.user.profile_image_url" :src="auth.user.profile_image_url" alt="프로필 사진" />
          <span v-else>👤</span>
        </span>
        <span class="mypage-copy">
          <span class="mypage-label">마이페이지</span>
          <span class="mypage-username">{{ auth.displayName }}</span>
        </span>
        <span class="header-tag points-pill">{{ auth.user.total_points }}p</span>
      </a>
      <a
        class="notification-link"
        v-if="auth.authenticated && groups.invitationCount > 0"
        href="/"
        title="그룹 초대 알림"
      >
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <path d="M4 6h16v12H4z" />
          <path d="m4 7 8 6 8-6" />
        </svg>
        <span class="notification-count">{{ groups.invitationCount }}</span>
      </a>
      <button class="btn-mini btn-secondary" v-if="auth.authenticated" @click="onLogout">로그아웃</button>
      <button v-else class="btn-mini btn-primary" @click="ui.openModal('login')">로그인</button>
    </div>
  </header>
</template>

<script setup>
import { useAuthStore } from '@/stores/auth';
import { useGroupsStore } from '@/stores/groups';
import { useUiStore } from '@/stores/ui';

const auth = useAuthStore();
const groups = useGroupsStore();
const ui = useUiStore();

async function onLogout() {
  await auth.logout();
  window.location.reload();
}
</script>
