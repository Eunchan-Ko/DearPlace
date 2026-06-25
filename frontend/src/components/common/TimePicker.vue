<template>
  <div class="time-picker-card refined-time-picker">
    <label v-if="label" class="time-picker-label">{{ label }}</label>
    <button type="button"
            class="time-trigger"
            :class="{ placeholder: !modelValue, open: showTimeMenu }"
            @click.stop="toggleTimeMenu">
      <span class="time-trigger-icon">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
          <circle cx="12" cy="12" r="9"/>
          <path d="M12 7v5l3.2 1.8"/>
        </svg>
      </span>
      <span class="time-trigger-text">{{ modelValue ? formatMeetingTime(modelValue) : placeholder }}</span>
      <span class="time-trigger-caret" aria-hidden="true">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round">
          <path d="M6 9l6 6 6-6"/>
        </svg>
      </span>
    </button>
    <div class="time-menu" v-if="showTimeMenu" ref="timeMenu" @click.stop>
      <div class="time-period-toggle">
        <button type="button" :class="{ active: pickPeriod === 'AM' }" @click="setPeriod('AM')">오전</button>
        <button type="button" :class="{ active: pickPeriod === 'PM' }" @click="setPeriod('PM')">오후</button>
      </div>
      <div class="time-columns">
        <div class="time-col">
          <span class="time-col-label">시</span>
          <div class="time-col-scroll">
            <button type="button"
                    class="time-cell"
                    v-for="h in hours12"
                    :key="'h' + h"
                    :class="{ active: pickHour12 === h }"
                    @click="setHour(h)">{{ h }}</button>
          </div>
        </div>
        <div class="time-col">
          <span class="time-col-label">분</span>
          <div class="time-col-scroll">
            <button type="button"
                    class="time-cell"
                    v-for="m in minuteSteps"
                    :key="'m' + m"
                    :class="{ active: pickMinute === m }"
                    @click="setMinute(m)">{{ String(m).padStart(2, '0') }}</button>
          </div>
        </div>
      </div>
      <div class="time-menu-preview">{{ pickPreview }}</div>
      <button type="button" class="time-confirm" @click="showTimeMenu = false">확인</button>
    </div>
    <p v-if="hint" class="time-picker-hint">{{ hint }}</p>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onBeforeUnmount, nextTick } from 'vue';

const props = defineProps({
  modelValue: { type: String, default: '' }, // 'HH:MM' (24시간)
  label: { type: String, default: '만나는 시간' },
  placeholder: { type: String, default: '시간을 선택하세요' },
  hint: { type: String, default: '' },
});
const emit = defineEmits(['update:modelValue']);

const showTimeMenu = ref(false);
const pickPeriod = ref('PM');
const pickHour12 = ref(1);
const pickMinute = ref(0);
const timeMenu = ref(null);

const hours12 = [12, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11];
const minuteSteps = [0, 10, 20, 30, 40, 50];
const pickPreview = computed(() =>
  `${pickPeriod.value === 'AM' ? '오전' : '오후'} ${pickHour12.value}:${String(pickMinute.value).padStart(2, '0')}`,
);

let outsideHandler = null;
onMounted(() => {
  outsideHandler = (e) => {
    if (showTimeMenu.value && !e.target.closest('.refined-time-picker')) {
      showTimeMenu.value = false;
    }
  };
  document.addEventListener('click', outsideHandler);
});
onBeforeUnmount(() => {
  if (outsideHandler) document.removeEventListener('click', outsideHandler);
});

function formatMeetingTime(value) {
  if (!value) return '';
  const [hStr, mStr] = value.split(':');
  const h = parseInt(hStr, 10);
  const period = h < 12 ? '오전' : '오후';
  const h12 = h % 12 === 0 ? 12 : h % 12;
  return `${period} ${h12}:${mStr}`;
}

function toggleTimeMenu() {
  showTimeMenu.value = !showTimeMenu.value;
  if (showTimeMenu.value) {
    if (props.modelValue) {
      const [H, M] = props.modelValue.split(':').map(Number);
      pickPeriod.value = H < 12 ? 'AM' : 'PM';
      pickHour12.value = H % 12 === 0 ? 12 : H % 12;
      pickMinute.value = M;
    } else {
      pickPeriod.value = 'PM';
      pickHour12.value = 1;
      pickMinute.value = 0;
    }
    scrollActiveTimeCells();
  }
}

function scrollActiveTimeCells() {
  nextTick(() => {
    const menu = timeMenu.value;
    if (!menu) return;
    menu.querySelectorAll('.time-cell.active').forEach((cell) => {
      const scroll = cell.parentElement;
      scroll.scrollTop = cell.offsetTop - scroll.clientHeight / 2 + cell.clientHeight / 2;
    });
  });
}

function commit() {
  let h = pickHour12.value % 12;
  if (pickPeriod.value === 'PM') h += 12;
  emit('update:modelValue', `${String(h).padStart(2, '0')}:${String(pickMinute.value).padStart(2, '0')}`);
}
function setPeriod(p) {
  pickPeriod.value = p;
  commit();
  scrollActiveTimeCells();
}
function setHour(h) {
  pickHour12.value = h;
  commit();
}
function setMinute(m) {
  pickMinute.value = m;
  commit();
}
</script>

<style scoped>
.time-picker-card {
  display: grid;
  gap: 0.5rem;
  padding: 0.85rem 0.95rem;
  border-radius: 16px;
  background: linear-gradient(135deg, rgba(255, 248, 250, 0.96), rgba(255, 255, 255, 0.92));
  border: 1px solid rgba(232, 111, 134, 0.18);
  box-shadow: 0 10px 24px rgba(230, 126, 148, 0.07);
}

.refined-time-picker {
  position: relative;
  overflow: hidden;
}

.refined-time-picker::before {
  content: '';
  position: absolute;
  inset: 0;
  background: linear-gradient(120deg, rgba(255, 230, 234, 0.42), transparent 48%, rgba(231, 248, 238, 0.45));
  pointer-events: none;
}

.time-picker-label {
  position: relative;
  font-size: 0.78rem;
  font-weight: 700;
  color: var(--accent-color);
}

.time-trigger {
  position: relative;
  display: flex;
  align-items: center;
  gap: 0.55rem;
  width: 100%;
  padding: 0.6rem 0.85rem;
  border: 1px solid rgba(232, 111, 134, 0.2);
  border-radius: 12px;
  background: rgba(255, 255, 255, 0.94);
  color: var(--text-primary);
  font-family: inherit;
  font-size: 1rem;
  font-weight: 700;
  text-align: left;
  cursor: pointer;
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.95), 0 6px 14px rgba(230, 126, 148, 0.06);
  transition: border-color 0.16s ease, box-shadow 0.16s ease, background 0.16s ease;
}

.time-trigger:hover {
  border-color: rgba(232, 111, 134, 0.4);
}

.time-trigger.open {
  border-color: var(--accent-color);
  background: #fff;
  box-shadow: 0 0 0 3px rgba(255, 230, 234, 0.45), 0 8px 18px rgba(230, 126, 148, 0.1);
}

.time-trigger.placeholder .time-trigger-text {
  color: var(--text-secondary);
  font-weight: 600;
}

.time-trigger-icon {
  display: inline-flex;
  color: var(--accent-color);
}

.time-trigger-icon svg {
  width: 1.2rem;
  height: 1.2rem;
}

.time-trigger-text {
  flex: 1;
}

.time-trigger-caret {
  display: inline-flex;
  color: var(--accent-color);
  transition: transform 0.18s ease;
}

.time-trigger-caret svg {
  width: 1rem;
  height: 1rem;
}

.time-trigger.open .time-trigger-caret {
  transform: rotate(180deg);
}

.time-menu {
  position: relative;
  margin-top: 0.15rem;
  padding: 0.55rem;
  border: 1px solid rgba(232, 111, 134, 0.18);
  border-radius: 14px;
  background: rgba(255, 255, 255, 0.98);
  box-shadow: 0 12px 26px rgba(230, 126, 148, 0.14);
}

.time-period-toggle {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 0.25rem;
  padding: 0.2rem;
  border-radius: 10px;
  background: rgba(255, 230, 234, 0.4);
}

.time-period-toggle button {
  padding: 0.4rem 0;
  border: none;
  border-radius: 8px;
  background: transparent;
  color: var(--text-secondary);
  font-family: inherit;
  font-size: 0.85rem;
  font-weight: 700;
  cursor: pointer;
  transition: background 0.16s ease, color 0.16s ease, box-shadow 0.16s ease;
}

.time-period-toggle button.active {
  background: #fff;
  color: var(--accent-color);
  box-shadow: 0 2px 8px rgba(230, 126, 148, 0.18);
}

.time-columns {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 0.4rem;
  margin-top: 0.5rem;
}

.time-col {
  display: flex;
  flex-direction: column;
  gap: 0.3rem;
}

.time-col-label {
  text-align: center;
  font-size: 0.7rem;
  font-weight: 700;
  color: var(--text-secondary);
}

.time-col-scroll {
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
  max-height: 150px;
  overflow-y: auto;
  padding: 0.15rem;
  border-radius: 10px;
  background: rgba(255, 248, 250, 0.7);
}

.time-col-scroll::-webkit-scrollbar {
  width: 5px;
}

.time-col-scroll::-webkit-scrollbar-thumb {
  background: rgba(232, 111, 134, 0.25);
  border-radius: 10px;
}

.time-cell {
  flex: 0 0 auto;
  padding: 0.4rem 0;
  border: 1px solid transparent;
  border-radius: 8px;
  background: transparent;
  color: var(--text-primary);
  font-family: inherit;
  font-size: 0.9rem;
  font-weight: 600;
  text-align: center;
  cursor: pointer;
  transition: background 0.14s ease, color 0.14s ease, border-color 0.14s ease;
}

.time-cell:hover {
  background: rgba(255, 230, 234, 0.6);
}

.time-cell.active {
  background: var(--accent-color);
  color: #fff;
  border-color: var(--accent-color);
  font-weight: 800;
}

.time-menu-preview {
  margin-top: 0.55rem;
  text-align: center;
  font-size: 0.92rem;
  font-weight: 800;
  color: var(--accent-color);
}

.time-confirm {
  width: 100%;
  margin-top: 0.4rem;
  padding: 0.5rem 0;
  border: none;
  border-radius: 10px;
  background: linear-gradient(135deg, #f08aa0, var(--accent-color));
  color: #fff;
  font-family: inherit;
  font-size: 0.88rem;
  font-weight: 700;
  cursor: pointer;
  box-shadow: 0 6px 14px rgba(230, 126, 148, 0.22);
  transition: transform 0.16s ease, box-shadow 0.16s ease;
}

.time-confirm:hover {
  transform: translateY(-1px);
  box-shadow: 0 9px 20px rgba(230, 126, 148, 0.3);
}

.time-picker-hint {
  position: relative;
  margin: 0;
  color: var(--text-secondary);
  font-size: 0.72rem;
  line-height: 1.4;
}
</style>
