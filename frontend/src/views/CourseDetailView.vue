<template>
  <main class="app-container">
    <AppHeader />

    <!-- Course main split layout -->
    <div class="course-layout" v-if="course">
      <!-- Left sidebar -->
      <div class="course-sidebar">
        <!-- Course summary header -->
        <div class="summary-header-card">
          <div style="margin-bottom: 0.5rem;">
            <span class="header-tag" style="font-size: 0.7rem; padding: 0.25rem 0.6rem;">AI 추천 코스</span>
          </div>
          <h2 class="course-title-text">{{ course.llm_title }}</h2>
          <p class="course-desc-text">{{ course.llm_description }}</p>
          <div class="summary-like-row">
            <button
              type="button"
              class="course-like-btn"
              :class="{ active: course.is_liked }"
              @click="toggleCourseLike"
              :aria-pressed="course.is_liked ? 'true' : 'false'"
              :title="course.is_liked ? '좋아요 취소' : '좋아요'"
            >
              <span class="like-thumb" aria-hidden="true">
                <svg viewBox="0 0 24 24">
                  <path class="thumb-fill" d="M9 20.5h8.05c1.15 0 2.14-.8 2.38-1.92l1.1-5.15A2.05 2.05 0 0 0 18.52 11H15.2l.46-2.7c.2-1.2-.2-2.42-1.08-3.26L13.8 4.3a.9.9 0 0 0-1.45.28L9.6 11H8.4v8.6c.2.58.22.9.6.9Z"/>
                  <path d="M8.4 20.5h8.65c1.15 0 2.14-.8 2.38-1.92l1.1-5.15A2.05 2.05 0 0 0 18.52 11H15.2l.46-2.7c.2-1.2-.2-2.42-1.08-3.26L13.8 4.3a.9.9 0 0 0-1.45.28L9.6 11H8.4"/>
                  <path d="M3.5 10.6h4.9v9.9H3.5z"/>
                </svg>
              </span>
              <span class="like-text">좋아요</span>
              <span class="like-count">{{ course.like_count || 0 }}</span>
            </button>
          </div>
        </div>

        <!-- Timeline of stages + add -->
        <CourseTimeline
          :details="sortedDetails"
          :editable="canEditCourse"
          :focused-index="focusedIndex"
          :dragged-index="draggedIndex"
          :drag-over-index="dragOverIndex"
          @dragstart="startStageDrag"
          @dragover="overStageDrag"
          @drop="dropStage"
          @dragend="endStageDrag"
          @touchstart="startStageTouch"
          @touchmove="moveStageTouch"
          @touchend="endStageTouch"
          @stage-click="handleStageClick"
          @move-up="moveUp"
          @move-down="moveDown"
          @delete="deleteStage"
          @add="goToPlaceSearchForAdd"
        />

        <!-- AI 다음 장소 추천 -->
        <div class="ai-next-section" v-if="canEditCourse">
          <button
            type="button"
            class="btn btn-secondary ai-next-trigger"
            :disabled="recommending || sortedDetails.length === 0"
            @click="recommendNext"
          >
            <span v-if="!recommending">✨ AI 다음 장소 추천</span>
            <span v-else class="spinner" style="width: 1rem; height: 1rem; border-width: 2px;"></span>
          </button>
          <p class="ai-next-hint">오늘의 픽·찜한 장소와 현재 동선을 바탕으로 다음에 가기 좋은 곳을 추천해 드려요. 종류를 고르지 않으면 코스에 없는 카테고리로 다양하게 추천합니다.</p>

          <!-- 다음 장소 종류 선택 (선택 안 하면 자동 다양화) -->
          <div class="ai-next-cats">
            <button
              type="button"
              class="ai-next-chip"
              :class="{ active: nextCategory === '' }"
              :disabled="recommending"
              @click="pickNextCategory('')"
            >자동 추천</button>
            <button
              type="button"
              class="ai-next-chip"
              v-for="cat in nextCategoryOptions"
              :key="cat"
              :class="{ active: nextCategory === cat }"
              :disabled="recommending"
              @click="pickNextCategory(cat)"
            >{{ cat }}</button>
          </div>

          <!-- 추천 로딩 바 (요청이 수 초 걸리므로 진행 중임을 분명히 보여준다) -->
          <div class="ai-next-loading" v-if="recommending" aria-live="polite">
            <div class="ai-next-progress"><span class="ai-next-progress-bar"></span></div>
            <p class="ai-next-loading-text">AI가 어울리는 다음 장소를 찾고 있어요…</p>
          </div>

          <div class="ai-next-list" v-if="nextSuggestions.length && !recommending">
            <div class="ai-next-card" v-for="s in nextSuggestions" :key="s.place.id">
              <div class="ai-next-info">
                <span class="ai-next-cat">{{ s.place.category }}</span>
                <h4 class="ai-next-name">{{ s.place.name }}</h4>
                <span class="ai-next-addr">{{ s.place.address }}</span>
                <span class="ai-next-reason" v-if="s.reason">💡 {{ s.reason }}</span>
              </div>
              <button type="button" class="btn-stage-action" title="코스에 추가" @click="addSuggestedPlace(s.place)">＋ 추가</button>
            </div>
          </div>
        </div>

        <!-- Bottom editor button bar -->
        <div class="editor-buttons-row" v-if="canEditCourse">
          <button class="btn btn-secondary" @click="goBack">◀ 돌아가기</button>
          <button class="btn btn-primary" :disabled="saving || sortedDetails.length === 0" @click="openPublicSaveModal">
            <span v-if="!saving">💾 동선 저장</span>
            <span v-else class="spinner" style="width: 1rem; height: 1rem; border-width: 2px;"></span>
          </button>
        </div>

        <div class="viewer-buttons-row" v-else>
          <button class="btn btn-secondary" @click="goBack">돌아가기</button>
          <button class="btn btn-primary" @click="cloneForEdit" :disabled="saving">
            <span v-if="!saving">이 코스 수정하기</span>
            <span v-else class="spinner" style="width: 1rem; height: 1rem; border-width: 2px;"></span>
          </button>
        </div>
      </div>

      <!-- Right map view panel -->
      <div class="course-map-panel">
        <div id="map" class="map-canvas"></div>
      </div>
    </div>

    <!-- Community: wide reviews section under the split layout -->
    <ReviewList
      v-if="showReviewSection"
      class="course-community"
      :reviews="reviews"
      v-model:rating="reviewRating"
      v-model:content="reviewContent"
      v-model:anonymous="reviewAnonymous"
      :submitting="submittingReview"
      @submit="submitReview"
    />

    <!-- Public Course Save Confirm Modal -->
    <BaseModal v-model="showPublicSaveModal" max-width="440px">
      <div class="save-result-modal">
        <h3 class="modal-title">인기 코스에 등록할까요?</h3>
        <p class="modal-desc">등록하면 다른 사용자들이 인기 코스에서 이 동선을 보고 저장하거나 후기를 남길 수 있어요.</p>
        <div class="modal-actions">
          <button class="btn btn-secondary" @click="confirmSaveCourse(false)">비공개로 저장</button>
          <button class="btn btn-primary" @click="confirmSaveCourse(true)">등록하고 저장</button>
        </div>
      </div>
    </BaseModal>

    <!-- Save Result Modal -->
    <BaseModal v-model="showSaveResultModal" max-width="440px">
      <div class="save-result-modal">
        <div class="save-result-icon" :class="{ error: !saveResultOk }">
          {{ saveResultOk ? '✓' : '!' }}
        </div>
        <h3 class="modal-title">{{ saveResultTitle }}</h3>
        <p class="modal-desc">{{ saveResultMessage }}</p>
        <div class="modal-actions single">
          <button class="btn btn-primary" @click="showSaveResultModal = false">확인</button>
        </div>
      </div>
    </BaseModal>
  </main>
</template>

<script setup>
import { ref, computed, onMounted, onBeforeUnmount, nextTick } from 'vue';
import { useRoute } from 'vue-router';
import AppHeader from '@/components/layout/AppHeader.vue';
import BaseModal from '@/components/common/BaseModal.vue';
import CourseTimeline from '@/components/course/CourseTimeline.vue';
import ReviewList from '@/components/course/ReviewList.vue';
import { coursesApi } from '@/api/courses';
import { useAuthStore } from '@/stores/auth';
import { useGroupsStore } from '@/stores/groups';
import { useUiStore } from '@/stores/ui';
import { loadKakaoSdk, initKakaoMap } from '@/composables/useKakaoMap';

const route = useRoute();
const auth = useAuthStore();
const groups = useGroupsStore();
const ui = useUiStore();

// --- URL / params ----------------------------------------------------------
const courseId = ref(route.params.courseId);
const viewMode = computed(() => route.query.view === '1');
const editParam = computed(() => route.query.edit === '1');

// --- course state ----------------------------------------------------------
const course = ref(null);
const sortedDetails = ref([]);
const focusedIndex = ref(0);
const isModified = ref(false);
const canEditCourse = ref(false);
const isPublicCourse = ref(false);
const saving = ref(false);

// AI 다음 장소 추천
const recommending = ref(false);
const nextSuggestions = ref([]);
const nextCategory = ref(''); // '' = 자동(다양성), 그 외 = 해당 종류로 추천
const nextCategoryOptions = ['카페', '명소', '맛집', '전시', '디저트', '바/술집'];

// 저장 결과 모달
const showPublicSaveModal = ref(false);
const showSaveResultModal = ref(false);
const saveResultTitle = ref('');
const saveResultMessage = ref('');
const saveResultOk = ref(true);

// Reviews form
const reviewRating = ref(5);
const reviewContent = ref('');
const reviewAnonymous = ref(false);
const submittingReview = ref(false);
const reviews = ref([]);

// Map objects
let map = null;
let markers = [];
let polylines = [];
let customOverlays = [];

// Drag reorder
const draggedIndex = ref(null);
const dragOverIndex = ref(null);
let dragMoved = false;
let touchStartY = 0;

// --- computed --------------------------------------------------------------
const showReviewSection = computed(
  () => viewMode.value && Boolean(course.value && course.value.is_public),
);

// --- bubble marker svg -----------------------------------------------------
function escapeHtml(text) {
  return text
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#039;');
}

function createBubbleSvg(text) {
  let textWidth = 0;
  for (let i = 0; i < text.length; i++) {
    const code = text.charCodeAt(i);
    if (code >= 0 && code <= 128) {
      textWidth += 8.5;
    } else {
      textWidth += 14.5;
    }
  }
  const W = Math.max(50, textWidth + 28);
  const svgW = W + 16;
  const svgH = 54;
  const Cx = svgW / 2;

  const svg = `
<svg xmlns="http://www.w3.org/2000/svg" width="${svgW}" height="${svgH}" viewBox="0 0 ${svgW} ${svgH}">
  <defs>
    <filter id="bubble-shadow" x="-20%" y="-20%" width="140%" height="140%">
      <feDropShadow dx="0" dy="3" stdDeviation="3" flood-color="#e86f86" flood-opacity="0.28"/>
    </filter>
  </defs>
  <path d="M ${Cx} 4 L ${W - 9} 4 A 17 17 0 0 1 ${W + 8} 21 A 17 17 0 0 1 ${W - 9} 38 L ${Cx + 8} 38 L ${Cx} 46 L ${Cx - 8} 38 L 25 38 A 17 17 0 0 1 8 21 A 17 17 0 0 1 25 4 Z" fill="#e86f86" stroke="#ffffff" stroke-width="2" filter="url(#bubble-shadow)"/>
  <text x="${Cx}" y="22" fill="#ffffff" font-size="13.6" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif" font-weight="800" text-anchor="middle" dominant-baseline="middle">${escapeHtml(text)}</text>
</svg>
`.trim();

  return {
    src: 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(svg),
    width: svgW,
    height: svgH,
    anchorX: Cx,
    anchorY: 46,
  };
}

// --- map -------------------------------------------------------------------
function handleResize() {
  if (map) map.relayout();
}

function loadKakaoMap() {
  loadKakaoSdk()
    .then(() => initMap())
    .catch((err) => console.error('카카오 지도 로딩 실패:', err));
}

function initMap() {
  if (typeof kakao === 'undefined' || !kakao.maps) return;
  const container = document.getElementById('map');
  if (!container) return;
  map = initKakaoMap(container, 37.5665, 126.978, 5);
  updateMap();
}

function updateMap() {
  if (!map || sortedDetails.value.length === 0) return;

  markers.forEach((m) => m.setMap(null));
  markers = [];
  polylines.forEach((p) => p.setMap(null));
  polylines = [];
  customOverlays.forEach((o) => o.setMap(null));
  customOverlays = [];

  const bounds = new kakao.maps.LatLngBounds();
  const linePath = [];

  sortedDetails.value.forEach((detail, idx) => {
    const lat = parseFloat(detail.place.lattitude);
    const lng = parseFloat(detail.place.longtitude);
    const latlng = new kakao.maps.LatLng(lat, lng);

    linePath.push(latlng);
    bounds.extend(latlng);

    const text = `${idx + 1}. ${detail.place.name}`;
    const bubble = createBubbleSvg(text);

    const imageSize = new kakao.maps.Size(bubble.width, bubble.height);
    const imageOption = { offset: new kakao.maps.Point(bubble.anchorX, bubble.anchorY) };
    const markerImage = new kakao.maps.MarkerImage(bubble.src, imageSize, imageOption);

    const marker = new kakao.maps.Marker({
      map,
      position: latlng,
      title: detail.place.name,
      image: markerImage,
    });

    markers.push(marker);

    kakao.maps.event.addListener(marker, 'click', () => {
      focusedIndex.value = idx;
      openKakaoPlace(detail.place);
    });
  });

  if (linePath.length > 1) {
    const polyline = new kakao.maps.Polyline({
      path: linePath,
      strokeWeight: 5,
      strokeColor: '#f06f8c',
      strokeOpacity: 0.68,
      strokeStyle: 'shortdash',
    });
    polyline.setMap(map);
    polylines.push(polyline);
  }

  map.setBounds(bounds);
}

// --- stage interaction -----------------------------------------------------
function handleStageClick(place) {
  if (dragMoved) {
    dragMoved = false;
    return;
  }
  openKakaoPlace(place);
}

function openKakaoPlace(place) {
  if (!place) return;
  if (place.kakao_place_url) {
    window.open(place.kakao_place_url, '_blank', 'noopener');
    return;
  }
  const query = encodeURIComponent(`${place.name || ''} ${place.address || ''}`.trim());
  if (query) {
    window.open(`https://map.kakao.com/?q=${query}`, '_blank', 'noopener');
  }
}

// 두 좌표 간 직선거리(m). 백엔드 haversine과 동일 기준.
function haversineMeters(lat1, lon1, lat2, lon2) {
  const R = 6371000;
  const toRad = (d) => (d * Math.PI) / 180;
  const dLat = toRad(lat2 - lat1);
  const dLon = toRad(lon2 - lon1);
  const a =
    Math.sin(dLat / 2) ** 2 +
    Math.cos(toRad(lat1)) * Math.cos(toRad(lat2)) * Math.sin(dLon / 2) ** 2;
  return 2 * R * Math.asin(Math.sqrt(a));
}

// 동선 편집(추가/이동/삭제) 직후 연속 장소 간 도보 시간을 즉시 재계산해 표시한다.
function recomputeTravelTimes() {
  let prev = null;
  sortedDetails.value.forEach((d) => {
    const p = d.place;
    let t = 0;
    if (
      prev &&
      p &&
      prev.lattitude != null &&
      prev.longtitude != null &&
      p.lattitude != null &&
      p.longtitude != null
    ) {
      const m = haversineMeters(
        parseFloat(prev.lattitude),
        parseFloat(prev.longtitude),
        parseFloat(p.lattitude),
        parseFloat(p.longtitude),
      );
      t = Math.max(3, Math.floor(m / 1.11 / 60));
    }
    d.travel_time_from_prev = t;
    prev = p;
  });
}

function moveUp(idx) {
  if (idx === 0) return;
  const arr = sortedDetails.value;
  const temp = arr[idx];
  arr[idx] = arr[idx - 1];
  arr[idx - 1] = temp;
  recomputeTravelTimes();
  isModified.value = true;
  updateMap();
}

function moveDown(idx) {
  if (idx === sortedDetails.value.length - 1) return;
  const arr = sortedDetails.value;
  const temp = arr[idx];
  arr[idx] = arr[idx + 1];
  arr[idx + 1] = temp;
  recomputeTravelTimes();
  isModified.value = true;
  updateMap();
}

function reorderStage(fromIdx, toIdx) {
  if (fromIdx === null || toIdx === null || fromIdx === toIdx) return;
  if (
    fromIdx < 0 ||
    toIdx < 0 ||
    fromIdx >= sortedDetails.value.length ||
    toIdx >= sortedDetails.value.length
  )
    return;
  const [moved] = sortedDetails.value.splice(fromIdx, 1);
  sortedDetails.value.splice(toIdx, 0, moved);
  focusedIndex.value = toIdx;
  recomputeTravelTimes();
  isModified.value = true;
  updateMap();
}

function startStageDrag(idx, event) {
  if (!canEditCourse.value) return;
  draggedIndex.value = idx;
  dragOverIndex.value = idx;
  dragMoved = false;
  if (event.dataTransfer) {
    event.dataTransfer.effectAllowed = 'move';
    event.dataTransfer.setData('text/plain', String(idx));
  }
}

function overStageDrag(idx) {
  if (draggedIndex.value === null) return;
  dragOverIndex.value = idx;
  if (idx !== draggedIndex.value) dragMoved = true;
}

function dropStage(idx) {
  reorderStage(draggedIndex.value, idx);
  endStageDrag();
}

function endStageDrag() {
  draggedIndex.value = null;
  dragOverIndex.value = null;
  setTimeout(() => {
    dragMoved = false;
  }, 180);
}

function startStageTouch(idx, event) {
  if (!canEditCourse.value) return;
  draggedIndex.value = idx;
  dragOverIndex.value = idx;
  dragMoved = false;
  touchStartY = event.touches && event.touches.length ? event.touches[0].clientY : 0;
}

function moveStageTouch(event) {
  if (draggedIndex.value === null || !event.touches || !event.touches.length) return;
  const touch = event.touches[0];
  if (Math.abs(touch.clientY - touchStartY) > 8) dragMoved = true;
  const target = document.elementFromPoint(touch.clientX, touch.clientY);
  const card = target ? target.closest('.timeline-stage-card') : null;
  if (!card) return;
  const cards = Array.from(document.querySelectorAll('.timeline-stage-card'));
  const idx = cards.indexOf(card);
  if (idx >= 0) dragOverIndex.value = idx;
}

function endStageTouch() {
  if (draggedIndex.value !== null && dragOverIndex.value !== null) {
    reorderStage(draggedIndex.value, dragOverIndex.value);
  }
  endStageDrag();
}

function deleteStage(idx) {
  if (sortedDetails.value.length <= 1) {
    ui.showToast('코스에는 최소 1개의 장소가 필요합니다.');
    return;
  }
  sortedDetails.value.splice(idx, 1);
  recomputeTravelTimes();
  isModified.value = true;
  updateMap();
}

// --- AI next ---------------------------------------------------------------
// 첫 장소 주소에서 지역(앞 2토큰)을 추론한다
function inferRegion() {
  const first = sortedDetails.value[0] && sortedDetails.value[0].place;
  if (!first || !first.address) return '';
  const tokens = first.address.trim().split(/\s+/).filter(Boolean);
  return tokens.slice(0, 2).join(' ') || tokens[0] || '';
}

// 종류 칩 선택(같은 칩 다시 누르면 자동으로 해제) 후 다시 추천
function pickNextCategory(cat) {
  nextCategory.value = nextCategory.value === cat ? '' : cat;
  recommendNext();
}

// AI에게 현재 동선에 어울리는 다음 장소 후보를 요청한다
async function recommendNext() {
  if (recommending.value) return;
  recommending.value = true;
  nextSuggestions.value = [];
  try {
    const g = course.value && course.value.group;
    const groupId = g && typeof g === 'object' ? g.id : g || null;
    const data = await coursesApi.recommendNext({
      places: sortedDetails.value.map((d) => d.place),
      region: inferRegion(),
      category: nextCategory.value,
      group_id: groupId,
    });
    nextSuggestions.value = data.candidates || [];
    if (nextSuggestions.value.length === 0) ui.showToast('추천할 만한 다음 장소를 찾지 못했어요.');
  } catch (err) {
    ui.showToast(err.message || '추천을 불러오지 못했습니다.');
    console.error(err);
  } finally {
    recommending.value = false;
  }
}

// 추천 후보를 코스 끝에 추가한다
function addSuggestedPlace(place) {
  if (!place) return;
  const exists = sortedDetails.value.some((d) => {
    if (d.place.id && place.id) return d.place.id === place.id;
    return d.place.name === place.name && d.place.address === place.address;
  });
  if (!exists) {
    sortedDetails.value.push({ place, travel_time_from_prev: 0 });
    recomputeTravelTimes();
    isModified.value = true;
    updateMap();
  }
  nextSuggestions.value = nextSuggestions.value.filter((s) => s.place.id !== place.id);
}

// --- save ------------------------------------------------------------------
function openPublicSaveModal() {
  showPublicSaveModal.value = true;
}

function confirmSaveCourse(makePublic) {
  showPublicSaveModal.value = false;
  isPublicCourse.value = Boolean(makePublic);
  saveCourseEdits();
}

async function saveCourseEdits() {
  saving.value = true;
  // place 전체 dict를 보내 새로 추가된 카카오 장소도 백엔드에서 안전하게 해석되도록 한다
  const placesPayload = sortedDetails.value.map((d) => d.place);
  try {
    const data = await coursesApi.update(courseId.value, {
      places: placesPayload,
      is_public: isPublicCourse.value,
    });
    course.value = data.course;
    sortedDetails.value = JSON.parse(JSON.stringify(data.course.details));
    isPublicCourse.value = Boolean(data.course.is_public);
    isModified.value = false;
    updateMap();
    saveResultOk.value = true;
    saveResultTitle.value = '동선 저장 완료';
    saveResultMessage.value = '변경한 코스 동선이 저장되었습니다.';
    showSaveResultModal.value = true;
  } catch (err) {
    saveResultOk.value = false;
    saveResultTitle.value = '저장 실패';
    saveResultMessage.value = '저장하는 동안 문제가 발생했습니다. 잠시 후 다시 시도해주세요.';
    showSaveResultModal.value = true;
    console.error(err);
  } finally {
    saving.value = false;
  }
}

async function cloneForEdit() {
  if (!auth.authenticated) {
    ui.openModal('login');
    return;
  }
  saving.value = true;
  try {
    const data = await coursesApi.clone(courseId.value);
    window.location.href = `/courses/${data.id}/?edit=1`;
  } catch (err) {
    ui.showToast(err.message);
    console.error(err);
  } finally {
    saving.value = false;
  }
}

// --- reviews ---------------------------------------------------------------
async function submitReview() {
  if (!auth.authenticated) {
    ui.openModal('login');
    return;
  }
  if (!reviewContent.value.trim()) return;
  submittingReview.value = true;
  try {
    const newReview = await coursesApi.review({
      course_id: courseId.value,
      rating: reviewRating.value,
      content: reviewContent.value,
      is_anonymous: reviewAnonymous.value,
    });
    reviews.value.unshift(newReview);
    reviewContent.value = '';
    reviewRating.value = 5;
    auth.fetchCurrent(); // Update points counter
    ui.showToast('후기가 등록되었습니다! 1포인트가 적립되었습니다.');
  } catch (err) {
    ui.showToast('후기 등록에 실패했습니다.');
    console.error(err);
  } finally {
    submittingReview.value = false;
  }
}

// --- navigation ------------------------------------------------------------
async function goBack() {
  if (isModified.value) {
    const ok = await ui.confirm({
      title: '저장하지 않은 변경사항',
      message: '저장하지 않은 동선 변경사항이 있습니다. 나가시겠습니까?',
      confirmText: '나가기',
    });
    if (!ok) return;
  }
  const region = encodeURIComponent(course.value.llm_title.split(' ')[0]);
  const theme = course.value.theme ? course.value.theme.name : 'default';
  window.location.href = `/search/?region=${region}&theme=${theme}`;
}

async function goToPlaceSearchForAdd() {
  if (isModified.value) {
    const ok = await ui.confirm({
      title: '저장하지 않은 변경사항',
      message: '저장하지 않은 동선 변경사항이 있습니다. 장소를 추가하러 이동하시겠습니까?',
      confirmText: '이동하기',
    });
    if (!ok) return;
  }
  const firstPlace = sortedDetails.value[0] && sortedDetails.value[0].place;
  const region =
    firstPlace && firstPlace.address
      ? firstPlace.address.split(/\s+/).slice(0, 2).join(' ')
      : (course.value.llm_title || '').split(' ')[0];
  const params = new URLSearchParams({
    course_id: courseId.value,
    mode: 'add',
    region: region || '',
    theme: course.value.theme ? course.value.theme.name : 'default',
  });
  window.location.href = `/search/?${params.toString()}`;
}

// --- like ------------------------------------------------------------------
async function toggleCourseLike() {
  if (!auth.authenticated) {
    ui.openModal('login');
    return;
  }
  if (!course.value) return;
  try {
    const data = await coursesApi.toggleLike(course.value.id);
    course.value.is_liked = data.is_liked;
    course.value.like_count = data.like_count;
  } catch (err) {
    ui.showToast(err.message || '좋아요 처리에 실패했습니다.');
    console.error(err);
  }
}

// --- data load -------------------------------------------------------------
async function fetchCourse() {
  try {
    const data = await coursesApi.detail(courseId.value);
    course.value = data;
    sortedDetails.value = JSON.parse(JSON.stringify(data.details));
    reviews.value = data.reviews || [];
    canEditCourse.value = viewMode.value
      ? false
      : Boolean(data.can_edit) || editParam.value;
    isPublicCourse.value = Boolean(data.is_public);
    isModified.value = false;
    nextTick(() => {
      if (!map) {
        initMap();
      } else {
        updateMap();
      }
    });
  } catch (err) {
    console.error('Error fetching course:', err);
  }
}

function trackCourseView() {
  // 코스 상세 진입을 '구경 기록'으로 남긴다(추천 신호). 비로그인은 서버에서 무시됨.
  if (!courseId.value) return;
  coursesApi.trackView(courseId.value).catch(() => {});
}

// --- lifecycle -------------------------------------------------------------
onMounted(async () => {
  if (!auth.loaded) {
    await auth.fetchCurrent().catch(() => {});
  }
  if (auth.authenticated) {
    groups.fetchInvitations();
  }
  fetchCourse();
  trackCourseView();
  loadKakaoMap();
  window.addEventListener('resize', handleResize);
});

onBeforeUnmount(() => {
  window.removeEventListener('resize', handleResize);
});
</script>

<style scoped>
/* Course Page Layout */
.course-layout {
  display: grid;
  grid-template-columns: 1fr;
  gap: 1.5rem;
  width: 100%;
  margin-top: 1rem;
  flex-grow: 1;
}

@media (min-width: 1024px) {
  .course-layout {
    grid-template-columns: 460px 1fr;
    height: calc(100vh - 160px);
    min-height: 640px;
  }
}

.course-sidebar {
  display: flex;
  flex-direction: column;
  gap: 1.25rem;
  height: 100%;
  overflow-y: auto;
  padding-right: 0.5rem;
}

.course-sidebar::-webkit-scrollbar {
  width: 6px;
}
.course-sidebar::-webkit-scrollbar-thumb {
  background: rgba(0, 0, 0, 0.08);
  border-radius: 10px;
}

.course-map-panel {
  position: relative;
  height: 480px;
  border-radius: var(--border-radius-lg);
  overflow: hidden;
  border: 1px solid var(--glass-border);
  box-shadow: var(--glass-shadow);
  background: var(--glass-bg);
  padding: 0.5rem;
}

.map-canvas {
  width: 100%;
  height: 100%;
  border-radius: calc(var(--border-radius-lg) - 0.5rem);
  background: #e5e9f0;
}

@media (min-width: 1024px) {
  .course-map-panel {
    height: 100%;
  }
}

/* Course Summary Header Card */
.summary-header-card {
  background: var(--glass-bg);
  backdrop-filter: blur(20px);
  border: 1px solid var(--glass-border);
  box-shadow: var(--glass-shadow);
  border-radius: var(--border-radius-lg);
  padding: 1.5rem;
  display: flex;
  flex-direction: column;
  gap: 0.85rem;
}

.course-title-text {
  font-size: 1.3rem;
  font-weight: 800;
  color: var(--text-primary);
  line-height: 1.42;
  margin-bottom: 0;
}

.course-desc-text {
  font-size: 0.9rem;
  color: var(--text-secondary);
  line-height: 1.72;
  margin: 0;
}

.summary-like-row {
  margin-top: 0.25rem;
}

.course-like-btn {
  display: inline-flex;
  align-items: center;
  gap: 0.5rem;
  padding: 0.5rem 1rem 0.5rem 0.7rem;
  border-radius: 999px;
  border: 1px solid rgba(232, 111, 134, 0.22);
  background: linear-gradient(135deg, rgba(255, 248, 250, 0.96), rgba(255, 255, 255, 0.92));
  color: var(--accent-color);
  font-family: inherit;
  font-size: 0.86rem;
  font-weight: 700;
  letter-spacing: -0.01em;
  cursor: pointer;
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.9), 0 6px 14px rgba(230, 126, 148, 0.07);
  transition: transform 0.18s ease, background 0.18s ease, box-shadow 0.18s ease, border-color 0.18s ease;
}

.course-like-btn:hover {
  transform: translateY(-1px);
  border-color: rgba(232, 111, 134, 0.45);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.9), 0 10px 22px rgba(230, 126, 148, 0.16);
}

.course-like-btn:active {
  transform: translateY(0);
}

.course-like-btn .like-thumb {
  display: inline-flex;
  align-items: center;
  justify-content: center;
}

.course-like-btn .like-thumb svg {
  width: 1.15rem;
  height: 1.15rem;
  transition: transform 0.18s ease;
}

.course-like-btn .like-count {
  min-width: 1.1rem;
  padding: 0.05rem 0.4rem;
  border-radius: 999px;
  background: rgba(232, 111, 134, 0.12);
  font-size: 0.8rem;
  font-weight: 800;
  text-align: center;
  transition: background 0.18s ease, color 0.18s ease;
}

/* Active (liked) state — filled thumb, solid accent */
.course-like-btn.active {
  color: #fff;
  border-color: transparent;
  background: linear-gradient(135deg, #f08aa0, var(--accent-color));
  box-shadow: 0 8px 20px rgba(230, 126, 148, 0.32);
}

.course-like-btn.active .like-thumb svg {
  transform: scale(1.08);
}

.course-like-btn.active .like-count {
  background: rgba(255, 255, 255, 0.28);
  color: #fff;
}

/* Edit Mode Bottom Button Bar */
.editor-buttons-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 0.75rem;
  margin-top: 1rem;
}

.viewer-buttons-row {
  display: grid;
  grid-template-columns: 1fr 1.4fr;
  gap: 0.75rem;
  margin-top: 1.25rem;
  margin-bottom: 0.35rem;
}

.editor-buttons-row .btn {
  padding: 0.85rem 1.5rem;
  font-size: 0.95rem;
}

/* AI 다음 장소 추천 */
.ai-next-section {
  margin-top: 1rem;
  padding-top: 1rem;
  border-top: 1px dashed rgba(0, 0, 0, 0.08);
}

.ai-next-trigger {
  width: 100%;
}

.ai-next-hint {
  font-size: 0.78rem;
  color: var(--text-secondary);
  margin: 0.5rem 0 0;
  line-height: 1.4;
}

.ai-next-cats {
  display: flex;
  flex-wrap: wrap;
  gap: 0.4rem;
  margin-top: 0.7rem;
}

.ai-next-chip {
  padding: 0.35rem 0.8rem;
  border: 1px solid rgba(232, 111, 134, 0.3);
  border-radius: 999px;
  background: #fff;
  color: var(--text-secondary);
  font-size: 0.8rem;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.15s;
}

.ai-next-chip:hover:not(:disabled) {
  border-color: var(--accent-color);
  color: var(--accent-color);
}

.ai-next-chip.active {
  background: var(--accent-color);
  border-color: var(--accent-color);
  color: #fff;
}

.ai-next-chip:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.ai-next-loading {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.5rem;
  margin-top: 0.95rem;
}

.ai-next-progress {
  position: relative;
  width: 100%;
  height: 6px;
  border-radius: 999px;
  background: rgba(74, 154, 205, 0.12);
  overflow: hidden;
}

.ai-next-progress-bar {
  position: absolute;
  top: 0;
  left: -40%;
  height: 100%;
  width: 40%;
  border-radius: 999px;
  background: linear-gradient(90deg, rgba(74, 154, 205, 0.35), var(--accent-color));
  animation: ai-next-indeterminate 1.1s ease-in-out infinite;
}

@keyframes ai-next-indeterminate {
  0% { left: -40%; }
  100% { left: 100%; }
}

.ai-next-loading-text {
  margin: 0;
  font-size: 0.82rem;
  font-weight: 700;
  color: var(--text-secondary);
}

.ai-next-list {
  display: flex;
  flex-direction: column;
  gap: 0.6rem;
  margin-top: 0.85rem;
}

.ai-next-card {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  padding: 0.85rem 1rem;
  background: rgba(232, 111, 134, 0.06);
  border: 1px solid rgba(232, 111, 134, 0.18);
  border-radius: var(--border-radius-md);
}

.ai-next-info {
  display: flex;
  flex-direction: column;
  gap: 0.15rem;
  min-width: 0;
}

.ai-next-cat {
  font-size: 0.68rem;
  font-weight: 700;
  color: var(--accent-color);
}

.ai-next-name {
  font-size: 0.95rem;
  font-weight: 700;
  color: var(--text-primary);
  margin: 0;
}

.ai-next-addr {
  font-size: 0.74rem;
  color: var(--text-secondary);
}

.ai-next-reason {
  font-size: 0.76rem;
  color: #4a5568;
  margin-top: 0.2rem;
  line-height: 1.35;
}

.ai-next-card .btn-stage-action {
  flex-shrink: 0;
  width: auto;
  padding: 0.4rem 0.7rem;
  font-size: 0.8rem;
  font-weight: 700;
  white-space: nowrap;
  background: rgba(0, 0, 0, 0.02);
  border: none;
  cursor: pointer;
  border-radius: 999px;
  color: var(--text-secondary);
  transition: all 0.2s ease;
}

.ai-next-card .btn-stage-action:hover {
  background: rgba(74, 154, 205, 0.1);
  color: var(--accent-color);
}

/* Save result modal */
.save-result-modal {
  text-align: center;
}

.save-result-icon {
  width: 3.25rem;
  height: 3.25rem;
  margin: 0 auto 1rem;
  border-radius: 50%;
  background: linear-gradient(135deg, #fff8fa, #ffe6ea);
  color: var(--accent-color);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 1.6rem;
  font-weight: 900;
  box-shadow: 0 10px 24px rgba(230, 126, 148, 0.14);
}

.save-result-icon.error {
  background: linear-gradient(135deg, #fff8f1, #ffe2d2);
  color: #c75538;
}

.modal-actions.single {
  grid-template-columns: 1fr;
}
</style>
