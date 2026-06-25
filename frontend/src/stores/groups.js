import { defineStore } from 'pinia';
import { groupsApi } from '@/api/groups';

export const useGroupsStore = defineStore('groups', {
  state: () => ({
    invitations: [],
    groups: [],
  }),
  getters: {
    invitationCount: (s) => s.invitations.length,
  },
  actions: {
    async fetchInvitations() {
      try {
        const data = await groupsApi.invitations();
        this.invitations = data.invitations || [];
      } catch {
        this.invitations = [];
      }
    },
    async fetchGroups() {
      try {
        const data = await groupsApi.list();
        this.groups = Array.isArray(data) ? data : (data.groups || []);
      } catch {
        this.groups = [];
      }
    },
  },
});
