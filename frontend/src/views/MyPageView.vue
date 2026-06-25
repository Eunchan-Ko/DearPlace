<template>
  <div class="mypage-wrap">
    <a href="/" class="mypage-back">← DearPlace 홈으로</a>

    <!-- Profile -->
    <div class="profile-card">
      <div class="profile-avatar-wrap">
        <div class="profile-avatar">
          <img v-if="profile.profile_image_url" :src="profile.profile_image_url" alt="프로필 사진" />
          <span v-else>👤</span>
        </div>
        <input
          v-if="isOwner"
          ref="profileImageInput"
          class="profile-image-input"
          type="file"
          accept="image/png,image/jpeg,image/gif,image/webp"
          @change="uploadProfileImage"
        />
      </div>
      <div class="profile-info">
        <div class="profile-name">{{ profile.display_name || profile.nickname || profile.username }}</div>
        <div class="profile-status">{{ profile.status || '상태 메시지가 없습니다.' }}</div>
        <div class="profile-meta">
          <span>⭐ {{ profile.total_points }}p</span>
          <span v-if="sharesGroup">👥 같은 그룹 구성원</span>
        </div>
        <div class="nickname-edit-panel" v-if="isOwner">
          <div v-if="!nicknameEditMode && !statusEditMode" class="profile-edit-actions">
            <button class="btn-mini btn-secondary" @click="$refs.profileImageInput.click()" :disabled="profileImageSaving">
              {{ profileImageSaving ? '업로드 중...' : '사진 변경' }}
            </button>
            <button class="btn-mini btn-secondary" @click="startNicknameEdit">닉네임 변경</button>
            <button class="btn-mini btn-secondary" @click="startStatusEdit">상태 메시지 변경</button>
          </div>
          <div v-if="nicknameEditMode">
            <div class="nickname-edit-row">
              <input
                type="text"
                v-model="nicknameDraft"
                placeholder="새 닉네임을 입력하세요"
                @keyup.enter="nicknameChecked ? saveNickname() : checkNicknameAvailability()"
              />
              <button class="btn-mini btn-secondary" @click="checkNicknameAvailability" :disabled="checkingNickname || nicknameSaving || !nicknameDraft.trim()">{{ checkingNickname ? '확인 중...' : '중복확인' }}</button>
              <button class="btn-mini btn-primary" @click="saveNickname" :disabled="nicknameSaving || !nicknameDraft.trim() || !nicknameChecked">저장</button>
              <button class="btn-mini btn-secondary" @click="cancelNicknameEdit" :disabled="nicknameSaving || checkingNickname">취소</button>
            </div>
            <div v-if="nicknameMessage" class="nickname-edit-message" :class="nicknameChecked ? 'success' : 'error'">{{ nicknameMessage }}</div>
          </div>
          <div v-if="statusEditMode">
            <div class="nickname-edit-row">
              <input type="text" v-model="statusDraft" maxlength="100" placeholder="상태 메시지를 입력하세요 (최대 100자)" @keyup.enter="saveStatus" />
              <button class="btn-mini btn-primary" @click="saveStatus" :disabled="statusSaving">{{ statusSaving ? '저장 중...' : '저장' }}</button>
              <button class="btn-mini btn-secondary" @click="cancelStatusEdit" :disabled="statusSaving">취소</button>
            </div>
          </div>
        </div>
      </div>
      <div class="profile-actions">
        <template v-if="relationship.state === 'none'">
          <button class="btn btn-primary" @click="addFriend(profile.nickname)" :disabled="busy">친구 추가</button>
        </template>
        <template v-else-if="relationship.state === 'friend'">
          <button class="btn btn-secondary" @click="removeFriend(profile.nickname)" :disabled="busy">친구 삭제</button>
        </template>
        <template v-else-if="relationship.state === 'anonymous'">
          <a class="btn btn-primary" href="/">로그인하고 친구 추가</a>
        </template>
      </div>
    </div>

    <!-- 본인 페이지: 친구 검색 / 친구 관리 -->
    <div class="section" v-if="isOwner">
      <div class="section-title">🧑‍🤝‍🧑 친구 관리</div>
      <p style="font-size:0.85rem;color:var(--text-secondary);margin:-0.5rem 0 1rem;">친구는 그룹에 초대할 때 사용됩니다. 친구의 좋아요 장소는 같은 그룹에 함께 참여해야 볼 수 있어요.</p>

      <div style="margin-bottom: 1.25rem;">
        <p style="font-size:0.85rem;color:var(--text-secondary);margin-bottom:0.5rem;">닉네임으로 친구 검색</p>
        <div style="display:flex; gap:0.5rem;">
          <input
            type="text"
            v-model="searchQuery"
            @input="onSearchInput"
            @keyup.enter="searchUsers"
            placeholder="닉네임을 입력하세요"
            class="input"
            style="flex:1; padding:0.6rem 0.9rem; border:1px solid #ddd; border-radius:10px;"
          />
          <button class="btn btn-primary" @click="searchUsers" :disabled="busy">검색</button>
        </div>

        <div style="margin-top:0.75rem;" v-if="searchPerformed">
          <div v-if="searchResults.length">
            <div class="conn-row" v-for="r in searchResults" :key="'srch' + r.user.id">
              <span class="uname conn-identity">
                <a :href="'/' + r.user.username">{{ r.user.display_name || r.user.nickname || r.user.username }}</a>
                <small class="conn-handle">@{{ r.user.username }}</small>
              </span>
              <span class="spacer">
                <button v-if="!r.is_friend" class="btn-mini btn-primary" @click="addFriend(r.user.nickname)" :disabled="busy">친구 추가</button>
                <template v-else>
                  <span style="font-size:0.8rem;color:var(--primary-color);">친구</span>
                  <button class="btn-mini btn-secondary" @click="removeFriend(r.user.nickname)" :disabled="busy">삭제</button>
                </template>
              </span>
            </div>
          </div>
          <div class="empty" v-else>검색 결과가 없습니다.</div>
        </div>
      </div>

      <div>
        <p style="font-size:0.85rem;color:var(--text-secondary);margin-bottom:0.5rem;">내 친구 ({{ myFriends.length }}명)</p>
        <div v-if="myFriends.length">
          <div class="conn-row" v-for="u in myFriends" :key="'fr' + u.id">
            <span class="uname"><a :href="'/' + u.username">{{ u.display_name || u.nickname || u.username }}</a></span>
            <span class="spacer">
              <button class="btn-mini btn-secondary" @click="removeFriend(u.nickname)" :disabled="busy">삭제</button>
            </span>
          </div>
        </div>
        <div class="empty" v-else>아직 추가한 친구가 없습니다.</div>
      </div>
    </div>

    <!-- 좋아요한 장소 / 코스 탭 -->
    <div class="section" v-if="isOwner">
      <div class="profile-tabs">
        <button class="profile-tab" :class="{ active: activeTab === 'places' }" @click="activeTab = 'places'">좋아요 장소</button>
        <button class="profile-tab" :class="{ active: activeTab === 'courses' }" @click="activeTab = 'courses'">내가 저장한 코스</button>
      </div>
    </div>

    <div class="section" v-if="!isOwner || activeTab === 'places'">
      <div class="section-title">❤️ 좋아요한 장소</div>
      <div v-if="!canViewHearts" class="empty">같은 그룹에 함께 참여한 구성원만 좋아요한 장소를 볼 수 있습니다.</div>
      <div v-else-if="likedPlaces.length" class="place-grid">
        <div class="place-card" v-for="p in likedPlaces" :key="p.id">
          <button v-if="isOwner" class="card-del" title="내 목록에서 삭제" @click.stop="deleteLikedPlace(p)">✕</button>
          <h4>{{ p.name }}</h4>
          <div class="addr">{{ p.address }}</div>
          <div class="rating" v-if="p.rating_avg !== null && p.rating_avg !== undefined">⭐ {{ Number(p.rating_avg).toFixed(1) }}</div>
          <div class="rating" v-else style="color:var(--text-secondary);">평점 정보 없음</div>
        </div>
      </div>
      <div v-else class="empty">아직 좋아요한 장소가 없습니다.</div>
    </div>

    <div class="section" v-if="isOwner && activeTab === 'courses'">
      <div>
        <div class="section-title">내 코스</div>
        <div class="course-subtabs">
          <button class="course-subtab" :class="{ active: courseTab === 'liked' }" @click="courseTab = 'liked'">내가 좋아요한 코스</button>
          <button class="course-subtab" :class="{ active: courseTab === 'created' }" @click="courseTab = 'created'">내가 직접 만든 코스</button>
        </div>
        <div v-if="displayedCourses.length" class="place-grid">
          <div class="place-card course-card" v-for="c in displayedCourses" :key="courseTab + '-' + c.id" @click="openDisplayedCourse(c.id)">
            <button class="card-del" :title="courseTab === 'created' ? '내 코스에서 삭제' : '저장 목록에서 삭제'" @click.stop="deleteCourse(c)">✕</button>
            <h4>{{ c.llm_title }}</h4>
            <div class="addr">{{ c.llm_description }}</div>
            <div class="course-meta">
              <span>{{ c.details ? c.details.length : 0 }}곳</span>
              <span>{{ c.is_public ? '공개' : '비공개' }}</span>
            </div>
          </div>
        </div>
        <div v-else class="empty">아직 저장한 코스가 없습니다.</div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch } from 'vue';
import { useRoute } from 'vue-router';
import { usersApi, friendsApi } from '@/api/users';
import { coursesApi } from '@/api/courses';
import { placesApi } from '@/api/places';
import { useAuthStore } from '@/stores/auth';
import { useUiStore } from '@/stores/ui';

const route = useRoute();
const auth = useAuthStore();
const ui = useUiStore();

const profileUsername = ref(route.params.username);

const profile = ref({ username: route.params.username, status: '', total_points: 0 });
const relationship = ref({ state: 'anonymous' });
const canViewHearts = ref(false);
const sharesGroup = ref(false);

const likedPlaces = ref([]);
const likedCourses = ref([]);
const createdCourses = ref([]);
const activeTab = ref('places');
const courseTab = ref('liked');

const myFriends = ref([]);

const searchQuery = ref('');
const searchResults = ref([]);
const searchPerformed = ref(false);

const busy = ref(false);
const profileImageInput = ref(null);

const nicknameEditMode = ref(false);
const nicknameDraft = ref('');
const nicknameChecked = ref(false);
const nicknameMessage = ref('');
const checkingNickname = ref(false);
const nicknameSaving = ref(false);

const statusEditMode = ref(false);
const statusDraft = ref('');
const statusSaving = ref(false);

const profileImageSaving = ref(false);

const isOwner = computed(() => relationship.value.state === 'self');
const displayedCourses = computed(() =>
  courseTab.value === 'created' ? createdCourses.value : likedCourses.value,
);

watch(nicknameDraft, () => {
  nicknameChecked.value = false;
  nicknameMessage.value = '';
});

// 프로필 간 client-side 이동 시 재초기화 (대부분 full-load지만 안전망)
watch(() => route.params.username, (u) => {
  if (!u) return;
  profileUsername.value = u;
  init();
});

init();

async function init() {
  if (!auth.loaded) {
    try { await auth.fetchCurrent(); } catch { /* noop */ }
  }
  await fetchProfile();
  if (canViewHearts.value) fetchLikedPlaces();
  if (relationship.value.state === 'self') {
    fetchCourseLists();
    fetchFriends();
  }
}

async function fetchProfile() {
  try {
    const data = await usersApi.profile(profileUsername.value);
    profile.value = data.user;
    relationship.value = data.relationship;
    canViewHearts.value = data.can_view_hearts;
    sharesGroup.value = data.shares_group;
  } catch (e) {
    console.error('프로필 조회 실패', e);
  }
}

async function fetchLikedPlaces() {
  try {
    likedPlaces.value = await usersApi.likedPlaces(profileUsername.value);
  } catch (e) {
    console.error('좋아요 장소 조회 실패', e);
  }
}

async function fetchCourseLists() {
  try {
    const [saved, created] = await Promise.all([coursesApi.saved(), coursesApi.created()]);
    likedCourses.value = saved || [];
    createdCourses.value = created || [];
  } catch (e) {
    console.error('코스 조회 실패', e);
  }
}

async function fetchFriends() {
  try {
    const data = await friendsApi.list();
    myFriends.value = data.friends || [];
  } catch (e) {
    console.error('친구 목록 조회 실패', e);
  }
}

async function refresh() {
  await fetchProfile();
  if (relationship.value.state === 'self') {
    fetchFriends();
    fetchCourseLists();
  }
  if (canViewHearts.value) fetchLikedPlaces();
  if (searchPerformed.value && searchQuery.value.trim()) searchUsers();
}

function startNicknameEdit() {
  nicknameDraft.value = profile.value.nickname || profile.value.display_name || '';
  nicknameChecked.value = false;
  nicknameMessage.value = '';
  nicknameEditMode.value = true;
}

function cancelNicknameEdit() {
  nicknameEditMode.value = false;
  nicknameDraft.value = '';
  nicknameChecked.value = false;
  nicknameMessage.value = '';
  checkingNickname.value = false;
}

async function checkNicknameAvailability() {
  const nickname = nicknameDraft.value.trim();
  if (!nickname) {
    nicknameChecked.value = false;
    nicknameMessage.value = '닉네임을 입력해주세요.';
    return;
  }
  const currentNickname = (profile.value.nickname || profile.value.display_name || '').trim();
  if (nickname.toLowerCase() === currentNickname.toLowerCase()) {
    nicknameChecked.value = true;
    nicknameMessage.value = '현재 사용 중인 닉네임입니다.';
    return;
  }
  checkingNickname.value = true;
  nicknameChecked.value = false;
  nicknameMessage.value = '';
  try {
    const data = await usersApi.checkNickname(nickname);
    nicknameChecked.value = data.available;
    nicknameMessage.value = data.message;
  } catch (e) {
    nicknameChecked.value = false;
    nicknameMessage.value = e.message || '닉네임 중복확인에 실패했습니다.';
  } finally {
    checkingNickname.value = false;
  }
}

async function saveNickname() {
  const nickname = nicknameDraft.value.trim();
  if (!nickname) {
    nicknameMessage.value = '닉네임을 입력해주세요.';
    return;
  }
  if (!nicknameChecked.value) {
    nicknameMessage.value = '닉네임 중복확인을 먼저 진행해주세요.';
    return;
  }
  nicknameSaving.value = true;
  nicknameMessage.value = '';
  try {
    const data = await usersApi.setNickname(nickname);
    profile.value = data.user;
    auth.user = data.user;
    nicknameEditMode.value = false;
    nicknameDraft.value = '';
    nicknameChecked.value = false;
    nicknameMessage.value = '';
    ui.showToast('닉네임이 변경되었습니다.');
  } catch (e) {
    nicknameChecked.value = false;
    nicknameMessage.value = e.message;
  } finally {
    nicknameSaving.value = false;
  }
}

function startStatusEdit() {
  statusDraft.value = profile.value.status || '';
  statusEditMode.value = true;
}

function cancelStatusEdit() {
  statusEditMode.value = false;
  statusDraft.value = '';
}

async function saveStatus() {
  if (statusSaving.value) return;
  statusSaving.value = true;
  try {
    const data = await usersApi.setStatus(statusDraft.value.trim());
    profile.value = data.user;
    auth.user = data.user;
    statusEditMode.value = false;
    statusDraft.value = '';
    ui.showToast(data.message || '상태 메시지가 변경되었습니다.');
  } catch (e) {
    ui.showToast(e.message);
  } finally {
    statusSaving.value = false;
  }
}

async function uploadProfileImage(event) {
  const file = event.target.files && event.target.files[0];
  if (!file) return;
  const formData = new FormData();
  formData.append('profile_image', file);
  profileImageSaving.value = true;
  try {
    const data = await usersApi.setProfileImage(formData);
    profile.value = data.user;
    auth.user = data.user;
    ui.showToast(data.message || '프로필 사진이 변경되었습니다.');
  } catch (e) {
    ui.showToast(e.message);
  } finally {
    profileImageSaving.value = false;
    event.target.value = '';
  }
}

function onSearchInput() {
  if (!searchQuery.value.trim()) {
    searchResults.value = [];
    searchPerformed.value = false;
  }
}

async function searchUsers() {
  const q = searchQuery.value.trim();
  if (!q) {
    searchResults.value = [];
    searchPerformed.value = false;
    return;
  }
  try {
    searchResults.value = await usersApi.search(q);
    searchPerformed.value = true;
  } catch (e) {
    console.error('유저 검색 실패', e);
  }
}

async function addFriend(nickname) {
  if (!auth.authenticated) {
    ui.openModal('login');
    return;
  }
  busy.value = true;
  try {
    const data = await friendsApi.add(nickname);
    ui.showToast(data.message);
    await refresh();
  } catch (e) {
    ui.showToast(e.message);
  } finally {
    busy.value = false;
  }
}

async function removeFriend(nickname) {
  busy.value = true;
  try {
    const data = await friendsApi.remove(nickname);
    ui.showToast(data.message);
    await refresh();
  } catch (e) {
    ui.showToast(e.message);
  } finally {
    busy.value = false;
  }
}

function openDisplayedCourse(courseId) {
  const q = courseTab.value === 'created' ? 'edit' : 'view';
  window.location.href = `/courses/${courseId}/?${q}=1`;
}

async function deleteLikedPlace(p) {
  const ok = await ui.confirm({
    title: '좋아요 장소 삭제',
    message: `'${p.name}'을(를) 내 마이페이지에서 삭제할까요?`,
    confirmText: '삭제',
    danger: true,
  });
  if (!ok) return;
  try {
    await placesApi.hideHeart(p.id);
    likedPlaces.value = likedPlaces.value.filter((x) => x.id !== p.id);
    ui.showToast('삭제되었습니다.');
  } catch (e) {
    ui.showToast(e.message || '삭제에 실패했습니다.');
  }
}

async function deleteCourse(c) {
  const isCreated = courseTab.value === 'created';
  const ok = await ui.confirm({
    title: '코스 삭제',
    message: isCreated
      ? `'${c.llm_title}'을(를) 내 코스 목록에서 삭제할까요?`
      : `'${c.llm_title}'을(를) 저장 목록에서 삭제할까요?`,
    confirmText: '삭제',
    danger: true,
  });
  if (!ok) return;
  try {
    if (isCreated) {
      await coursesApi.hide(c.id);
      createdCourses.value = createdCourses.value.filter((x) => x.id !== c.id);
    } else {
      await coursesApi.toggleLike(c.id);
      likedCourses.value = likedCourses.value.filter((x) => x.id !== c.id);
    }
    ui.showToast('삭제되었습니다.');
  } catch (e) {
    ui.showToast(e.message || '삭제에 실패했습니다.');
  }
}
</script>

<style scoped>
.mypage-wrap { width: min(1100px, 100%); max-width: 1100px; margin: 0 auto; padding: 2rem 1.25rem 4rem; }
.mypage-back { display: inline-flex; align-items: center; gap: 0.4rem; color: var(--text-secondary); text-decoration: none; font-size: 0.9rem; margin-bottom: 1.25rem; }
.profile-card { display: flex; align-items: center; gap: 1.25rem; padding: 1.75rem; border-radius: 20px; background: white; box-shadow: 0 8px 30px rgba(0,0,0,0.06); }
.profile-avatar-wrap { display: flex; flex-direction: column; align-items: center; gap: 0.55rem; flex-shrink: 0; }
.profile-avatar { width: 108px; height: 108px; border-radius: 50%; background: linear-gradient(135deg,#f8f3f5,#e8eef0); border: 1px solid rgba(111,104,109,0.12); display: flex; align-items: center; justify-content: center; font-size: 2.7rem; color: #7b7479; overflow: hidden; box-shadow: inset 0 1px 0 rgba(255,255,255,0.9); }
.profile-avatar img { width: 100%; height: 100%; object-fit: cover; display: block; }
.profile-image-input { display: none; }
.profile-info { flex: 1; min-width: 0; }
.profile-name { font-size: 1.5rem; font-weight: 800; font-family: 'Outfit', sans-serif; }
.profile-status { color: var(--text-secondary); margin-top: 0.25rem; }
.profile-meta { display: flex; gap: 1rem; margin-top: 0.6rem; font-size: 0.85rem; color: var(--text-secondary); }
.profile-actions { margin-left: auto; }
.profile-edit-actions { display: flex; align-items: center; gap: 0.5rem; flex-wrap: wrap; margin-top: 0.8rem; }
.nickname-edit-panel { margin-top: 0.75rem; }
.nickname-edit-row { display: flex; gap: 0.5rem; align-items: center; flex-wrap: wrap; }
.nickname-edit-row input { min-width: 220px; flex: 1; padding: 0.62rem 0.85rem; border: 1px solid rgba(0,0,0,0.1); border-radius: 10px; font: inherit; }
.nickname-edit-message { margin-top: 0.45rem; font-size: 0.82rem; font-weight: 700; }
.nickname-edit-message.error { color: #d32f2f; }
.nickname-edit-message.success { color: #2e7d32; }
.section { margin-top: 2rem; }
.section-title { font-size: 1.15rem; font-weight: 700; margin-bottom: 1rem; display: flex; align-items: center; gap: 0.5rem; }
.place-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(240px, 1fr)); gap: 1rem; }
.place-card { position: relative; padding: 1rem 1.1rem; border-radius: 14px; background: white; box-shadow: 0 4px 16px rgba(0,0,0,0.05); }
.card-del { position: absolute; top: 0.5rem; right: 0.5rem; width: 1.6rem; height: 1.6rem; border: none; border-radius: 50%; background: rgba(0,0,0,0.05); color: var(--text-secondary); font-size: 0.8rem; line-height: 1; cursor: pointer; display: flex; align-items: center; justify-content: center; transition: background 0.16s ease, color 0.16s ease; z-index: 2; }
.card-del:hover { background: #fff1f0; color: #d83a3f; }
.place-card h4 { padding-right: 1.6rem; }
.place-card h4 { font-weight: 700; margin-bottom: 0.3rem; }
.place-card .addr { font-size: 0.82rem; color: var(--text-secondary); margin-bottom: 0.5rem; }
.place-card .rating { font-size: 0.85rem; color: #f59e0b; font-weight: 600; }
.profile-tabs { display: flex; gap: 0.5rem; margin-bottom: 1rem; }
.profile-tab { border: 1px solid rgba(0,0,0,0.08); background: rgba(255,255,255,0.72); border-radius: 999px; padding: 0.55rem 0.95rem; cursor: pointer; font-weight: 800; color: var(--text-secondary); }
.profile-tab.active { color: var(--accent-color); border-color: rgba(232,111,134,0.28); background: #fff; box-shadow: 0 4px 12px rgba(230,126,148,0.08); }
.course-card { cursor: pointer; }
.course-card .course-meta { display: flex; gap: 0.45rem; flex-wrap: wrap; margin-top: 0.65rem; }
.course-card .course-meta span { font-size: 0.74rem; font-weight: 800; color: var(--accent-color); background: rgba(255,230,234,0.42); border-radius: 999px; padding: 0.22rem 0.55rem; }
.course-subtabs { display: inline-flex; gap: 0.35rem; padding: 0.25rem; border-radius: 999px; background: rgba(255,255,255,0.7); border: 1px solid rgba(232,111,134,0.12); margin-bottom: 1rem; }
.course-subtab { border: 0; border-radius: 999px; background: transparent; color: var(--text-secondary); font-weight: 800; padding: 0.52rem 0.85rem; cursor: pointer; }
.course-subtab.active { background: #fff; color: var(--accent-color); box-shadow: 0 4px 12px rgba(230,126,148,0.1); }
.empty { color: var(--text-secondary); padding: 1.5rem; text-align: center; background: white; border-radius: 14px; }
.conn-row { display: flex; align-items: center; gap: 0.75rem; padding: 0.7rem 1rem; background: white; border-radius: 12px; margin-bottom: 0.6rem; }
.conn-row .uname { font-weight: 600; }
.conn-row .conn-identity { display: flex; flex-direction: column; gap: 0.1rem; min-width: 0; }
.conn-row .conn-handle { font-weight: 500; font-size: 0.78rem; color: var(--text-secondary); }
.conn-row a { color: var(--primary-color); text-decoration: none; }
.conn-row .spacer { margin-left: auto; display: flex; gap: 0.5rem; }
@media (max-width: 640px) {
  .profile-card { align-items: flex-start; }
  .profile-avatar { width: 92px; height: 92px; font-size: 2.35rem; }
}
</style>
