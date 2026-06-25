import { defineStore } from 'pinia';
import { usersApi } from '@/api/users';

// 모든 페이지에서 공유하던 현재 사용자 / 활성 그룹 상태를 한 곳으로.
export const useAuthStore = defineStore('auth', {
  state: () => ({
    user: null,
    authenticated: false,
    activeGroup: null,
    solo: false,
    needsNickname: false,
    loaded: false,
  }),
  getters: {
    displayName: (s) =>
      s.user ? (s.user.display_name || s.user.nickname || s.user.username) : '',
  },
  actions: {
    async fetchCurrent() {
      const data = await usersApi.current();
      this.user = data.user;
      this.authenticated = !!data.authenticated;
      this.activeGroup = data.active_group;
      this.solo = !!data.solo;
      this.needsNickname = !!data.needs_nickname;
      this.loaded = true;
      return data;
    },
    async login(username, password) {
      await usersApi.login(username, password);
      return this.fetchCurrent();
    },
    async logout() {
      await usersApi.logout();
      this.user = null;
      this.authenticated = false;
      this.activeGroup = null;
      this.solo = false;
      this.needsNickname = false;
    },
    async setNickname(nickname) {
      const data = await usersApi.setNickname(nickname);
      this.user = data.user || this.user;
      this.needsNickname = false;
      await this.fetchCurrent();
      return data;
    },
  },
});
