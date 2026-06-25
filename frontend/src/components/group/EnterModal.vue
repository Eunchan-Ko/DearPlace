<template>
  <BaseModal v-model="open" max-width="460px">
    <h3 class="modal-title">어떻게 탐색할까요?</h3>
    <p class="modal-desc">그룹과 함께 찜을 공유하거나, 혼자서 자유롭게 탐색할 수 있어요.</p>

    <!-- 혼자 가기 -->
    <button class="btn btn-secondary" style="width:100%; justify-content:flex-start; text-align:left; padding:0.9rem 1rem; margin-bottom:1rem;" @click="$emit('enter-solo')">
      <span style="font-size:1.3rem; margin-right:0.6rem;">🧭</span>
      <span>
        <strong style="display:block;">혼자 가기</strong>
        <span style="font-size:0.8rem; color:var(--text-secondary);">내 찜은 그룹과 공유되지 않아요. 혼자 탐색하고 코스를 만들어요.</span>
      </span>
    </button>

    <!-- 그룹으로 가기 -->
    <label style="font-size: 0.85rem; font-weight: 700; color: var(--text-secondary); display: block; margin-bottom: 0.5rem;">그룹으로 가기</label>
    <div v-if="groups.length" style="display:flex; flex-direction:column; gap:0.5rem; margin-bottom:1rem;">
      <button v-for="g in groups" :key="g.id" class="btn btn-secondary"
              style="width:100%; justify-content:flex-start; text-align:left; padding:0.8rem 1rem;"
              @click="$emit('enter-group', g.id)">
        <span style="font-size:1.2rem; margin-right:0.6rem;">{{ groupIcon(g.type) }}</span>
        <span>
          <strong style="display:block;">{{ g.name }}</strong>
          <span style="font-size:0.8rem; color:var(--text-secondary);">그룹이 찜한 곳을 함께 보고 추가해요.</span>
        </span>
      </button>
    </div>
    <p v-else style="font-size:0.85rem; color:var(--text-secondary); margin-bottom:1rem;">아직 참여 중인 그룹이 없어요. 새 그룹을 만들어 함께 찜을 공유해보세요.</p>

    <div class="modal-actions">
      <button class="btn btn-secondary" @click="close">닫기</button>
      <button class="btn btn-primary" @click="$emit('create-group')">+ 그룹 관리 / 만들기</button>
    </div>
  </BaseModal>
</template>

<script setup>
import { computed } from 'vue';
import BaseModal from '@/components/common/BaseModal.vue';

const props = defineProps({
  modelValue: { type: Boolean, default: false },
  groups: { type: Array, default: () => [] },
});
const emit = defineEmits(['update:modelValue', 'enter-solo', 'enter-group', 'create-group']);

const open = computed({
  get: () => props.modelValue,
  set: (v) => emit('update:modelValue', v),
});

function close() {
  emit('update:modelValue', false);
}

// 그룹 유형별 아이콘: 연인=커플(하트), 친구=사람들, 가족=가족
function groupIcon(type) {
  const icons = { couple: '💑', friends: '👥', family: '👨‍👩‍👧‍👦' };
  return icons[type] || '👥';
}
</script>

<style scoped>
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
</style>
