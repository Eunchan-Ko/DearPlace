<template>
  <main class="app-container">
    <!-- Header (검색 페이지 전용: 모드 변경 팝오버 + 알림 포함) -->
    <header class="app-header">
      <a href="/" class="logo">
        <svg class="logo-icon animate-pulse" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <path d="M12 2a8 8 0 0 0-8 8c0 5.25 8 12 8 12s8-6.75 8-12a8 8 0 0 0-8-8z" />
          <circle cx="12" cy="10" r="3" />
        </svg>
        <span class="logo-text">DearPlace</span>
      </a>

      <div class="user-switch-bar">
        <a
          class="user-badge-mini mypage-link"
          v-if="authenticated && user"
          :href="'/' + user.username"
          title="마이페이지"
          aria-label="마이페이지로 이동"
        >
          <span class="user-avatar-mini">
            <img v-if="user.profile_image_url" :src="user.profile_image_url" alt="프로필 사진" />
            <span v-else>👤</span>
          </span>
          <span class="mypage-copy">
            <span class="mypage-label">마이페이지</span>
            <span class="mypage-username">{{ user.display_name || user.nickname || user.username }}</span>
          </span>
          <span class="header-tag points-pill">{{ user.total_points }}p</span>
        </a>
        <a
          class="notification-link"
          v-if="authenticated && invitationCount > 0"
          href="/"
          title="그룹 초대 알림"
          aria-label="그룹 초대 알림"
        >
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M4 6h16v12H4z" />
            <path d="m4 7 8 6 8-6" />
          </svg>
          <span class="notification-count">{{ invitationCount }}</span>
        </a>
        <span
          class="header-tag"
          v-if="authenticated"
          :title="isGroupMode ? '그룹이 찜한 곳을 함께 봅니다' : '내 찜은 그룹과 공유되지 않습니다'"
        >
          {{ isGroupMode ? groupIcon(activeGroup.type) + ' ' + activeGroup.name : '🧭 혼자 탐색 중' }}
        </span>
        <button class="btn-mini btn-secondary mode-switch-trigger" v-if="authenticated" @click="toggleModeChooser" title="탐색 모드 변경">모드 변경</button>
        <div class="mode-switch-popover" v-if="showModeChooser">
          <button class="mode-switch-option" @click="enterSoloModeFromSearch">
            <span class="mode-switch-icon">🧭</span>
            <span>
              <strong>혼자 탐색</strong>
              <small>내 찜만 보고 코스를 만들어요.</small>
            </span>
          </button>
          <button class="mode-switch-option" v-for="g in groupsList" :key="g.id" @click="switchSearchGroup(g.id)">
            <span class="mode-switch-icon">{{ groupIcon(g.type) }}</span>
            <span>
              <strong>{{ g.name }}</strong>
              <small>그룹 찜을 함께 봐요.</small>
            </span>
          </button>
          <a class="mode-switch-manage" href="/">그룹 관리하기</a>
        </div>
        <button class="btn-mini btn-secondary" v-if="authenticated" @click="logout">로그아웃</button>
        <template v-else>
          <button class="btn-mini btn-primary" @click="ui.openModal('login')">로그인</button>
          <a class="btn-mini btn-secondary" href="/signup/">회원가입</a>
        </template>
      </div>
    </header>

    <!-- Sidebar + Map split layout -->
    <div class="dashboard-layout">
      <!-- Left sidebar / mobile bottom sheet -->
      <BottomSheet :is-mobile="isMobile" :height="bottomSheetHeight" :map="map" @update:height="bottomSheetHeight = $event">
        <!-- Search control card -->
        <div class="search-control-card">
          <div style="margin-bottom: 0.75rem; display: flex; gap: 0.4rem; flex-wrap: wrap;">
            <span
              class="header-tag"
              style="font-size: 0.7rem; padding: 0.25rem 0.6rem; cursor: pointer; transition: all 0.2s;"
              v-for="cat in categories"
              :key="cat"
              :style="searchCategory === cat ? 'background: var(--primary-color); color: white; border-color: var(--primary-color);' : ''"
              @click="searchByCategory(cat)"
            >
              {{ cat }}
            </span>
          </div>
          <div class="search-input-wrapper">
            <input
              type="text"
              v-model="searchQuery"
              placeholder="성수동 맛집, 서면 카페 등을 검색하세요..."
              @keyup.enter="searchPlaces"
            />
            <button class="btn btn-primary" @click="searchPlaces" :disabled="searching">
              <span v-if="!searching">검색</span>
              <span v-else class="spinner" style="width: 1rem; height: 1rem; border-width: 2px;"></span>
            </button>
          </div>

          <!-- Tabs -->
          <Tabs :tabs="tabList" :model-value="activeTab" @update:model-value="activeTab = $event" />
        </div>

        <!-- Tab content: Search Results -->
        <PlaceList v-show="activeTab === 'results'" :empty="searchResults.length === 0">
          <PlaceCard
            v-for="(p, idx) in searchResults"
            :key="p.id || idx"
            :place="p"
            :focused="isFocused(p)"
            :pinned="isPinned(p)"
            @focus="focusPlace"
            @toggle-pin="togglePin"
          >
            <template #heart>
              <HeartButton :active="isHearted(p)" @toggle="toggleHeart(p)" />
            </template>
          </PlaceCard>
          <template #placeholder>
            <svg class="placeholder-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <circle cx="12" cy="12" r="10" />
              <line x1="12" y1="8" x2="12" y2="12" />
              <line x1="12" y1="16" x2="12.01" y2="16" />
            </svg>
            <p>검색 결과가 없습니다. 위에 키워드를 입력하여 장소를 검색하세요.</p>
          </template>
        </PlaceList>

        <!-- Tab content: 그룹이 찜한 곳 -->
        <PlaceList v-show="activeTab === 'group'" :empty="groupPlaces.length === 0">
          <PlaceCard
            v-for="h in groupPlaces"
            :key="(h.place.id || h.place.name) + '|' + h.place.address"
            :place="h.place"
            :focused="isFocused(h.place)"
            :pinned="isPinned(h.place)"
            :border-color="favColor(h)"
            @focus="focusPlace"
            @toggle-pin="togglePin"
          >
            <template #meta>
              <div style="display:flex; flex-wrap:wrap; gap:4px; margin-top:4px; align-items:center;">
                <span
                  class="header-tag"
                  :style="'font-size:0.65rem; padding:0.1rem 0.45rem; background:' + favColor(h) + '22; color:' + favColor(h) + '; border-color:' + favColor(h) + '55;'"
                >
                  👥 {{ h.owners.length }}명이 찜
                </span>
                <span v-for="o in h.owners" :key="o.id" class="header-tag" style="font-size:0.65rem; padding:0.1rem 0.45rem;">
                  {{ o.display_name || o.nickname || o.username }}{{ o.id === (user && user.id) ? ' (나)' : '' }}
                </span>
              </div>
            </template>
            <template #heart>
              <button
                class="heart-button"
                :class="{ active: h.is_mine }"
                @click.stop="toggleHeart(h.place)"
                :title="h.is_mine ? '내 그룹 찜 빼기' : '나도 이 그룹 찜에 추가'"
              >
                <svg style="width: 1.1rem; height: 1.1rem;" viewBox="0 0 24 24" :fill="h.is_mine ? 'currentColor' : 'none'" stroke="currentColor" stroke-width="2">
                  <path d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78l1.06 1.06L12 21.23l7.78-7.78 1.06-1.06a5.5 5.5 0 0 0 0-7.78z" />
                </svg>
              </button>
            </template>
          </PlaceCard>
          <template #placeholder>
            <svg class="placeholder-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <path d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78l1.06 1.06L12 21.23l7.78-7.78 1.06-1.06a5.5 5.5 0 0 0 0-7.78z" />
            </svg>
            <p>아직 그룹이 찜한 곳이 없어요. 장소를 검색하거나 '내가 찜한 곳'에서 하트를 눌러 그룹 찜에 추가해 보세요!</p>
          </template>
        </PlaceList>

        <!-- Tab content: 내가 찜한 곳 -->
        <div class="places-list-shell" v-show="activeTab === 'hearts'">
          <p
            v-if="isGroupMode && heartedPlaces.length"
            style="font-size:0.72rem; color:var(--text-secondary); padding:0.25rem 0.4rem 0.5rem; margin:0;"
          >
            개인 찜은 그룹과 공유되지 않아요. 버튼을 눌러 이 장소를 그룹 찜에 추가할 수 있어요.
          </p>
          <PlaceList :empty="heartedPlaces.length === 0">
            <PlaceCard
              v-for="h in heartedPlaces"
              :key="h.id"
              :place="h.place"
              :focused="isFocused(h.place)"
              :pinned="isPinned(h.place)"
              border-color="#FF4D6D"
              @focus="focusPlace"
              @toggle-pin="togglePin"
            >
              <template #meta>
                <span
                  v-if="isGroupMode && isHearted(h.place)"
                  class="header-tag"
                  style="font-size:0.65rem; padding:0.1rem 0.45rem; margin-top:4px; display:inline-block; color:#2b8a3e; border-color:#b2f2bb; background:#ebfbee;"
                >✓ 그룹 찜에 추가됨</span>
              </template>
              <template #heart>
                <!-- 그룹 모드: 그룹 찜에 추가/빼기 / 솔로 모드: 개인 찜 취소 -->
                <button
                  v-if="isGroupMode"
                  class="heart-button group-heart-button"
                  :class="{ active: isHearted(h.place) }"
                  @click.stop="toggleHeart(h.place)"
                  :title="isHearted(h.place) ? '그룹 찜 빼기' : '그룹 찜 추가'"
                >
                  {{ isHearted(h.place) ? '그룹에서 빼기' : '＋ 그룹에 추가' }}
                </button>
                <button v-else class="heart-button active" @click.stop="toggleHeart(h.place)" title="찜 취소">
                  <svg style="width: 1.1rem; height: 1.1rem;" viewBox="0 0 24 24" fill="currentColor" stroke="currentColor" stroke-width="2">
                    <path d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78l1.06 1.06L12 21.23l7.78-7.78 1.06-1.06a5.5 5.5 0 0 0 0-7.78z" />
                  </svg>
                </button>
              </template>
            </PlaceCard>
            <template #placeholder>
              <svg class="placeholder-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78l1.06 1.06L12 21.23l7.78-7.78 1.06-1.06a5.5 5.5 0 0 0 0-7.78z" />
              </svg>
              <p v-if="isGroupMode">개인 찜 목록이 비어 있어요. 혼자 가기 모드에서 나만의 위시리스트를 모아 두면 여기에서 그룹 찜으로 추가할 수 있어요.</p>
              <p v-else>찜한 장소가 없습니다. 하트를 눌러 나만의 위시리스트를 만들어 보세요!</p>
            </template>
          </PlaceList>
        </div>

        <!-- Tab content: 오늘의픽 -->
        <PlaceList v-show="activeTab === 'pins'" :empty="pinnedPlaces.length === 0">
          <PlaceCard
            v-for="(p, idx) in pinnedPlaces"
            :key="p.id || idx"
            :place="p"
            :focused="isFocused(p)"
            :pinned="isPinned(p)"
            @focus="focusPlace"
            @toggle-pin="togglePin"
          >
            <template #heart>
              <HeartButton :active="isHearted(p)" @toggle="toggleHeart(p)" />
            </template>
          </PlaceCard>
          <template #placeholder>
            <svg class="placeholder-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z"></path>
              <circle cx="12" cy="10" r="3"></circle>
            </svg>
            <p>오늘의 픽 장소가 없습니다. 검색이나 찜 목록에서 📍 버튼을 눌러 코스 생성에 포함할 장소를 선택해주세요.</p>
          </template>
        </PlaceList>

        <!-- AI course builder kick widget -->
        <div class="ai-trigger-card course-action-card" v-if="canShowCourseActions">
          <div class="ai-trigger-title">
            <span>✨ 코스 만들기</span>
          </div>
          <p class="ai-trigger-desc">
            오늘의 픽을 핵심 장소로 삼아 코스를 완성하세요. AI에게 맡기거나, 직접 동선을 짤 수 있어요.
          </p>
          <div class="course-action-buttons">
            <button v-if="courseIdForAdd" class="btn btn-primary" @click="generateCourse" :disabled="generating || !canGenerateCourse">
              <span v-if="!generating">코스에 추가하기</span>
              <span v-else class="spinner" style="width: 1.25rem; height: 1.25rem; border-width: 2px;"></span>
            </button>
            <button v-else class="btn btn-primary" @click="openBuilderModal" :disabled="!canGenerateCourse">
              코스 만들기
            </button>
            <button type="button" class="btn btn-secondary" @click="goBack">돌아가기</button>
          </div>
        </div>
      </BottomSheet>

      <!-- 코스 만들기 분기 모달 -->
      <div class="modal-overlay" v-if="showBuilderModal" @click.self="!generatingCourse && (showBuilderModal = false)">
        <div class="modal-content fade-in survey-modal">
          <!-- 생성 중 로딩 화면 -->
          <div v-if="generatingCourse" class="survey-loading">
            <div class="spinner big"></div>
            <p class="loading-title">AI가 코스를 만들고 있어요</p>
            <p class="loading-msg">{{ aiLoadingMessages[aiLoadingIndex] }}</p>
            <p class="loading-summary">{{ resolvedRegion || '오늘의 픽' }}{{ meetingTime ? ' · ' + meetingTime : '' }}{{ selectedMeals.length ? ' · ' + selectedMeals.join(', ') : '' }}</p>
          </div>

          <template v-else>
            <!-- Step 0: AI vs 직접 선택 -->
            <div v-if="builderStep === 'choose'" class="survey-step">
              <h3 class="modal-title">어떻게 코스를 만들까요?</h3>
              <p class="modal-desc">{{ isGroupMode ? groupIcon(activeGroup.type) + ' ' + activeGroup.name + ' 그룹으로 함께 만드는 코스예요.' : '🧭 혼자 즐기는 코스를 만들어요.' }}</p>
              <div class="builder-choice-grid">
                <button class="builder-choice-card" @click="chooseAiPath">
                  <span class="builder-choice-emoji">✨</span>
                  <span class="builder-choice-title">AI 코스 생성</span>
                  <span class="builder-choice-desc">몇 가지만 답하면 AI가 오늘의 픽과 {{ isGroupMode ? '그룹 찜' : '내 찜' }}을 엮어 동선을 완성해요.</span>
                </button>
                <button class="builder-choice-card" @click="startManualPath" :disabled="generatingCourse">
                  <span class="builder-choice-emoji">🗺️</span>
                  <span class="builder-choice-title">직접 코스 생성</span>
                  <span class="builder-choice-desc">내가 직접 순서를 짜고, 필요할 때 AI에게 다음 장소를 추천받아요.</span>
                </button>
              </div>
              <div class="modal-actions" style="margin-top: 1.5rem;">
                <button class="btn btn-secondary" @click="showBuilderModal = false">닫기</button>
              </div>
            </div>

            <!-- Step AI: 설문 -->
            <div v-else-if="builderStep === 'ai'" class="survey-step">
              <h3 class="modal-title">AI 코스 설문</h3>
              <p class="modal-desc">{{ resolvedRegion ? resolvedRegion + ' 근처로 코스를 구성해요.' : '오늘의 픽 위치를 기준으로 코스를 구성해요.' }}</p>

              <div class="input-group" style="margin-top: 1rem;">
                <label>몇 시에 만나나요?</label>
                <TimePicker v-model="meetingTime" label="" />
              </div>

              <div class="input-group" style="margin-top: 1rem;">
                <label>함께할 식사를 골라주세요 (선택)</label>
                <div class="theme-options" style="flex-wrap: wrap; gap: 0.5rem;">
                  <div
                    v-for="meal in availableMeals"
                    :key="meal.value"
                    class="theme-option"
                    :class="{ active: selectedMeals.includes(meal.value) }"
                    @click="toggleMeal(meal.value)"
                  >
                    <span>{{ meal.label }}</span>
                  </div>
                </div>
                <p v-if="availableMeals.length === 0" class="modal-desc" style="margin-top: 0.5rem;">선택하신 시간 이후의 식사가 없어요.</p>
              </div>

              <div class="input-group" style="margin-top: 1rem;">
                <label>중간에 명소·산책 장소를 넣을까요?</label>
                <div class="theme-options" style="gap: 0.5rem;">
                  <div class="theme-option" :class="{ active: addAttractionWalk }" @click="addAttractionWalk = true"><span>네, 넣어주세요</span></div>
                  <div class="theme-option" :class="{ active: !addAttractionWalk }" @click="addAttractionWalk = false"><span>식사 위주로</span></div>
                </div>
              </div>

              <div class="input-group" style="margin-top: 1rem;" v-if="!isGroupMode">
                <label>누구와 함께하나요? (선택)</label>
                <div class="theme-options" style="flex-wrap: wrap; gap: 0.5rem;">
                  <div
                    v-for="pt in peopleTypes"
                    :key="pt"
                    class="theme-option"
                    :class="{ active: peopleType === pt }"
                    @click="peopleType = pt"
                  >
                    <span>{{ pt }}</span>
                  </div>
                </div>
              </div>

              <div class="modal-actions" style="margin-top: 1.5rem;">
                <button class="btn btn-secondary" @click="builderStep = 'choose'">이전</button>
                <button class="btn btn-primary" @click="submitAiCourse">코스 만들기</button>
              </div>
            </div>
          </template>
        </div>
      </div>

      <!-- Right map view panel -->
      <div class="map-view-panel" style="position: relative;">
        <div id="map" class="map-canvas"></div>

        <!-- 내 찜 표시 토글 + 색상 범례 -->
        <div v-if="authenticated" style="position: absolute; top: 1rem; right: 1rem; z-index: 20; display: flex; flex-direction: column; gap: 0.5rem; align-items: flex-end;">
          <button
            @click="toggleMyFavorites"
            :title="showMyFavorites ? '내가 찜한 곳 숨기기' : '내가 찜한 곳 보기'"
            style="background: white; border: 1px solid #eee; border-radius: 50%; width: 42px; height: 42px; box-shadow: 0 2px 8px rgba(0,0,0,0.15); cursor: pointer; display: flex; align-items: center; justify-content: center; padding: 0;"
          >
            <svg width="22" height="22" viewBox="0 0 24 24" :fill="showMyFavorites ? '#FF4D6D' : 'none'" stroke="#FF4D6D" stroke-width="2">
              <path d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78l1.06 1.06L12 21.23l7.78-7.78 1.06-1.06a5.5 5.5 0 0 0 0-7.78z" />
            </svg>
          </button>
          <div style="background: white; border: 1px solid #eee; border-radius: 10px; box-shadow: 0 2px 8px rgba(0,0,0,0.12); padding: 0.5rem 0.65rem; font-size: 0.7rem; line-height: 1.7; color: var(--text-secondary);">
            <div style="display:flex; align-items:center; gap:6px;"><span style="width:11px; height:11px; border-radius:50%; background:#FF8FB3; display:inline-block;"></span> 내가 찜한 곳</div>
            <template v-if="isGroupMode">
              <div style="display:flex; align-items:center; gap:6px;"><span style="width:11px; height:11px; border-radius:50%; background:#FF8FB3; display:inline-block;"></span> 1명이 찜</div>
              <div style="display:flex; align-items:center; gap:6px;"><span style="width:11px; height:11px; border-radius:50%; background:#FFC978; display:inline-block;"></span> 2명이 찜</div>
              <div style="display:flex; align-items:center; gap:6px;"><span style="width:11px; height:11px; border-radius:50%; background:#8EE6CF; display:inline-block;"></span> 3명이 찜</div>
              <div style="display:flex; align-items:center; gap:6px;"><span style="width:11px; height:11px; border-radius:50%; background:#C9B6FF; display:inline-block;"></span> 4명+ 찜</div>
              <div style="display:flex; align-items:center; gap:6px; margin-top:2px; border-top:1px dashed #eee; padding-top:3px;">♥ 채움 = 내가 포함</div>
            </template>
          </div>
        </div>

        <!-- 현 지도에서 재검색 버튼 -->
        <div v-show="showReSearchBtn" style="position: absolute; top: 1rem; left: 50%; transform: translateX(-50%); z-index: 20;">
          <button
            class="btn"
            style="background: white; color: var(--primary-color); border: 1px solid var(--primary-color); border-radius: 20px; padding: 0.5rem 1rem; box-shadow: 0 2px 8px rgba(0,0,0,0.15); font-size: 0.9rem; font-weight: 600; cursor: pointer; display: flex; align-items: center; gap: 0.4rem;"
            @click="searchInCurrentBounds"
          >
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <path d="M21.5 2v6h-6M21.34 15.57a10 10 0 1 1-.59-9.5l3.12 1.93" />
            </svg>
            현 지도에서 검색
          </button>
        </div>
      </div>
    </div>
  </main>
</template>

<script setup>
import { ref, shallowRef, computed, watch, onMounted, onBeforeUnmount, nextTick } from 'vue';
import { useRoute } from 'vue-router';
import { placesApi } from '@/api/places';
import { coursesApi } from '@/api/courses';
import { groupsApi } from '@/api/groups';
import { api } from '@/api/client';
import { useAuthStore } from '@/stores/auth';
import { useGroupsStore } from '@/stores/groups';
import { useUiStore } from '@/stores/ui';
import TimePicker from '@/components/common/TimePicker.vue';
import {
  loadKakaoSdk,
  initKakaoMap,
  panToPlaceWithOffset,
  createMarker,
  adjustMapBounds,
} from '@/composables/useKakaoMap';
import BottomSheet from '@/components/common/BottomSheet.vue';
import Tabs from '@/components/common/Tabs.vue';
import PlaceList from '@/components/place/PlaceList.vue';
import PlaceCard from '@/components/place/PlaceCard.vue';
import HeartButton from '@/components/place/HeartButton.vue';

// ── 상수 (landing/search.js와 동일) ────────────────────────────
const MEAL_OPTIONS = [
  { value: '아침', label: '🍳 아침', startHour: 6, endHour: 10 },
  { value: '브런치', label: '🥐 브런치', startHour: 10, endHour: 13 },
  { value: '점심', label: '🍚 점심', startHour: 11, endHour: 15 },
  { value: '저녁', label: '🍽️ 저녁', startHour: 17, endHour: 21 },
  { value: '야식', label: '🍜 야식', startHour: 21, endHour: 26 },
];
const PEOPLE_TYPES = ['연인', '친구', '가족', '직장 동료', '혼자', '모임/단체'];
const GROUP_TYPE_PEOPLE = { couple: '연인', friends: '친구', family: '가족' };
const GROUP_TYPE_ICON = { couple: '💑', friends: '👥', family: '👨‍👩‍👧‍👦' };

const route = useRoute();
const auth = useAuthStore();
const groupsStore = useGroupsStore();
const ui = useUiStore();

// ── 상태 ───────────────────────────────────────────────────────
const user = ref(null);
const authenticated = ref(false);
const activeGroup = ref(null);
const isSoloMode = ref(false);
const invitationCount = ref(0);

const region = ref('');
const theme = ref('default');
const courseIdForAdd = ref(null);
const searchQuery = ref('');
const searching = ref(false);
const activeTab = ref('results');

const searchResults = ref([]);
const heartedPlaces = ref([]);
const groupPlaces = ref([]);
const pinnedPlaces = ref([]);
const focusedPlace = ref(null);

const groupsList = ref([]);
const showMyFavorites = ref(true);
const showModeChooser = ref(false);

const categories = ['음식점', '카페', '요리주점', '전시', '액티비티'];
const searchCategory = ref('');
const showReSearchBtn = ref(false);

const generating = ref(false);

const isMobile = ref(false);
const bottomSheetHeight = ref(0);

// 코스 만들기 분기/설문 상태
const showBuilderModal = ref(false);
const builderStep = ref('choose');
const meetingTime = ref('');
const selectedMeals = ref([]);
const addAttractionWalk = ref(true);
const peopleType = ref('');
const generatingCourse = ref(false);
const aiLoadingMessages = [
  '가고 싶은 동네의 장소들을 모으고 있어요...',
  '취향에 맞는 동선을 짜는 중이에요...',
  '거리와 평점을 확인하고 있어요...',
  '거의 다 됐어요!',
];
const aiLoadingIndex = ref(0);
let _aiLoadingTimer = null;

// 카카오 지도: 카카오 Map 인스턴스를 deep ref(reactive 프록시)로 감싸면 카카오 내부의
// 식별자 기반 조회가 깨져 "Cannot read properties of null (reading 'b')"가 발생한다.
// shallowRef로 보관해 :map 바인딩 반응성은 유지하면서 인스턴스 자체는 raw로 둔다.
const map = shallowRef(null);
let markers = [];
let customOverlays = [];
let _groupPollTimer = null;
let _onGroupFocus = null;

// ── computed ───────────────────────────────────────────────────
const isGroupMode = computed(() => Boolean(activeGroup.value) && !isSoloMode.value);
const peopleTypes = computed(() => PEOPLE_TYPES);

const tabList = computed(() => {
  const tabs = [{ key: 'results', label: `검색 결과 (${searchResults.value.length})` }];
  if (isGroupMode.value) tabs.push({ key: 'group', label: `그룹이 찜한 곳 (${groupPlaces.value.length})` });
  tabs.push({ key: 'hearts', label: `내가 찜한 곳 (${heartedPlaces.value.length})` });
  tabs.push({ key: 'pins', label: `오늘의픽 (${pinnedPlaces.value.length})` });
  return tabs;
});

const canShowCourseActions = computed(() => {
  if (!isGroupMode.value) return pinnedPlaces.value.length > 0;
  return Boolean(region.value) || pinnedPlaces.value.length > 0;
});
const canGenerateCourse = computed(() => {
  if (courseIdForAdd.value) return pinnedPlaces.value.length > 0;
  if (!isGroupMode.value) return pinnedPlaces.value.length > 0;
  return Boolean(region.value) || pinnedPlaces.value.length > 0;
});

const meetingHour = computed(() => {
  if (!meetingTime.value) return null;
  const h = parseInt(meetingTime.value.split(':')[0], 10);
  return isNaN(h) ? null : h;
});
const availableMeals = computed(() => {
  if (meetingHour.value === null) return MEAL_OPTIONS;
  return MEAL_OPTIONS.filter((m) => m.endHour >= meetingHour.value);
});
const resolvedRegion = computed(() => region.value || inferRegionFromPinnedPlaces());

watch(meetingTime, () => {
  const allowed = availableMeals.value.map((m) => m.value);
  selectedMeals.value = selectedMeals.value.filter((v) => allowed.includes(v));
});

// 그룹 모드 토글 시 그룹 데이터/폴링 정리
watch(isGroupMode, (on) => {
  if (!authenticated.value) return;
  if (on) {
    loadGroupHearts();
    startGroupPolling();
  } else {
    groupPlaces.value = [];
    stopGroupPolling();
    if (activeTab.value === 'group') activeTab.value = 'results';
  }
});

// ── lifecycle ──────────────────────────────────────────────────
onMounted(() => {
  const urlParams = new URLSearchParams(window.location.search);
  region.value = urlParams.get('region') || '';
  theme.value = urlParams.get('theme') || 'default';
  courseIdForAdd.value = urlParams.get('course_id');
  searchQuery.value = region.value ? `${region.value} 맛집` : '';
  handleSocialLoginError(urlParams);

  checkMobile();
  window.addEventListener('resize', checkMobile);

  loadUserData();
  loadKakaoMap();
});

onBeforeUnmount(() => {
  window.removeEventListener('resize', checkMobile);
  stopGroupPolling();
  if (_aiLoadingTimer) clearInterval(_aiLoadingTimer);
});

// ── 메서드 ─────────────────────────────────────────────────────
function groupIcon(type) {
  return GROUP_TYPE_ICON[type] || '👥';
}

function handleSocialLoginError(urlParams) {
  const socialError = urlParams.get('social_error');
  if (!socialError) return;
  // 소셜 로그인 에러 시 전역 로그인 모달을 연다 (메시지는 토스트로 안내)
  const messages = {
    google_config: 'Google OAuth 설정이 필요합니다. GOOGLE_CLIENT_ID와 GOOGLE_CLIENT_SECRET을 .env에 설정해주세요.',
    kakao_config: 'Kakao OAuth 설정이 필요합니다. KAKAO_REST_API_KEY를 .env에 설정해주세요.',
    google: 'Google 로그인에 실패했습니다. 다시 시도해주세요.',
    kakao: 'Kakao 로그인에 실패했습니다. 다시 시도해주세요.',
  };
  const detail = urlParams.get('social_error_detail');
  const msg = detail
    ? `${messages[socialError] || '소셜 로그인에 실패했습니다.'} (${detail})`
    : messages[socialError] || '소셜 로그인에 실패했습니다.';
  ui.showToast(msg);
  ui.openModal('login');
  urlParams.delete('social_error');
  urlParams.delete('social_error_detail');
  const query = urlParams.toString();
  window.history.replaceState({}, '', `${window.location.pathname}${query ? `?${query}` : ''}`);
}

async function loadUserData() {
  try {
    const data = await auth.fetchCurrent();
    user.value = data.user;
    authenticated.value = !!data.authenticated;
    activeGroup.value = data.active_group || null;
    isSoloMode.value = Boolean(data.solo);
    if (authenticated.value) fetchInvitationCount();
    else invitationCount.value = 0;

    if (authenticated.value) {
      loadHearts();
      if (isGroupMode.value) {
        loadGroupHearts();
        startGroupPolling();
        if (activeTab.value === 'results' && !searchResults.value.length) activeTab.value = 'group';
      } else {
        groupPlaces.value = [];
        stopGroupPolling();
      }
    } else {
      heartedPlaces.value = [];
      groupPlaces.value = [];
      stopGroupPolling();
      updateMarkers(true);
    }
  } catch (e) {
    console.error('Error loading user data:', e);
  }
}

function reloadFavorites() {
  if (isGroupMode.value) loadGroupHearts();
  else loadHearts();
}

async function fetchInvitationCount() {
  try {
    const data = await groupsApi.invitations();
    invitationCount.value = (data.invitations || []).length;
  } catch (e) {
    console.error('Error loading invitations:', e);
  }
}

async function fetchGroupsForModeChooser() {
  if (!authenticated.value) return;
  try {
    const data = await groupsApi.list();
    groupsList.value = Array.isArray(data) ? data : data.groups || [];
  } catch (e) {
    console.error('Error loading groups:', e);
  }
}

async function toggleModeChooser() {
  if (!authenticated.value) {
    ui.openModal('login');
    return;
  }
  showModeChooser.value = !showModeChooser.value;
  if (showModeChooser.value) await fetchGroupsForModeChooser();
}

async function switchSearchGroup(groupId) {
  if (!groupId) return;
  try {
    await groupsApi.switch(groupId);
    showModeChooser.value = false;
    await loadUserData();
  } catch (e) {
    console.error('Error switching group:', e);
  }
}

async function enterSoloModeFromSearch() {
  try {
    await groupsApi.solo();
    showModeChooser.value = false;
    await loadUserData();
  } catch (e) {
    console.error('Error entering solo mode:', e);
  }
}

async function loadHearts() {
  try {
    // 항상 개인 찜(active_group=None)만 가져온다.
    // placesApi.hearts()는 ?personal=1 을 붙이지 못하므로 client.api로 직접 호출.
    heartedPlaces.value = await api.get('/places/hearts/?personal=1');
    updateMarkers(true);
  } catch (e) {
    console.error('Error loading hearts:', e);
  }
}

async function loadGroupHearts() {
  try {
    groupPlaces.value = await placesApi.groupHearts();
    updateMarkers(true);
  } catch (e) {
    console.error('Error loading group hearts:', e);
  }
}

function startGroupPolling() {
  if (_groupPollTimer) return;
  _groupPollTimer = setInterval(() => {
    if (document.visibilityState === 'visible' && isGroupMode.value) loadGroupHearts();
  }, 15000);
  if (!_onGroupFocus) {
    _onGroupFocus = () => {
      if (document.visibilityState === 'visible' && isGroupMode.value) loadGroupHearts();
    };
    document.addEventListener('visibilitychange', _onGroupFocus);
    window.addEventListener('focus', _onGroupFocus);
  }
}

function stopGroupPolling() {
  if (_groupPollTimer) {
    clearInterval(_groupPollTimer);
    _groupPollTimer = null;
  }
  if (_onGroupFocus) {
    document.removeEventListener('visibilitychange', _onGroupFocus);
    window.removeEventListener('focus', _onGroupFocus);
    _onGroupFocus = null;
  }
}

async function logout() {
  try {
    await auth.logout();
    authenticated.value = false;
    user.value = null;
    heartedPlaces.value = [];
    groupPlaces.value = [];
    pinnedPlaces.value = [];
    updateMarkers(true);
    loadUserData();
  } catch (err) {
    console.error('Logout failed:', err);
  }
}

function goBack() {
  if (window.history.length > 1) {
    window.history.back();
    return;
  }
  window.location.href = '/';
}

function inferRegionFromPinnedPlaces() {
  const firstPlace = pinnedPlaces.value.find((p) => p.address);
  if (!firstPlace) return '';
  const tokens = firstPlace.address.trim().split(/\s+/).filter(Boolean);
  return tokens.slice(0, 2).join(' ') || tokens[0] || '';
}

// ── 모바일/바텀시트 ────────────────────────────────────────────
function checkMobile() {
  const mobile = window.innerWidth < 1024;
  isMobile.value = mobile;
  if (!mobile) {
    bottomSheetHeight.value = 0;
  } else if (bottomSheetHeight.value === 0) {
    bottomSheetHeight.value = Math.round(window.innerHeight * 0.45);
  }
  nextTick(() => {
    if (map.value) map.value.relayout();
  });
}

// ── 지도 초기화 ────────────────────────────────────────────────
async function loadKakaoMap() {
  try {
    await loadKakaoSdk();
    initMap();
  } catch (e) {
    console.error('카카오 지도 로딩 실패:', e);
  }
}

function initMap() {
  map.value = initKakaoMap('map', 37.5665, 126.978, 5);

  kakao.maps.event.addListener(map.value, 'dragend', () => {
    if (searchQuery.value) showReSearchBtn.value = true;
  });
  kakao.maps.event.addListener(map.value, 'zoom_changed', () => {
    if (searchQuery.value) showReSearchBtn.value = true;
  });

  if (searchQuery.value) searchPlaces();
}

// ── 검색 ───────────────────────────────────────────────────────
function searchByCategory(cat) {
  searchCategory.value = cat;
  searchQuery.value = region.value ? `${region.value} ${cat}` : cat;
  searchInCurrentBounds();
}

// 카카오 키워드 검색(페이지당 15개)을 최대 3페이지(=45개)까지 모은다.
function runKeywordSearch(options, focusFirst) {
  if (!searchQuery.value.trim()) return;
  searching.value = true;
  showReSearchBtn.value = false;

  const ps = new kakao.maps.services.Places();
  const MAX_PAGES = 3;
  let collected = [];

  const handle = (data, status, pagination) => {
    if (status === kakao.maps.services.Status.OK) {
      collected = collected.concat(
        data.map((item) => ({
          id: 'kakao_' + item.id,
          name: item.place_name,
          address: item.road_address_name || item.address_name,
          phone: item.phone,
          category: item.category_name,
          lattitude: item.y,
          longtitude: item.x,
          url: item.place_url,
        })),
      );
      if (pagination && pagination.hasNextPage && pagination.current < MAX_PAGES) {
        pagination.nextPage();
        return;
      }
      searching.value = false;
      searchResults.value = collected;
      activeTab.value = 'results';
      updateMarkers(!focusFirst);
      if (focusFirst && searchResults.value.length > 0) focusPlace(searchResults.value[0]);
    } else if (status === kakao.maps.services.Status.ZERO_RESULT) {
      searching.value = false;
      searchResults.value = [];
      updateMarkers(true);
      ui.showToast(options && options.useMapBounds ? '현 지도 영역 내에 검색 결과가 없습니다.' : '검색 결과가 존재하지 않습니다.');
    } else {
      searching.value = false;
      ui.showToast('검색 중 오류가 발생했습니다.');
    }
  };

  ps.keywordSearch(searchQuery.value, handle, options || {});
}

function searchInCurrentBounds() {
  runKeywordSearch({ bounds: map.value.getBounds(), useMapBounds: true }, false);
}

function searchPlaces() {
  runKeywordSearch({}, true);
}

// ── 하트/핀 토글 ───────────────────────────────────────────────
async function toggleHeart(place) {
  if (!authenticated.value) {
    ui.openModal('login');
    return;
  }
  try {
    await placesApi.toggleHeart(place);
    reloadFavorites();
  } catch (e) {
    console.error('Error toggling heart:', e);
  }
}

function _samePlace(a, b) {
  if (!a || !b) return false;
  if (a.id && b.id && !String(a.id).startsWith('kakao_') && !String(b.id).startsWith('kakao_')) {
    return a.id === b.id;
  }
  return a.name === b.name && a.address === b.address;
}

function isHearted(place) {
  // 그룹 모드에서는 내 기여(is_mine)만 활성으로 본다
  const mine = isGroupMode.value
    ? groupPlaces.value.filter((c) => c.is_mine).map((c) => c.place)
    : heartedPlaces.value.map((h) => h.place);
  return mine.some((p) => _samePlace(p, place));
}

function isGroupPlace(place) {
  return groupPlaces.value.some((c) => _samePlace(c.place, place));
}

// 찜한 사람 수(인기도)별 대표 색 — 'N명이 찜' 뱃지와 일치
function favColor(entry) {
  const count = entry && entry.owners ? entry.owners.length : 0;
  const palette = ['#FF8FB3', '#FFC978', '#8EE6CF', '#C9B6FF'];
  return palette[Math.min(Math.max(count, 1), 4) - 1];
}

function toggleMyFavorites() {
  showMyFavorites.value = !showMyFavorites.value;
  updateMarkers(true);
}

function togglePin(place) {
  const index = pinnedPlaces.value.findIndex((p) => {
    if (p.id && place.id && !String(p.id).startsWith('kakao_') && !String(place.id).startsWith('kakao_')) {
      return p.id === place.id;
    }
    return p.name === place.name && p.address === place.address;
  });
  if (index > -1) pinnedPlaces.value.splice(index, 1);
  else pinnedPlaces.value.push(place);
  updateMarkers(true);
}

function isPinned(place) {
  return pinnedPlaces.value.some((p) => {
    if (p.id && place.id && !String(p.id).startsWith('kakao_') && !String(place.id).startsWith('kakao_')) {
      return p.id === place.id;
    }
    return p.name === place.name && p.address === place.address;
  });
}

function isFocused(place) {
  const f = focusedPlace.value;
  if (!f) return false;
  if (f.id && place.id && !String(f.id).startsWith('kakao_') && !String(place.id).startsWith('kakao_')) {
    return f.id === place.id;
  }
  return f.name === place.name && f.address === place.address;
}

// ── 포커스 + 상세 오버레이 ─────────────────────────────────────
function focusPlace(place) {
  if (!map.value) return;
  focusedPlace.value = place;
  panToPlaceWithOffset(map.value, place, isMobile.value, bottomSheetHeight.value, false);

  customOverlays.forEach((o) => o.setMap(null));
  customOverlays = [];
  showDetailOverlay(place);

  const matchPlace = (p) => {
    if (p.id && place.id && !String(p.id).startsWith('kakao_') && !String(place.id).startsWith('kakao_')) return p.id === place.id;
    return p.name === place.name && p.address === place.address;
  };

  let existsInCurrentTab = false;
  if (activeTab.value === 'results') existsInCurrentTab = searchResults.value.some(matchPlace);
  else if (activeTab.value === 'group') existsInCurrentTab = groupPlaces.value.some((c) => matchPlace(c.place));
  else if (activeTab.value === 'hearts') existsInCurrentTab = heartedPlaces.value.some((h) => matchPlace(h.place));
  else if (activeTab.value === 'pins') existsInCurrentTab = pinnedPlaces.value.some(matchPlace);

  if (!existsInCurrentTab) {
    if (searchResults.value.some(matchPlace)) activeTab.value = 'results';
    else if (isGroupMode.value && groupPlaces.value.some((c) => matchPlace(c.place))) activeTab.value = 'group';
    else if (heartedPlaces.value.some((h) => matchPlace(h.place))) activeTab.value = 'hearts';
    else if (pinnedPlaces.value.some(matchPlace)) activeTab.value = 'pins';
  }

  nextTick(() => {
    setTimeout(() => {
      const targetItem = Array.from(document.querySelectorAll('.place-item')).find((item) => {
        const titleEl = item.querySelector('.place-title');
        const isVisible = item.offsetParent !== null;
        return isVisible && titleEl && titleEl.textContent.trim() === place.name;
      });
      if (targetItem) {
        const container = targetItem.closest('.sidebar-panel');
        if (container) {
          const containerRect = container.getBoundingClientRect();
          const itemRect = targetItem.getBoundingClientRect();
          const relativeTop = itemRect.top - containerRect.top + container.scrollTop;
          const targetScrollTop = relativeTop - container.clientHeight / 2 + itemRect.height / 2;
          container.scrollTo({ top: targetScrollTop, behavior: 'smooth' });
        }
      }
    }, 10);
  });
}

async function showDetailOverlay(place) {
  // null/undefined는 "아직 평점 조회 전"을 의미하므로 그대로 보존한다 (실제 0.0점과 구분)
  const parseRating = (v) => (v === null || v === undefined || v === '' ? null : parseFloat(v));
  let ratingAvg = parseRating(place.rating_avg);
  let displayUrl = place.url || place.kakao_place_url;

  try {
    const data = await placesApi.rating({
      name: place.name,
      address: place.address,
      category: place.category || '',
      lattitude: place.lattitude,
      longtitude: place.longtitude,
      kakao_place_url: place.url || place.kakao_place_url || '',
    });
    ratingAvg = parseRating(data.rating_avg);
    if (data.kakao_place_url) displayUrl = data.kakao_place_url;
  } catch (e) {
    console.error('Failed to query place rating:', e);
  }

  const lat = parseFloat(place.lattitude);
  const lng = parseFloat(place.longtitude);
  const latlng = new kakao.maps.LatLng(lat, lng);

  let ratingHtml = '';
  if (ratingAvg !== null && !isNaN(ratingAvg)) {
    ratingHtml = `<div class="overlay-rating"><span>⭐ ${ratingAvg.toFixed(1)}</span></div>`;
  } else {
    ratingHtml = `<div class="overlay-rating no-rating"><span>평점 정보를 불러오는 중...</span></div>`;
  }

  const contentNode = document.createElement('div');
  contentNode.className = 'map-detail-overlay fade-in';
  contentNode.innerHTML = `
    <div class="overlay-header">
      <span class="overlay-category">${place.category || '장소'}</span>
      <button class="overlay-close-btn">&times;</button>
    </div>
    <h4 class="overlay-title">${place.name}</h4>
    <p class="overlay-address">${place.address}</p>
    <div class="overlay-body">${ratingHtml}</div>
    ${displayUrl ? `<div class="overlay-footer"><a href="${displayUrl}" target="_blank" class="overlay-btn-reviews">카카오맵 리뷰 보기 ↗</a></div>` : ''}
    <div class="overlay-arrow"></div>
  `;

  const overlay = new kakao.maps.CustomOverlay({
    content: contentNode,
    position: latlng,
    yAnchor: 1.2,
    zIndex: 1000,
  });

  const closeBtn = contentNode.querySelector('.overlay-close-btn');
  closeBtn.onclick = () => overlay.setMap(null);

  overlay.setMap(map.value);
  customOverlays.push(overlay);
}

// ── 마커 (색상/채움 커스텀 하트 포함) ──────────────────────────
const HEART_PATH = 'M14 24.3C7.9 19.7 4.1 16.2 4.1 11.4C4.1 8.1 6.5 5.8 9.7 5.8C11.6 5.8 13.2 6.8 14 8.4C14.8 6.8 16.4 5.8 18.3 5.8C21.5 5.8 23.9 8.1 23.9 11.4C23.9 16.2 20.1 19.7 14 24.3Z';

function buildHeartImage(hexNoHash, filled, size) {
  const s = size || 32;
  const fill = filled
    ? `fill="%23${hexNoHash}" stroke="white" stroke-width="1.8"`
    : `fill="white" stroke="%23${hexNoHash}" stroke-width="2"`;
  const url =
    'data:image/svg+xml;utf8,' +
    `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 28 28" width="${s}" height="${s}">` +
    `<filter id="shadow" x="-30%" y="-30%" width="160%" height="160%"><feDropShadow dx="0" dy="2" stdDeviation="1.4" flood-color="%23FF8FB3" flood-opacity="0.18"/></filter>` +
    `<circle cx="14" cy="14" r="13" fill="white" opacity="0.94"/>` +
    `<path d="${HEART_PATH}" ${fill} stroke-linejoin="round" filter="url(%23shadow)"/></svg>`;
  return new kakao.maps.MarkerImage(url, new kakao.maps.Size(s, s), { offset: new kakao.maps.Point(s / 2, s) });
}

function createCustomMarker(place, style, onClickCallback) {
  const lat = parseFloat(place.lattitude);
  const lng = parseFloat(place.longtitude);
  const latlng = new kakao.maps.LatLng(lat, lng);
  const marker = new kakao.maps.Marker({
    position: latlng,
    image: buildHeartImage(style.color.replace('#', ''), style.filled, style.size),
    zIndex: style.zIndex || 0,
  });
  marker.setMap(map.value);
  if (onClickCallback) {
    kakao.maps.event.addListener(marker, 'click', () => onClickCallback(place));
  }
  return { marker, latlng };
}

function updateMarkers(preserveBounds = false) {
  if (!map.value) return;

  markers.forEach((m) => m.setMap(null));
  markers = [];
  customOverlays.forEach((o) => o.setMap(null));
  customOverlays = [];

  const bounds = new kakao.maps.LatLngBounds();
  let hasPoints = false;

  searchResults.value.forEach((p) => {
    const { marker, latlng } = createMarker(map.value, p, 'search', focusPlace);
    markers.push(marker);
    bounds.extend(latlng);
    hasPoints = true;
  });

  // 내가 찜한 곳(개인 위시리스트): 빨강 꽉 찬 하트. 그룹도 찜한 장소는 그룹 마커가 위에 보여야 하므로 제외.
  if (showMyFavorites.value) {
    heartedPlaces.value.forEach((h) => {
      if (!h.place || h.place.lattitude == null || h.place.longtitude == null) return;
      if (isGroupPlace(h.place)) return;
      const { marker, latlng } = createCustomMarker(h.place, { color: '#FF8FB3', filled: true, size: 30, zIndex: 100 }, focusPlace);
      markers.push(marker);
      bounds.extend(latlng);
      hasPoints = true;
    });
  }

  // 그룹이 찜한 곳: 가장 위에 표시. 인기도별 색, 내가 포함되면 꽉 찬 하트, 인원 많을수록 더 위로.
  groupPlaces.value.forEach((c) => {
    if (!c.place || c.place.lattitude == null || c.place.longtitude == null) return;
    const count = c.owners ? c.owners.length : 0;
    const { marker, latlng } = createCustomMarker(c.place, { color: favColor(c), filled: c.is_mine, size: 32, zIndex: 200 + count }, focusPlace);
    markers.push(marker);
    bounds.extend(latlng);
    hasPoints = true;
  });

  // 오늘의 픽: 모든 마커 중 가장 위
  pinnedPlaces.value.forEach((p) => {
    const { marker } = createMarker(map.value, p, 'pin', focusPlace);
    marker.setZIndex(500);
    markers.push(marker);
  });

  if (!preserveBounds && hasPoints && searchResults.value.length > 0) {
    adjustMapBounds(map.value, bounds, isMobile.value, bottomSheetHeight.value);
  }
}

// ── 코스 만들기 분기/설문 ──────────────────────────────────────
function openBuilderModal() {
  if (!authenticated.value) {
    ui.openModal('login');
    return;
  }
  if (!isGroupMode.value && pinnedPlaces.value.length === 0) {
    ui.showToast('혼자 탐색으로 코스를 만들려면 오늘의 픽을 먼저 선택해주세요.');
    activeTab.value = 'pins';
    return;
  }
  if (!resolvedRegion.value && pinnedPlaces.value.length === 0) {
    ui.showToast('코스로 만들 장소(오늘의 픽)를 먼저 선택해주세요.');
    return;
  }
  builderStep.value = 'choose';
  meetingTime.value = '';
  selectedMeals.value = [];
  addAttractionWalk.value = true;
  peopleType.value = '';
  showBuilderModal.value = true;
}

function chooseAiPath() {
  builderStep.value = 'ai';
}

function toggleMeal(value) {
  const i = selectedMeals.value.indexOf(value);
  if (i >= 0) selectedMeals.value.splice(i, 1);
  else selectedMeals.value.push(value);
}

function resolvedPeopleType() {
  if (isGroupMode.value) {
    return GROUP_TYPE_PEOPLE[activeGroup.value && activeGroup.value.type] || '모임/단체';
  }
  return peopleType.value || '혼자';
}

async function submitAiCourse() {
  const reg = resolvedRegion.value;
  if (!isGroupMode.value && pinnedPlaces.value.length === 0) {
    ui.showToast('혼자 탐색으로 코스를 만들려면 오늘의 픽을 먼저 선택해주세요.');
    builderStep.value = 'choose';
    return;
  }
  if (!reg && pinnedPlaces.value.length === 0) {
    ui.showToast('코스로 만들 장소를 먼저 선택해주세요.');
    builderStep.value = 'choose';
    return;
  }
  generatingCourse.value = true;
  aiLoadingIndex.value = 0;
  _aiLoadingTimer = setInterval(() => {
    aiLoadingIndex.value = (aiLoadingIndex.value + 1) % aiLoadingMessages.length;
  }, 1500);

  const requestBody = {
    region: reg,
    meeting_time: meetingTime.value,
    meals: selectedMeals.value,
    categories: addAttractionWalk.value ? ['명소', '산책'] : [],
    people_type: resolvedPeopleType(),
    group_id: isGroupMode.value ? activeGroup.value && activeGroup.value.id : null,
    liked_places: pinnedPlaces.value,
  };

  try {
    const data = await coursesApi.generatePersonalized(requestBody);
    window.location.href = `/courses/${data.course_id}/`;
  } catch (e) {
    ui.showToast('AI 코스 생성에 실패했습니다. 다른 조건으로 다시 시도해 주세요.');
    console.error(e);
  } finally {
    generatingCourse.value = false;
    if (_aiLoadingTimer) {
      clearInterval(_aiLoadingTimer);
      _aiLoadingTimer = null;
    }
  }
}

async function startManualPath() {
  if (!authenticated.value) {
    ui.openModal('login');
    return;
  }
  if (!isGroupMode.value && pinnedPlaces.value.length === 0) {
    ui.showToast('혼자 탐색으로 코스를 만들려면 오늘의 픽을 먼저 선택해주세요.');
    return;
  }
  generatingCourse.value = true;
  try {
    const data = await coursesApi.draft({
      group_id: isGroupMode.value ? activeGroup.value && activeGroup.value.id : null,
      places: pinnedPlaces.value,
    });
    window.location.href = `/courses/${data.course_id}/?edit=1`;
  } catch (e) {
    ui.showToast(e.message || '코스 생성에 실패했습니다.');
    console.error(e);
    generatingCourse.value = false;
  }
}

async function generateCourse() {
  if (courseIdForAdd.value) {
    await addPinnedPlacesToCourse();
    return;
  }
  const selectedRegion = region.value || inferRegionFromPinnedPlaces();
  if (!isGroupMode.value && pinnedPlaces.value.length === 0) {
    ui.showToast('혼자 탐색으로 코스를 만들려면 오늘의 픽을 먼저 선택해주세요.');
    return;
  }
  if (!selectedRegion && pinnedPlaces.value.length === 0) {
    ui.showToast('코스로 만들 장소를 먼저 선택해주세요.');
    return;
  }
  generating.value = true;

  const requestBody = { region: selectedRegion, theme: theme.value, is_public: false };
  if (pinnedPlaces.value.length > 0) requestBody.liked_places = pinnedPlaces.value;

  try {
    const data = await coursesApi.generatePersonalized(requestBody);
    window.location.href = `/courses/${data.course_id}/`;
  } catch (e) {
    ui.showToast('코스 생성에 실패했습니다.');
    console.error(e);
  } finally {
    generating.value = false;
  }
}

async function addPinnedPlacesToCourse() {
  if (pinnedPlaces.value.length === 0) {
    ui.showToast('추가할 장소를 먼저 선택해주세요.');
    return;
  }
  generating.value = true;
  try {
    const courseData = await coursesApi.detail(courseIdForAdd.value);
    const existingPlaces = (courseData.details || []).map((d) => d.place);
    const mergedPlaces = [...existingPlaces];

    pinnedPlaces.value.forEach((place) => {
      const exists = mergedPlaces.some((existing) => {
        if (existing.id && place.id && !String(place.id).startsWith('kakao_')) {
          return existing.id === place.id;
        }
        return existing.name === place.name && existing.address === place.address;
      });
      if (!exists) mergedPlaces.push(place);
    });

    await coursesApi.update(courseIdForAdd.value, { places: mergedPlaces });
    window.location.href = `/courses/${courseIdForAdd.value}/`;
  } catch (e) {
    ui.showToast('장소 추가에 실패했습니다.');
    console.error(e);
  } finally {
    generating.value = false;
  }
}
</script>

<style scoped>
/* Search Workspace Layout */
.dashboard-layout {
  display: grid;
  grid-template-columns: 1fr;
  gap: 1.5rem;
  width: 100%;
  margin-top: 1rem;
  flex-grow: 1;
}

.mode-switch-trigger {
  margin-left: 0.5rem;
}

.mode-switch-popover {
  position: absolute;
  right: 0.8rem;
  top: calc(100% + 0.55rem);
  z-index: 1100;
  width: min(300px, calc(100vw - 2rem));
  padding: 0.65rem;
  border-radius: 18px;
  background: rgba(255, 255, 255, 0.96);
  border: 1px solid rgba(232, 111, 134, 0.16);
  box-shadow: 0 18px 38px rgba(230, 126, 148, 0.16);
  display: flex;
  flex-direction: column;
  gap: 0.45rem;
}

.mode-switch-option {
  width: 100%;
  display: flex;
  align-items: center;
  gap: 0.7rem;
  padding: 0.72rem 0.78rem;
  border: 1px solid transparent;
  border-radius: 14px;
  background: rgba(255, 248, 250, 0.72);
  color: var(--text-primary);
  text-align: left;
  cursor: pointer;
  font-family: inherit;
  transition: background 0.16s ease, border-color 0.16s ease, transform 0.16s ease;
}

.mode-switch-option:hover {
  background: #fff;
  border-color: rgba(232, 111, 134, 0.2);
  transform: translateY(-1px);
}

.mode-switch-icon {
  width: 2.05rem;
  height: 2.05rem;
  flex: 0 0 2.05rem;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border-radius: 50%;
  background: linear-gradient(135deg, rgba(255, 230, 234, 0.9), rgba(246, 243, 255, 0.9));
}

.mode-switch-option strong,
.mode-switch-option small {
  display: block;
  line-height: 1.25;
}

.mode-switch-option strong {
  font-size: 0.9rem;
  font-weight: 900;
}

.mode-switch-option small {
  margin-top: 0.15rem;
  color: var(--text-secondary);
  font-size: 0.75rem;
  font-weight: 600;
}

.mode-switch-manage {
  align-self: center;
  margin-top: 0.15rem;
  color: var(--accent-color);
  font-size: 0.78rem;
  font-weight: 900;
  text-decoration: none;
}

@media (min-width: 1024px) {
  .dashboard-layout {
    grid-template-columns: 460px 1fr;
    height: calc(100vh - 160px);
    min-height: 640px;
  }
}

.map-view-panel {
  position: relative;
  height: 480px;
  border-radius: var(--border-radius-lg);
  overflow: hidden;
  border: 1px solid var(--glass-border);
  box-shadow: var(--glass-shadow);
  background: var(--glass-bg);
  padding: 0.5rem;
}

@media (min-width: 1024px) {
  .map-view-panel {
    height: 100%;
  }
}

.map-canvas {
  width: 100%;
  height: 100%;
  border-radius: calc(var(--border-radius-lg) - 0.5rem);
  background: #e5e9f0;
}

/* Sidebar Search Card */
.search-control-card {
  background: var(--glass-bg);
  backdrop-filter: blur(20px);
  -webkit-backdrop-filter: blur(20px);
  border: 1px solid var(--glass-border);
  box-shadow: var(--glass-shadow);
  border-radius: var(--border-radius-lg);
  padding: 1.5rem;
}

.search-input-wrapper {
  display: flex;
  gap: 0.5rem;
  margin-bottom: 1.25rem;
}

.search-input-wrapper input {
  flex-grow: 1;
  padding: 0.85rem 1.25rem;
  border: 1px solid rgba(0, 0, 0, 0.08);
  border-radius: var(--border-radius-md);
  background: rgba(255, 255, 255, 0.85);
  font-size: 0.95rem;
  outline: none;
  transition: all 0.2s ease;
  font-family: inherit;
}

.search-input-wrapper input:focus {
  border-color: var(--accent-color);
  box-shadow: 0 0 0 3px rgba(74, 154, 205, 0.12);
}

.search-input-wrapper .btn {
  padding: 0.85rem 1.5rem;
}

.places-list-shell {
  display: flex;
  flex-direction: column;
  flex-grow: 1;
  overflow: hidden;
}

/* group heart text button */
.heart-button {
  background: none;
  border: none;
  cursor: pointer;
  width: 2.25rem;
  height: 2.25rem;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 50%;
  color: var(--text-muted);
  transition: all 0.2s ease;
  background: rgba(0, 0, 0, 0.02);
}
.heart-button:hover {
  color: var(--accent-color);
  background: rgba(255, 230, 234, 0.48);
  transform: scale(1.1);
}
.heart-button.active {
  color: var(--accent-color);
  background: rgba(255, 230, 234, 0.56);
}
.heart-button.active svg {
  fill: var(--accent-color);
}

.group-heart-button {
  font-size: 0;
}
.group-heart-button::before {
  content: '';
  width: 1.2rem;
  height: 1.2rem;
  display: block;
  background: currentColor;
  -webkit-mask: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 28 28'%3E%3Cpath d='M14 24.3C7.9 19.7 4.1 16.2 4.1 11.4C4.1 8.1 6.5 5.8 9.7 5.8C11.6 5.8 13.2 6.8 14 8.4C14.8 6.8 16.4 5.8 18.3 5.8C21.5 5.8 23.9 8.1 23.9 11.4C23.9 16.2 20.1 19.7 14 24.3Z'/%3E%3C/svg%3E") center / contain no-repeat;
  mask: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 28 28'%3E%3Cpath d='M14 24.3C7.9 19.7 4.1 16.2 4.1 11.4C4.1 8.1 6.5 5.8 9.7 5.8C11.6 5.8 13.2 6.8 14 8.4C14.8 6.8 16.4 5.8 18.3 5.8C21.5 5.8 23.9 8.1 23.9 11.4C23.9 16.2 20.1 19.7 14 24.3Z'/%3E%3C/svg%3E") center / contain no-repeat;
}
.group-heart-button:not(.active)::before {
  opacity: 0.46;
}

/* Fast AI Trigger Widget */
.ai-trigger-card {
  background: var(--glass-bg);
  backdrop-filter: blur(20px);
  border: 1px solid var(--glass-border);
  box-shadow: var(--glass-shadow);
  border-radius: var(--border-radius-lg);
  padding: 1.5rem;
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.ai-trigger-title {
  font-size: 1.05rem;
  font-weight: 800;
  color: var(--text-primary);
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.ai-trigger-desc {
  font-size: 0.85rem;
  color: var(--text-secondary);
  line-height: 1.45;
}

.course-action-buttons {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 0.75rem;
}

.course-action-buttons .btn {
  justify-content: center;
  text-align: center;
  width: 100%;
}

/* Pulse loader */
.spinner {
  width: 2.5rem;
  height: 2.5rem;
  border: 4px solid rgba(74, 154, 205, 0.15);
  border-top: 4px solid var(--accent-color);
  border-radius: 50%;
  animation: spin 1s linear infinite;
}

@keyframes spin {
  0% { transform: rotate(0deg); }
  100% { transform: rotate(360deg); }
}

/* Mobile bottom-sheet layout overrides */
@media (max-width: 1023px) {
  .dashboard-layout {
    position: relative;
    height: calc(100vh - 120px);
    margin-top: 0.5rem;
    gap: 0;
    overflow: hidden;
  }

  .map-view-panel {
    position: absolute;
    top: 0;
    left: 0;
    right: 0;
    bottom: 0;
    z-index: 1;
    height: 100% !important;
    border-radius: 0;
    border: none;
    box-shadow: none;
    padding: 0;
    margin: 0;
  }

  .map-canvas {
    border-radius: 0;
  }

  .search-control-card {
    background: none;
    backdrop-filter: none;
    -webkit-backdrop-filter: none;
    border: none;
    box-shadow: none;
    padding: 0;
    margin: 0;
  }

  .ai-trigger-card {
    background: rgba(0, 0, 0, 0.02);
    border: 1px solid rgba(0, 0, 0, 0.04);
    box-shadow: none;
    padding: 1rem;
    margin-top: 0.5rem;
  }
}

/* ── 코스 만들기 모달 / 설문 ───────────────────────────────────── */
.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(45, 55, 72, 0.4);
  backdrop-filter: blur(8px);
  -webkit-backdrop-filter: blur(8px);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
  padding: 1rem;
}

.modal-content {
  background: white;
  border-radius: var(--border-radius-lg);
  padding: 2.25rem;
  width: 90%;
  max-width: 440px;
  box-shadow: 0 20px 45px rgba(0, 0, 0, 0.15);
  border: 1px solid rgba(255, 255, 255, 0.8);
  position: relative;
  max-height: 90vh;
  overflow-y: auto;
}

.modal-title {
  font-size: 1.5rem;
  font-weight: 800;
  margin-bottom: 0.75rem;
  color: var(--text-primary);
}

.modal-desc {
  font-size: 1rem;
  color: var(--text-secondary);
  margin-bottom: 1rem;
  line-height: 1.5;
}

.modal-actions {
  display: flex;
  justify-content: space-between;
  gap: 0.75rem;
  margin-top: 1.5rem;
}

.modal-actions .btn {
  flex: 1;
}

.input-group {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.input-group label {
  font-size: 0.95rem;
  font-weight: 600;
  color: #4a5568;
}

.input-group input[type='time'],
.input-group input[type='text'] {
  width: 100%;
  padding: 1rem 1.25rem;
  border: 1px solid rgba(0, 0, 0, 0.08);
  border-radius: var(--border-radius-md);
  background: rgba(255, 255, 255, 0.7);
  font-size: 1.05rem;
  color: var(--text-primary);
  transition: all 0.3s ease;
  font-family: inherit;
}

.input-group input:focus {
  outline: none;
  background: #ffffff;
  border-color: var(--accent-color);
  box-shadow: 0 0 0 4px rgba(255, 230, 234, 0.22);
}

.theme-options {
  display: flex;
}

.theme-option {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 0.5rem;
  padding: 0.7rem 1rem;
  background: rgba(255, 255, 255, 0.6);
  border: 1px solid rgba(0, 0, 0, 0.06);
  border-radius: var(--border-radius-md);
  cursor: pointer;
  transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1);
  font-weight: 500;
  user-select: none;
  color: var(--text-secondary);
}

.theme-option:hover {
  background: rgba(255, 255, 255, 0.95);
  border-color: rgba(230, 126, 148, 0.24);
  transform: translateY(-2px);
}

.theme-option.active {
  background: #ffffff;
  border-color: var(--accent-color);
  box-shadow: 0 4px 12px rgba(255, 230, 234, 0.22);
  color: var(--accent-color);
  font-weight: 600;
}

.survey-modal {
  min-height: 280px;
  display: flex;
  flex-direction: column;
}

.survey-step {
  flex-grow: 1;
}

.survey-loading {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  text-align: center;
  min-height: 260px;
  gap: 0.75rem;
  padding: 1rem;
}

.survey-loading .loading-title {
  font-size: 1.15rem;
  font-weight: 700;
  color: #333;
  margin: 0.5rem 0 0;
}

.survey-loading .loading-msg {
  color: var(--accent-color);
  font-weight: 600;
  margin: 0;
}

.survey-loading .loading-summary {
  color: #999;
  font-size: 0.9rem;
  margin: 0.25rem 0 0;
}

.spinner.big {
  width: 3.25rem;
  height: 3.25rem;
  border-width: 5px;
}

/* AI / 직접 생성 선택 카드 */
.builder-choice-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 1rem;
  margin-top: 0.5rem;
}

.builder-choice-card {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 0.4rem;
  text-align: left;
  padding: 1.25rem;
  background: rgba(255, 255, 255, 0.7);
  border: 1px solid rgba(0, 0, 0, 0.08);
  border-radius: var(--border-radius-md);
  cursor: pointer;
  transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1);
  font-family: inherit;
}

.builder-choice-card:hover {
  background: #ffffff;
  border-color: var(--accent-color);
  transform: translateY(-3px);
  box-shadow: 0 8px 20px rgba(255, 230, 234, 0.3);
}

.builder-choice-card:disabled {
  opacity: 0.6;
  cursor: default;
  transform: none;
  box-shadow: none;
}

.builder-choice-emoji {
  font-size: 1.6rem;
}

.builder-choice-title {
  font-size: 1.05rem;
  font-weight: 700;
  color: var(--text-primary);
}

.builder-choice-desc {
  font-size: 0.82rem;
  color: var(--text-secondary);
  line-height: 1.45;
}

@media (max-width: 540px) {
  .builder-choice-grid {
    grid-template-columns: 1fr;
  }
}
</style>

<!-- 지도 상세 오버레이는 카카오 CustomOverlay가 body에 직접 주입하므로 비-scoped 전역 스타일로 둔다. -->
<style>
.map-detail-overlay {
  position: relative;
  background: rgba(255, 255, 255, 0.9);
  backdrop-filter: blur(12px);
  -webkit-backdrop-filter: blur(12px);
  border: 1px solid rgba(255, 255, 255, 0.6);
  box-shadow: 0 10px 30px rgba(0, 0, 0, 0.08);
  border-radius: var(--border-radius-md);
  padding: 1rem 1.25rem;
  width: 250px;
  font-family: var(--font-outfit);
  color: var(--text-primary);
}
.map-detail-overlay .overlay-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 0.35rem;
}
.map-detail-overlay .overlay-category {
  font-size: 0.75rem;
  font-weight: 700;
  color: var(--accent-color);
}
.map-detail-overlay .overlay-close-btn {
  background: none;
  border: none;
  font-size: 1.25rem;
  font-weight: 500;
  color: var(--text-muted);
  cursor: pointer;
  line-height: 1;
  padding: 0;
  margin: 0;
  transition: color 0.2s;
}
.map-detail-overlay .overlay-close-btn:hover {
  color: var(--text-primary);
}
.map-detail-overlay .overlay-title {
  font-size: 1.05rem;
  font-weight: 800;
  margin-bottom: 0.25rem;
  line-height: 1.2;
}
.map-detail-overlay .overlay-address {
  font-size: 0.75rem;
  color: var(--text-secondary);
  margin-bottom: 0.75rem;
  line-height: 1.3;
}
.map-detail-overlay .overlay-body {
  margin-bottom: 0.75rem;
}
.map-detail-overlay .overlay-rating {
  display: flex;
  align-items: center;
  font-size: 0.85rem;
  font-weight: 700;
}
.map-detail-overlay .overlay-rating.no-rating {
  color: var(--text-muted);
  font-weight: 500;
  font-size: 0.75rem;
}
.map-detail-overlay .overlay-footer {
  display: flex;
}
.map-detail-overlay .overlay-btn-reviews {
  width: 100%;
  text-align: center;
  background: var(--primary-gradient);
  color: white;
  font-size: 0.8rem;
  font-weight: 700;
  padding: 0.5rem;
  border-radius: 8px;
  text-decoration: none;
  box-shadow: 0 4px 12px rgba(74, 154, 205, 0.22);
  transition: all 0.2s;
}
.map-detail-overlay .overlay-btn-reviews:hover {
  transform: translateY(-1px);
  box-shadow: 0 6px 16px rgba(74, 154, 205, 0.28);
}
.map-detail-overlay .overlay-arrow {
  position: absolute;
  bottom: -8px;
  left: 50%;
  transform: translateX(-50%);
  width: 0;
  height: 0;
  border-left: 8px solid transparent;
  border-right: 8px solid transparent;
  border-top: 8px solid rgba(255, 255, 255, 0.9);
}
</style>
