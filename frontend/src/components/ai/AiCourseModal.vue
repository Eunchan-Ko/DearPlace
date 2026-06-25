<template>
  <div class="modal-overlay" v-if="modelValue" @click.self="!generatingCourse && close()">
    <div class="modal-content fade-in survey-modal">

      <!-- 생성 중 로딩 화면 (낙관적 UI) -->
      <div v-if="generatingCourse" class="survey-loading">
        <div class="spinner big"></div>
        <p class="loading-title">AI가 코스를 만들고 있어요</p>
        <p class="loading-msg">{{ aiLoadingMessages[aiLoadingIndex] }}</p>
        <p class="loading-summary">{{ region }} · {{ peopleType || '함께' }}{{ selectedMeals.length ? ' · ' + selectedMeals.join(', ') : '' }}{{ selectedCategories.length ? ' · ' + selectedCategories.join(', ') : '' }}</p>
      </div>

      <!-- 설문 (생성 중이 아닐 때) -->
      <template v-if="!generatingCourse">
        <!-- 진행 표시 -->
        <div class="survey-progress">
          <span v-for="n in 5" :key="n" class="survey-dot" :class="{ active: aiStep === n, done: aiStep > n }"></span>
        </div>

        <!-- Step 1: 지역 -->
        <div v-if="aiStep === 1" class="survey-step">
          <h3 class="modal-title">오늘은 어느 곳을 가고 싶으신가요?</h3>
          <p class="modal-desc">가고 싶은 동네나 지역을 알려주세요.</p>
          <div class="input-group">
            <input type="text" v-model="region" placeholder="예: 성수동, 홍대, 서면 등" @keyup.enter="region && aiNext()">
          </div>
        </div>

        <!-- Step 2: 만남 시간 -->
        <div v-if="aiStep === 2" class="survey-step">
          <h3 class="modal-title">몇 시에 사람들과 만나나요?</h3>
          <p class="modal-desc">만나는 시간에 맞춰 코스를 구성해 드려요.</p>
          <TimePicker v-model="meetingTime" hint="선택한 시간 이후로 식사와 이동 동선을 맞춰 추천합니다." />
        </div>

        <!-- Step 3: 식사 -->
        <div v-if="aiStep === 3" class="survey-step">
          <h3 class="modal-title">함께 식사는 몇 번 하시나요?</h3>
          <p class="modal-desc">함께할 식사를 모두 골라 주세요. (선택)</p>
          <div class="theme-options" style="flex-wrap: wrap; gap: 0.5rem;">
            <div v-for="meal in availableMeals" :key="meal.value"
                 class="theme-option" :class="{ active: selectedMeals.includes(meal.value) }"
                 @click="toggleMeal(meal.value)">
              <span>{{ meal.label }}</span>
            </div>
          </div>
          <p v-if="availableMeals.length === 0" class="modal-desc" style="margin-top: 0.75rem;">선택하신 시간 이후의 식사가 없어요.</p>
        </div>

        <!-- Step 4: 카테고리 -->
        <div v-if="aiStep === 4" class="survey-step">
          <h3 class="modal-title">특별히 포함하고 싶은 곳이 있나요?</h3>
          <p class="modal-desc">코스에 넣고 싶은 카테고리를 골라 주세요. (선택)</p>
          <div class="input-group">
            <input type="text" v-model="categorySearch" placeholder="카테고리 검색 (예: 카페, 전시)">
          </div>
          <div class="theme-options" style="flex-wrap: wrap; gap: 0.5rem; max-height: 220px; overflow-y: auto;">
            <div v-for="cat in filteredCategories" :key="cat"
                 class="theme-option" :class="{ active: selectedCategories.includes(cat) }"
                 @click="toggleCategory(cat)">
              <span>{{ cat }}</span>
            </div>
          </div>

          <!-- 테마카페 선택 시: 어떤 유형의 테마카페인지 한 번 더 물어본다 -->
          <div v-if="isThemeCafeSelected" style="margin-top: 1rem; padding-top: 0.9rem; border-top: 1px dashed #eee;">
            <p class="modal-desc" style="margin-bottom: 0.5rem;">☕ 어떤 테마카페를 원하시나요? <span style="opacity:0.7;">(복수 선택)</span></p>
            <div class="theme-options" style="flex-wrap: wrap; gap: 0.5rem;">
              <div v-for="t in themeCafeTypeOptions" :key="t"
                   class="theme-option" :class="{ active: selectedThemeCafes.includes(t) }"
                   @click="toggleThemeCafe(t)">
                <span>{{ t }}</span>
              </div>
            </div>
            <p v-if="!selectedThemeCafes.length" style="font-size: 0.78rem; color: var(--text-secondary); margin: 0.5rem 0 0;">유형을 선택하지 않으면 사주·애견·고양이 같은 이색 카페는 코스에서 제외됩니다.</p>
          </div>
        </div>

        <!-- Step 5: 누구와 -->
        <div v-if="aiStep === 5" class="survey-step">
          <h3 class="modal-title">어떤 사람들과 만나시나요?</h3>
          <p class="modal-desc">동행에 어울리는 분위기로 코스를 만들어 드려요.</p>
          <div class="theme-options" style="flex-wrap: wrap; gap: 0.5rem;">
            <div v-for="pt in peopleTypes" :key="pt"
                 class="theme-option" :class="{ active: peopleType === pt }"
                 @click="peopleType = pt">
              <span>{{ pt }}</span>
            </div>
          </div>
        </div>

        <!-- 네비게이션 -->
        <div class="modal-actions" style="margin-top: 1.5rem;">
          <button v-if="aiStep === 1" class="btn btn-secondary" @click="close">닫기</button>
          <button v-else class="btn btn-secondary" @click="aiPrev">이전</button>

          <button v-if="aiStep < 5" class="btn btn-primary" @click="aiNext"
                  :disabled="(aiStep === 1 && !region) || (aiStep === 2 && !meetingTime)">
            다음
          </button>
          <button v-else class="btn btn-primary" @click="generatePersonalizedCourse">
            코스 만들기
          </button>
        </div>
      </template>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch, onBeforeUnmount } from 'vue';
import { coursesApi } from '@/api/courses';
import { useUiStore } from '@/stores/ui';
import TimePicker from '@/components/common/TimePicker.vue';

// AI 맞춤 코스 설문 상수
const MEAL_OPTIONS = [
  { value: '아침',   label: '🍳 아침',   startHour: 6,  endHour: 10 },
  { value: '브런치', label: '🥐 브런치', startHour: 10, endHour: 13 },
  { value: '점심',   label: '🍚 점심',   startHour: 11, endHour: 15 },
  { value: '저녁',   label: '🍽️ 저녁',  startHour: 17, endHour: 21 },
  { value: '야식',   label: '🍜 야식',   startHour: 21, endHour: 26 },
];
const CATEGORY_OPTIONS = [
  '카페', '테마카페', '맛집', '명소', '전시', '공원', '액티비티',
  '쇼핑', '바/술집', '디저트', '문화생활', '산책', '전망',
];
// 테마카페 유형 (백엔드 THEME_CAFE_TYPES 키와 일치해야 함)
const THEME_CAFE_TYPE_OPTIONS = ['사주/타로', '애견', '고양이', '이색동물', '보드게임', '방탈출', '만화', '키즈', '룸/멀티방'];
const PEOPLE_TYPES = ['연인', '친구', '가족', '직장 동료', '혼자', '모임/단체'];

const props = defineProps({
  modelValue: { type: Boolean, default: false },
  activeGroupId: { type: [Number, String], default: null },
  initialRegion: { type: String, default: '' },
});
const emit = defineEmits(['update:modelValue', 'complete']);
const ui = useUiStore();

const region = ref('');
const aiStep = ref(1);
const meetingTime = ref('');
const selectedMeals = ref([]);
const selectedCategories = ref([]);
const categorySearch = ref('');
const selectedThemeCafes = ref([]);
const themeCafeTypeOptions = THEME_CAFE_TYPE_OPTIONS;
const peopleType = ref('');
const generatingCourse = ref(false);
const aiLoadingMessages = [
  '가고 싶은 동네의 장소들을 모으고 있어요...',
  '취향에 맞는 동선을 짜는 중이에요...',
  '거리와 평점을 확인하고 있어요...',
  '거의 다 됐어요!',
];
const aiLoadingIndex = ref(0);

let aiLoadingTimer = null;

const peopleTypes = computed(() => PEOPLE_TYPES);
const meetingHour = computed(() => {
  if (!meetingTime.value) return null;
  const h = parseInt(meetingTime.value.split(':')[0], 10);
  return isNaN(h) ? null : h;
});
const availableMeals = computed(() => {
  if (meetingHour.value === null) return MEAL_OPTIONS;
  return MEAL_OPTIONS.filter((m) => m.endHour >= meetingHour.value);
});
const filteredCategories = computed(() => {
  const q = categorySearch.value.trim().toLowerCase();
  if (!q) return CATEGORY_OPTIONS;
  return CATEGORY_OPTIONS.filter((c) => c.toLowerCase().includes(q));
});
const isThemeCafeSelected = computed(() => selectedCategories.value.includes('테마카페'));

watch(meetingTime, () => {
  const allowed = availableMeals.value.map((m) => m.value);
  selectedMeals.value = selectedMeals.value.filter((v) => allowed.includes(v));
});

// 모달이 열릴 때 설문 상태를 초기화 (region은 URL 프리필 유지)
watch(
  () => props.modelValue,
  (open) => {
    if (open) resetSurvey();
  },
);

onBeforeUnmount(() => {
  if (aiLoadingTimer) clearInterval(aiLoadingTimer);
});

function resetSurvey() {
  aiStep.value = 1;
  meetingTime.value = '';
  selectedMeals.value = [];
  selectedCategories.value = [];
  categorySearch.value = '';
  selectedThemeCafes.value = [];
  peopleType.value = '';
  region.value = props.initialRegion || '';
}

function close() {
  emit('update:modelValue', false);
}

function aiNext() {
  if (aiStep.value < 5) aiStep.value++;
}
function aiPrev() {
  if (aiStep.value > 1) aiStep.value--;
}


function toggleMeal(value) {
  const i = selectedMeals.value.indexOf(value);
  if (i >= 0) selectedMeals.value.splice(i, 1);
  else selectedMeals.value.push(value);
}
function toggleCategory(value) {
  const i = selectedCategories.value.indexOf(value);
  if (i >= 0) selectedCategories.value.splice(i, 1);
  else selectedCategories.value.push(value);
  if (value === '테마카페' && !selectedCategories.value.includes('테마카페')) {
    selectedThemeCafes.value = [];
  }
}
function toggleThemeCafe(value) {
  const i = selectedThemeCafes.value.indexOf(value);
  if (i >= 0) selectedThemeCafes.value.splice(i, 1);
  else selectedThemeCafes.value.push(value);
}

async function generatePersonalizedCourse() {
  if (!region.value) {
    ui.showToast('지역을 입력해주세요.');
    aiStep.value = 1;
    return;
  }
  generatingCourse.value = true;
  // 낙관적 UI: 응답을 기다리는 동안 로딩 메시지를 순환시켜 멈춘 느낌을 없앤다
  aiLoadingIndex.value = 0;
  aiLoadingTimer = setInterval(() => {
    aiLoadingIndex.value = (aiLoadingIndex.value + 1) % aiLoadingMessages.length;
  }, 1500);

  try {
    const data = await coursesApi.generatePersonalized({
      region: region.value,
      meeting_time: meetingTime.value,
      meals: selectedMeals.value,
      categories: selectedCategories.value,
      theme_cafes: isThemeCafeSelected.value ? selectedThemeCafes.value : [],
      people_type: peopleType.value,
      group_id: props.activeGroupId,
      is_public: false,
    });
    emit('update:modelValue', false);
    emit('complete', {
      courseId: data.course_id,
      title: data.llm_title || '생성된 코스',
    });
  } catch (err) {
    ui.showToast(err.message || 'AI 코스 생성 도중 문제가 발생했습니다. 다시 시도해 주세요.');
    console.error(err);
  } finally {
    generatingCourse.value = false;
    if (aiLoadingTimer) {
      clearInterval(aiLoadingTimer);
      aiLoadingTimer = null;
    }
  }
}
</script>

<style scoped>
.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(45, 55, 72, 0.4);
  backdrop-filter: blur(8px);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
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
}

.modal-title {
  font-size: 1.6rem;
  font-weight: 800;
  margin-bottom: 0.75rem;
  color: var(--text-primary);
}

.modal-desc {
  font-size: 1rem;
  color: var(--text-secondary);
  margin-bottom: 1.5rem;
  line-height: 1.5;
}

.modal-actions {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 0.75rem;
  margin-top: 1.5rem;
}

.modal-actions .btn {
  padding: 0.8rem 1.25rem;
  font-size: 0.95rem;
}

.input-group {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.input-group input {
  width: 100%;
  padding: 1.1rem 1.25rem;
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

/* Theme Selection Pills */
.theme-options {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 0.75rem;
}

.theme-option {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 0.75rem;
  padding: 1rem;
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

/* AI 맞춤 코스 설문(wizard) */
.survey-modal {
  min-height: 320px;
  display: flex;
  flex-direction: column;
}

.survey-progress {
  display: flex;
  justify-content: center;
  gap: 0.5rem;
  margin-bottom: 1.5rem;
}

.survey-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #e2e2e8;
  transition: all 0.2s ease;
}

.survey-dot.active {
  background: var(--accent-color);
  transform: scale(1.35);
}

.survey-dot.done {
  background: var(--accent-color);
  opacity: 0.45;
}

.survey-step {
  flex-grow: 1;
}

.survey-modal .modal-actions {
  display: flex;
  justify-content: space-between;
  gap: 0.75rem;
}

.survey-modal .modal-actions .btn {
  flex: 1;
}

/* 생성 중 로딩 화면 (낙관적 UI) */
.survey-loading {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  text-align: center;
  min-height: 280px;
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
  transition: opacity 0.3s ease;
}

.survey-loading .loading-summary {
  color: #999;
  font-size: 0.9rem;
  margin: 0.25rem 0 0;
}

.spinner {
  width: 2.5rem;
  height: 2.5rem;
  border: 4px solid rgba(255, 153, 170, 0.2);
  border-top: 4px solid var(--accent-color);
  border-radius: 50%;
  animation: spin 1s linear infinite;
}

.spinner.big {
  width: 3.25rem;
  height: 3.25rem;
  border-width: 5px;
}

@keyframes spin {
  0% { transform: rotate(0deg); }
  100% { transform: rotate(360deg); }
}
</style>
