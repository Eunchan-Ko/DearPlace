<template>
  <main class="app-container">
    <!-- Header (landing 고유: 알림 + 그룹 진입 등이 들어가는 변형) -->
    <header class="app-header">
      <a href="/" class="logo">
        <svg class="logo-icon animate-pulse" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <path d="M12 2a8 8 0 0 0-8 8c0 5.25 8 12 8 12s8-6.75 8-12a8 8 0 0 0-8-8z"/>
          <circle cx="12" cy="10" r="3"/>
        </svg>
        <span class="logo-text">DearPlace</span>
      </a>

      <div class="user-switch-bar">
        <a class="user-badge-mini mypage-link" v-if="authenticated && user" :href="'/' + user.username" title="마이페이지" aria-label="마이페이지로 이동">
          <span class="user-avatar-mini">
            <img v-if="user.profile_image_url" :src="user.profile_image_url" alt="프로필 사진">
            <span v-else>👤</span>
          </span>
          <span class="mypage-copy">
            <span class="mypage-label">마이페이지</span>
            <span class="mypage-username">{{ displayName }}</span>
          </span>
          <span class="header-tag points-pill">{{ user.total_points }}p</span>
        </a>
        <a class="notification-link" v-if="authenticated && groupInvitations.length" href="/" @click.prevent="openGroupModal" title="그룹 초대 알림" aria-label="그룹 초대 알림">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M4 6h16v12H4z"/>
            <path d="m4 7 8 6 8-6"/>
          </svg>
          <span class="notification-count">{{ groupInvitations.length }}</span>
        </a>
        <button class="btn-mini btn-secondary" v-if="authenticated" @click="onLogout">로그아웃</button>
        <template v-else>
          <button class="btn-mini btn-primary" @click="ui.openModal('login')">로그인</button>
        </template>
      </div>
    </header>

    <!-- Main Card containing Block Grid -->
    <div class="card landing-card fade-in" style="max-width: 900px; padding: 2rem;">
      <div class="text-center">
        <span class="header-tag">AI 코스 메이커</span>
        <h1 class="landing-hero-title">오늘 뭐하고 놀지?</h1>
        <p class="subtitle" style="margin-bottom: 1.5rem;">
          <span class="subtitle-emphasis">검색은 줄이고, 선택은 쉽게!</span><br>
          DearPlace가 {{ user ? displayName : '회원' }}님의 취향을 바탕으로 하루 일정을 추천해드려요.
        </p>
      </div>

      <!-- Group Info bar -->
      <div class="group-trigger-row" style="margin-bottom: 1.5rem;" v-if="activeGroup">
        <span class="group-trigger-label">📋 플래닝 중인 그룹: <strong>{{ activeGroup.name }}</strong></span>
        <button class="btn-mini" @click="openGroupModal">그룹 변경/추가</button>
      </div>
      <div class="group-trigger-row" style="margin-bottom: 1.5rem;" v-else>
        <span class="group-trigger-label">📋 아직 설정된 플래닝 그룹이 없습니다.</span>
        <button class="btn-mini" @click="openGroupModal">그룹 만들기</button>
      </div>

      <!-- Dashboard Block Grid -->
      <div class="dashboard-grid">
        <!-- Block 1: AI Course Generation -->
        <div class="dashboard-block-card" @click="openAiModal">
          <div class="block-icon-wrapper block-ai">
            <svg class="block-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/>
            </svg>
          </div>
          <h3 class="block-title">AI가 코스 짜주기</h3>
          <p class="block-desc">지역과 약속 시간만 알려주시면 AI가 하루 동선을 짜드려요.</p>
          <span class="block-action-label">시작하기 &rarr;</span>
        </div>

        <!-- Block 2: Map Exploration -->
        <div class="dashboard-block-card" @click="goToSearchWorkspace">
          <div class="block-icon-wrapper block-search">
            <svg class="block-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z"/>
              <circle cx="12" cy="10" r="3"/>
            </svg>
          </div>
          <h3 class="block-title">지도 보면서 직접 장소 고르기</h3>
          <p class="block-desc">지도를 보며 가고싶은 장소를 찜하고 그룹과 공유해요.</p>
          <span class="block-action-label">탐색하기 &rarr;</span>
        </div>

        <!-- Block 3: Popular Courses -->
        <div class="dashboard-block-card" @click="openPopularModal">
          <div class="block-icon-wrapper block-popular">
            <svg class="block-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <path d="M12 2c-4 4-6 8.5-6 11.5c0 3.6 2.4 6.5 6 6.5s6-2.9 6-6.5C18 10.5 16 6 12 2z"/>
            </svg>
          </div>
          <h3 class="block-title">인기 코스 탐색</h3>
          <p class="block-desc">다른 사용자들의 평점과 후기가 남겨진 검증된 코스 목록을 둘러보고, 내 동선으로 즉시 적용해 보세요.</p>
          <span class="block-action-label">둘러보기 &rarr;</span>
        </div>
      </div>
    </div>

    <!-- 나를 위한 추천 코스 (취향 벡터 기반, 로그인 + 추천 결과가 있을 때만 노출) -->
    <section class="popular-strip-section" v-if="authenticated && recommendedCourses.length">
      <div class="popular-strip-header">
        <div>
          <span class="header-tag">For You</span>
          <h2>나를 위한 추천 코스</h2>
          <p>내가 좋아요한 장소와 만들고 둘러본 코스를 바탕으로 취향에 맞는 코스를 골라봤어요.</p>
        </div>
      </div>
      <div class="popular-strip"
           @mousedown="startStripDrag"
           @mousemove="moveStripDrag"
           @mouseup="endStripDrag"
           @mouseleave="endStripDrag"
           @touchstart.passive="startStripDrag"
           @touchmove.passive="moveStripDrag"
           @touchend="endStripDrag">
        <CourseCard
          v-for="c in recommendedCourses"
          :key="'rec-' + c.id"
          :course="c"
          :wide="true"
          @open="viewCourse"
          @toggle-like="toggleCourseLike"
        />
      </div>
    </section>

    <section class="popular-strip-section">
      <div class="popular-strip-header">
        <div>
          <span class="header-tag">Public Courses</span>
          <h2>공개된 추천 인기 코스</h2>
          <p>다른 사용자가 공개한 코스를 둘러보고, 마음에 드는 코스는 내 코스로 저장해 수정할 수 있어요.</p>
        </div>
        <a class="popular-more-link" href="/popular-courses/">더보기</a>
      </div>
      <div class="popular-strip"
           v-if="popularCourses.length"
           @mousedown="startStripDrag"
           @mousemove="moveStripDrag"
           @mouseup="endStripDrag"
           @mouseleave="endStripDrag"
           @touchstart.passive="startStripDrag"
           @touchmove.passive="moveStripDrag"
           @touchend="endStripDrag">
        <CourseCard
          v-for="c in popularCourses"
          :key="c.id"
          :course="c"
          :wide="true"
          @open="viewCourse"
          @toggle-like="toggleCourseLike"
        />
      </div>
      <div class="empty-popular-strip" v-else>아직 공개된 코스가 없습니다.</div>
    </section>

    <AppFooter />

    <!-- AI 코스 설문 모달 -->
    <AiCourseModal
      v-model="showAiModal"
      :active-group-id="activeGroupId"
      :initial-region="region"
      @complete="onCourseComplete"
    />

    <!-- 코스 생성 완료 모달 -->
    <CourseCompleteModal
      v-model="showCourseCompleteModal"
      :course-id="generatedCourseId"
      :title="generatedCourseTitle"
    />

    <!-- 그룹 관리 메인 모달 -->
    <GroupModal
      v-model="showGroupModal"
      :groups="groupsList"
      :friends="friendsList"
      :invitations="groupInvitations"
      :active-group-id="activeGroupId"
      :display-name="displayName"
      :deleting-group-id="deletingGroupId"
      @add-friend="() => openFriendAddModal('group')"
      @new-group="openNewGroupModal"
      @select-group="selectActiveGroup"
      @view-members="openMembersModal"
      @respond="respondInvitation"
      @delete-group="deleteGroup"
      @invite="inviteToGroup"
      @open-invite-panel="fetchFriends"
    />

    <!-- 그룹 멤버 보기 모달 -->
    <GroupMembersModal v-model="showMembersModal" :group-id="membersGroupId" />

    <!-- 새 그룹 만들기 모달 -->
    <NewGroupModal
      v-model="showNewGroupModal"
      :friends="friendsList"
      @add-friend="() => openFriendAddModal('newGroup')"
      @create="createGroup"
    />

    <!-- 친구 추가 모달 -->
    <FriendModal
      v-model="showFriendAddModal"
      @closed="onFriendModalClosed"
    />

    <!-- 탐색 진입 선택 모달 -->
    <EnterModal
      v-model="showEnterModal"
      :groups="groupsList"
      @enter-solo="enterSolo"
      @enter-group="enterWithGroup"
      @create-group="openCreateGroupFromEnter"
    />
  </main>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue';
import AppFooter from '@/components/layout/AppFooter.vue';
import CourseCard from '@/components/course/CourseCard.vue';
import AiCourseModal from '@/components/ai/AiCourseModal.vue';
import CourseCompleteModal from '@/components/course/CourseCompleteModal.vue';
import GroupModal from '@/components/group/GroupModal.vue';
import GroupMembersModal from '@/components/group/GroupMembersModal.vue';
import NewGroupModal from '@/components/group/NewGroupModal.vue';
import FriendModal from '@/components/group/FriendModal.vue';
import EnterModal from '@/components/group/EnterModal.vue';
import { coursesApi } from '@/api/courses';
import { groupsApi } from '@/api/groups';
import { friendsApi } from '@/api/users';
import { useAuthStore } from '@/stores/auth';
import { useGroupsStore } from '@/stores/groups';
import { useUiStore } from '@/stores/ui';

const auth = useAuthStore();
const groupsStore = useGroupsStore();
const ui = useUiStore();

// 스토어에서 파생되는 인증/그룹 상태
const user = computed(() => auth.user);
const authenticated = computed(() => auth.authenticated);
const displayName = computed(() => auth.displayName);
const activeGroup = computed(() => auth.activeGroup);
const activeGroupId = computed(() => (auth.activeGroup ? auth.activeGroup.id : null));
const groupInvitations = computed(() => groupsStore.invitations);

// 로컬 상태
const region = ref('');
const popularCourses = ref([]);
const recommendedCourses = ref([]);
const groupsList = ref([]);
const friendsList = ref([]);

const showAiModal = ref(false);
const showCourseCompleteModal = ref(false);
const generatedCourseId = ref(null);
const generatedCourseTitle = ref('');

const showGroupModal = ref(false);
const showNewGroupModal = ref(false);
const showMembersModal = ref(false);
const membersGroupId = ref(null);
const showFriendAddModal = ref(false);
const showEnterModal = ref(false);
const friendAddReturnModal = ref('group');
const deletingGroupId = ref(null);

const stripDrag = ref({ active: false, moved: false, startX: 0, scrollLeft: 0, el: null });

onMounted(async () => {
  // App.vue가 boot 시 fetchCurrent를 호출하지만, 최신 데이터를 위해 한 번 더(멱등).
  await auth.fetchCurrent();
  if (authenticated.value) {
    fetchGroups();
    fetchFriends();
    groupsStore.fetchInvitations();
    fetchRecommendedCourses();
  }
  fetchPopularCourses();

  // URL 쿼리 처리
  const urlParams = new URLSearchParams(window.location.search);
  if (urlParams.has('region')) region.value = urlParams.get('region');
  if (urlParams.get('login') === '1') {
    ui.openModal('login');
    urlParams.delete('login');
    replaceQuery(urlParams);
  }
  handleSocialLoginError(urlParams);
});

function replaceQuery(urlParams) {
  const query = urlParams.toString();
  window.history.replaceState({}, '', `${window.location.pathname}${query ? `?${query}` : ''}`);
}

function handleSocialLoginError(urlParams) {
  const socialError = urlParams.get('social_error');
  if (!socialError) return;

  const messages = {
    google_config: 'Google OAuth 설정이 필요합니다. GOOGLE_CLIENT_ID와 GOOGLE_CLIENT_SECRET을 .env에 설정해주세요.',
    kakao_config: 'Kakao OAuth 설정이 필요합니다. KAKAO_REST_API_KEY를 .env에 설정해주세요.',
    google: 'Google 로그인에 실패했습니다. 다시 시도해주세요.',
    kakao: 'Kakao 로그인에 실패했습니다. 다시 시도해주세요.',
  };
  const detail = urlParams.get('social_error_detail');
  const message = detail
    ? `${messages[socialError] || '소셜 로그인에 실패했습니다.'} (${detail})`
    : (messages[socialError] || '소셜 로그인에 실패했습니다.');
  ui.showToast(message);
  ui.openModal('login');
  urlParams.delete('social_error');
  urlParams.delete('social_error_detail');
  replaceQuery(urlParams);
}

async function onLogout() {
  await auth.logout();
  groupsList.value = [];
  friendsList.value = [];
  await auth.fetchCurrent();
}

// --- 데이터 조회 ---
async function fetchGroups() {
  try {
    const data = await groupsApi.list();
    groupsList.value = Array.isArray(data) ? data : [];
    groupsStore.groups = groupsList.value;
  } catch (e) {
    console.error('Error fetching groups:', e);
  }
}

async function fetchFriends() {
  try {
    const data = await friendsApi.list();
    friendsList.value = data.friends || [];
  } catch (e) {
    console.error('Error fetching friends:', e);
    friendsList.value = [];
  }
}

async function fetchPopularCourses() {
  try {
    popularCourses.value = await coursesApi.popular(5);
  } catch (e) {
    console.error('Error fetching popular courses:', e);
  }
}

async function fetchRecommendedCourses() {
  try {
    const data = await coursesApi.recommended();
    recommendedCourses.value = Array.isArray(data) ? data : [];
  } catch (e) {
    console.error('Error fetching recommended courses:', e);
  }
}

// --- 코스 좋아요 ---
async function toggleCourseLike(course) {
  if (!authenticated.value) {
    ui.openModal('login');
    return;
  }
  try {
    const data = await coursesApi.toggleLike(course.id);
    course.is_liked = data.is_liked;
    course.like_count = data.like_count;
  } catch (e) {
    ui.showToast(e.message || '좋아요 처리에 실패했습니다.');
    console.error(e);
  }
}

// --- 그룹 활성화 전환 ---
async function switchGroup(groupId) {
  if (!authenticated.value) {
    ui.openModal('login');
    return;
  }
  try {
    await groupsApi.switch(groupId);
    await auth.fetchCurrent();
  } catch (e) {
    console.error('Error switching group:', e);
  }
}

function selectActiveGroup(groupId) {
  switchGroup(groupId);
}

// --- 그룹 초대 응답 ---
async function respondInvitation(membershipId, action) {
  try {
    await groupsApi.respondInvitation(membershipId, action);
    await groupsStore.fetchInvitations();
    await auth.fetchCurrent();
    fetchGroups();
  } catch (e) {
    console.error('Error responding to invitation:', e);
  }
}

// --- 친구 초대(기존 그룹) ---
async function inviteToGroup(groupId, usernames) {
  if (!usernames || !usernames.length) return;
  try {
    const data = await groupsApi.invite(groupId, { invitee_usernames: usernames });
    ui.showToast(data.message || '초대를 완료했습니다.');
  } catch (e) {
    console.error('Error inviting to group:', e);
  }
}

// --- 그룹 삭제 ---
async function deleteGroup(group) {
  if (!group || !group.id || deletingGroupId.value) return;
  const ok = await ui.confirm({
    title: '그룹 삭제',
    message: `'${group.name}' 그룹을 삭제할까요?\n삭제한 그룹은 복구할 수 없습니다.`,
    confirmText: '삭제',
    danger: true,
  });
  if (!ok) return;

  deletingGroupId.value = group.id;
  try {
    const data = await groupsApi.remove(group.id);
    ui.showToast(data.message || '그룹이 삭제되었습니다.');
    fetchGroups();
    await auth.fetchCurrent();
  } catch (e) {
    ui.showToast(e.message || '그룹 삭제에 실패했습니다.');
    console.error('Error deleting group:', e);
  } finally {
    deletingGroupId.value = null;
  }
}

// --- 그룹 모달 흐름 ---
function openMembersModal(groupId) {
  membersGroupId.value = groupId;
  showMembersModal.value = true;
}

function openGroupModal() {
  if (!authenticated.value) {
    ui.openModal('login');
    return;
  }
  fetchFriends();
  groupsStore.fetchInvitations();
  showGroupModal.value = true;
}

function openNewGroupModal() {
  fetchFriends();
  showGroupModal.value = false;
  showNewGroupModal.value = true;
}

async function createGroup(payload) {
  if (!authenticated.value) {
    showNewGroupModal.value = false;
    ui.openModal('login');
    return;
  }
  if (!payload.name) return;
  try {
    await groupsApi.create(payload);
    showNewGroupModal.value = false;
    await auth.fetchCurrent();
    fetchGroups();
  } catch (e) {
    console.error('Error creating group:', e);
  }
}

// --- 친구 추가 모달 흐름 ---
function openFriendAddModal(from) {
  friendAddReturnModal.value = from === 'newGroup' ? 'newGroup' : 'group';
  showGroupModal.value = false;
  showNewGroupModal.value = false;
  showFriendAddModal.value = true;
}

function onFriendModalClosed(opts) {
  // 친구 추가(개별 행) 직후엔 모달을 닫지 않으므로 목록만 갱신
  if (opts && opts.silent) {
    fetchFriends();
    return;
  }
  fetchFriends();
  if (friendAddReturnModal.value === 'newGroup') {
    showNewGroupModal.value = true;
  } else {
    showGroupModal.value = true;
  }
}

// --- AI 모달 ---
function openAiModal() {
  showAiModal.value = true;
}

function onCourseComplete({ courseId, title }) {
  generatedCourseId.value = courseId;
  generatedCourseTitle.value = title;
  showCourseCompleteModal.value = true;
  fetchPopularCourses();
}

// --- 인기 코스 모달 → 전체 페이지로 ---
function openPopularModal() {
  window.location.href = '/popular-courses/';
}

// --- 탐색 워크스페이스 진입 ---
function goToSearchWorkspace() {
  if (!authenticated.value) {
    ui.openModal('login');
    return;
  }
  fetchGroups();
  showEnterModal.value = true;
}

async function enterWithGroup(groupId) {
  try {
    await groupsApi.switch(groupId);
    window.location.href = '/search/';
  } catch (e) {
    console.error('Error entering group:', e);
  }
}

async function enterSolo() {
  try {
    await groupsApi.solo();
    window.location.href = '/search/';
  } catch (e) {
    console.error('Error entering solo mode:', e);
  }
}

function openCreateGroupFromEnter() {
  showEnterModal.value = false;
  openGroupModal();
}

// --- 코스 상세로 이동 ---
function viewCourse(course) {
  if (stripDrag.value.moved) return;
  window.location.href = `/courses/${course.id}/?view=1`;
}

// --- 코스 carousel 드래그 스크롤 (추천/인기 strip 공통) ---
// 이벤트가 발생한 strip(event.currentTarget)을 직접 잡아 동작하므로
// 여러 개의 strip에 동일 핸들러를 바인딩해도 각자 독립적으로 스크롤된다.
function getPointerX(event) {
  return event.touches && event.touches.length ? event.touches[0].pageX : event.pageX;
}
function startStripDrag(event) {
  const strip = event.currentTarget;
  if (!strip) return;
  stripDrag.value.active = true;
  stripDrag.value.moved = false;
  stripDrag.value.startX = getPointerX(event);
  stripDrag.value.scrollLeft = strip.scrollLeft;
  stripDrag.value.el = strip;
  strip.classList.add('dragging');
}
function moveStripDrag(event) {
  if (!stripDrag.value.active) return;
  const strip = stripDrag.value.el;
  if (!strip) return;
  const delta = getPointerX(event) - stripDrag.value.startX;
  if (Math.abs(delta) > 4) stripDrag.value.moved = true;
  strip.scrollLeft = stripDrag.value.scrollLeft - delta;
}
function endStripDrag() {
  const strip = stripDrag.value.el;
  if (strip) strip.classList.remove('dragging');
  if (!stripDrag.value.active) return;
  stripDrag.value.active = false;
  stripDrag.value.el = null;
  setTimeout(() => {
    stripDrag.value.moved = false;
  }, 0);
}
</script>

<style scoped>
h1 {
  font-size: 2.25rem;
  font-weight: 800;
  letter-spacing: 0;
  margin-bottom: 0.75rem;
  line-height: 1.25;
  background: linear-gradient(135deg, #d95f78 0%, #f06f8c 55%, #ff9daf 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
}

.landing-hero-title {
  margin-top: 1rem;
  background: linear-gradient(135deg, #d95f78 0%, #f06f8c 55%, #ff9daf 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
}

.subtitle {
  font-size: 1.02rem;
  color: var(--text-secondary);
  line-height: 1.6;
  margin-bottom: 2rem;
}

.subtitle-emphasis {
  display: inline-block;
  margin-bottom: 0.22rem;
  color: #1f2933;
  font-size: 1.12rem;
  font-weight: 900;
}

.landing-card {
  width: min(1100px, 100%);
  max-width: 1100px !important;
  margin: 2rem auto 0;
}

.text-center {
  text-align: center;
}

.popular-strip-section {
  width: min(1100px, 100%);
  margin: 3.25rem auto 0;
}

.popular-strip-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
  margin-bottom: 1rem;
}

.popular-strip-header h2 {
  margin: 0.75rem 0 0.35rem;
  font-size: 1.45rem;
  font-weight: 800;
  color: var(--text-primary);
}

.popular-strip-header p {
  margin: 0;
  color: var(--text-secondary);
  font-size: 0.92rem;
}

.popular-more-link {
  flex-shrink: 0;
  color: var(--accent-color);
  background: rgba(255, 255, 255, 0.76);
  border: 1px solid rgba(232, 111, 134, 0.18);
  border-radius: 999px;
  padding: 0.55rem 0.85rem;
  text-decoration: none;
  font-size: 0.86rem;
  font-weight: 800;
  box-shadow: 0 6px 16px rgba(230, 126, 148, 0.08);
}

.popular-strip {
  display: grid;
  grid-auto-flow: column;
  grid-auto-columns: minmax(280px, 330px);
  gap: 1rem;
  overflow-x: auto;
  padding: 0.25rem 0.1rem 0.85rem;
  scroll-snap-type: x proximity;
  cursor: grab;
  scrollbar-width: none;
  -ms-overflow-style: none;
  user-select: none;
}

.popular-strip::-webkit-scrollbar {
  display: none;
}

.popular-strip.dragging {
  cursor: grabbing;
  scroll-snap-type: none;
}

.popular-strip :deep(.popular-course-card) {
  scroll-snap-align: start;
}

.empty-popular-strip {
  padding: 1.5rem;
  border-radius: var(--border-radius-md);
  background: rgba(255, 255, 255, 0.62);
  color: var(--text-secondary);
  text-align: center;
}

/* Simulated user switcher */
.user-switch-bar {
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.user-badge-mini {
  display: flex;
  align-items: center;
  gap: 0.25rem;
  font-size: 0.85rem;
  font-weight: 700;
  color: var(--text-primary);
}

/* Couples Group Trigger Button */
.group-trigger-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 0.75rem 1rem;
  background: linear-gradient(135deg, rgba(255, 255, 255, 0.82), rgba(255, 230, 234, 0.72));
  border: 1px solid rgba(255, 214, 222, 0.9);
  border-radius: var(--border-radius-md);
  margin-bottom: 0.5rem;
  box-shadow: 0 8px 18px rgba(230, 126, 148, 0.08);
}

.group-trigger-label {
  font-size: 0.85rem;
  font-weight: 600;
  color: var(--text-secondary);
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

/* Dashboard Block Grid Layout */
.dashboard-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 1.5rem;
  margin-top: 1rem;
}

.dashboard-block-card {
  background: rgba(255, 255, 255, 0.65);
  border: 1px solid rgba(0, 0, 0, 0.05);
  border-radius: var(--border-radius-lg);
  padding: 1.75rem;
  cursor: pointer;
  transition: all 0.3s cubic-bezier(0.25, 0.8, 0.25, 1);
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  position: relative;
  overflow: hidden;
}

.dashboard-block-card:nth-child(1) {
  background: linear-gradient(135deg, #fff8fa 0%, #ffe6ea 100%);
  border-color: #ffd3dc;
}

.dashboard-block-card:nth-child(2) {
  background: linear-gradient(135deg, #fbfffc 0%, #e7f8ee 100%);
  border-color: #d3f0df;
}

.dashboard-block-card:nth-child(3) {
  display: none;
}

.dashboard-block-card::after {
  content: '';
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 4px;
  opacity: 0;
  transition: opacity 0.3s ease;
}

.dashboard-block-card:hover {
  transform: translateY(-5px);
  border-color: rgba(230, 126, 148, 0.18);
  box-shadow: 0 12px 24px rgba(230, 126, 148, 0.09);
}

.dashboard-block-card:hover::after {
  opacity: 1;
}

.dashboard-block-card:nth-child(1)::after {
  background: linear-gradient(90deg, #ffe6ea, #ffd3dc);
}
.dashboard-block-card:nth-child(2)::after {
  background: linear-gradient(90deg, #e7f8ee, #d3f0df);
}
.dashboard-block-card:nth-child(3)::after {
  background: linear-gradient(90deg, #fff3cc, #ffe8a8);
}

.block-icon-wrapper {
  width: 48px;
  height: 48px;
  border-radius: 14px;
  display: flex;
  align-items: center;
  justify-content: center;
  margin-bottom: 1.25rem;
  color: white;
}

.block-ai {
  background: linear-gradient(135deg, #ffe6ea, #ffd3dc);
  box-shadow: 0 4px 12px rgba(230, 126, 148, 0.2);
}

.block-search {
  background: linear-gradient(135deg, #e7f8ee, #d3f0df);
  box-shadow: 0 4px 12px rgba(230, 126, 148, 0.18);
}

.block-popular {
  background: linear-gradient(135deg, #fff3cc, #ffe8a8);
  box-shadow: 0 4px 12px rgba(230, 126, 148, 0.1);
}

.block-icon {
  width: 24px;
  height: 24px;
}

.block-title {
  font-size: 1.12rem;
  font-weight: 800;
  color: var(--text-primary);
  margin-bottom: 0.5rem;
}

.block-desc {
  font-size: 0.85rem;
  color: var(--text-secondary);
  line-height: 1.5;
  margin-bottom: 1.5rem;
  flex-grow: 1;
}

.block-action-label {
  font-size: 0.85rem;
  font-weight: 700;
  color: var(--accent-color);
  transition: transform 0.2s ease;
}

.dashboard-block-card:hover .block-action-label {
  transform: translateX(4px);
}

@media (max-width: 768px) {
  .dashboard-grid {
    grid-template-columns: 1fr;
    gap: 1rem;
  }

  .dashboard-block-card {
    padding: 1.25rem;
    flex-direction: row;
    align-items: center;
    gap: 1rem;
  }

  .block-icon-wrapper {
    margin-bottom: 0;
    flex-shrink: 0;
    width: 42px;
    height: 42px;
    border-radius: 12px;
  }

  .block-icon {
    width: 20px;
    height: 20px;
  }

  .block-desc {
    display: none;
  }

  .block-title {
    margin-bottom: 0;
    font-size: 1.02rem;
    flex-grow: 1;
    text-align: left;
  }

  .block-action-label {
    font-size: 1.1rem;
  }

  .popular-strip-section {
    margin-top: 2.4rem;
  }
}
</style>
