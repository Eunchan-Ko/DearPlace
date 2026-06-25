import { api } from './client';

export const groupsApi = {
  list: () => api.get('/groups/'),
  create: (payload) => api.post('/groups/', payload),
  switch: (groupId) => api.post('/groups/switch/', { group_id: groupId }),
  solo: () => api.post('/groups/solo/'),
  invitations: () => api.get('/groups/invitations/'),
  respondInvitation: (membershipId, action) =>
    api.post(`/groups/invitations/${membershipId}/respond/`, { action }),
  remove: (groupId) => api.delete(`/groups/${groupId}/`),
  members: (groupId) => api.get(`/groups/${groupId}/members/`),
  invite: (groupId, payload) => api.post(`/groups/${groupId}/invite/`, payload),
};
