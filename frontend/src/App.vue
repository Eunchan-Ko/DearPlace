<template>
  <RouterView />

  <!-- 전역 오버레이: 어느 페이지에서든 동일하게 동작 -->
  <LoginModal />
  <NicknameModal />
  <ConfirmModal />
  <Toast />
</template>

<script setup>
import { watch, onMounted } from 'vue';
import { RouterView } from 'vue-router';
import LoginModal from '@/components/auth/LoginModal.vue';
import NicknameModal from '@/components/auth/NicknameModal.vue';
import ConfirmModal from '@/components/common/ConfirmModal.vue';
import Toast from '@/components/common/Toast.vue';
import { useAuthStore } from '@/stores/auth';
import { useGroupsStore } from '@/stores/groups';
import { useUiStore } from '@/stores/ui';

const auth = useAuthStore();
const groups = useGroupsStore();
const ui = useUiStore();

// 앱 부팅 시 1회: 현재 사용자 + 초대 알림 로드. (모든 페이지 공통 상태)
onMounted(async () => {
  try {
    await auth.fetchCurrent();
    if (auth.authenticated) {
      groups.fetchInvitations();
      // ?login=1 진입 시 로그인 모달 자동 오픈 (기존 동작 호환)
    } else if (new URLSearchParams(window.location.search).get('login') === '1') {
      ui.openModal('login');
    }
  } catch (e) {
    console.error('초기 사용자 로드 실패:', e);
  }
});

// 닉네임 미설정 사용자는 닉네임 모달 자동 노출
watch(
  () => auth.needsNickname,
  (needs) => {
    if (auth.authenticated && needs) ui.openModal('nickname');
  },
  { immediate: true },
);
</script>
