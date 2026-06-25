<template>
  <div class="sidebar-panel" :style="sidebarStyle">
    <!-- 모바일 바텀시트 드래그 핸들 -->
    <div class="sheet-drag-handle" @mousedown="startDrag" @touchstart="startDrag">
      <div class="handle-bar"></div>
    </div>
    <slot />
  </div>
</template>

<script setup>
import { computed } from 'vue';

const props = defineProps({
  isMobile: { type: Boolean, default: false },
  height: { type: Number, default: 0 },
  // 드래그 중 지도 중심 보정을 위해 카카오 map 인스턴스를 받는다.
  map: { type: Object, default: null },
});
const emit = defineEmits(['update:height']);

const sidebarStyle = computed(() => {
  if (props.isMobile && props.height > 0) {
    return { height: `${props.height}px` };
  }
  return {};
});

// mobileLayout.js calculateNewSheetHeight 동작 그대로 이식.
function calculateNewSheetHeight(startY, currentY, startHeight) {
  const deltaY = startY - currentY;
  const minHeight = 120;
  const maxHeight = Math.round(window.innerHeight * 0.85);
  return Math.max(minHeight, Math.min(maxHeight, startHeight + deltaY));
}

function startDrag(e) {
  if (e.type !== 'touchstart') e.preventDefault();
  const startY = e.touches ? e.touches[0].clientY : e.clientY;
  const startHeight = props.height;

  // 드래그 시작 시점의 시각적 지도 중심을 고정해 시트 높이 변화에 따라 보정한다.
  let activeLatLng = null;
  if (props.map) {
    const currentProj = props.map.getProjection();
    if (currentProj) {
      const mapCenterPt = currentProj.pointFromCoords(props.map.getCenter());
      mapCenterPt.y -= Math.round(startHeight / 2);
      activeLatLng = currentProj.coordsFromPoint(mapCenterPt);
    }
  }

  const onDrag = (moveEvent) => {
    const currentY = moveEvent.touches ? moveEvent.touches[0].clientY : moveEvent.clientY;
    const newHeight = calculateNewSheetHeight(startY, currentY, startHeight);
    emit('update:height', newHeight);

    if (props.map && activeLatLng) {
      const proj = props.map.getProjection();
      if (proj) {
        const containerPoint = proj.pointFromCoords(activeLatLng);
        containerPoint.y += Math.round(newHeight / 2);
        const offsetLatLng = proj.coordsFromPoint(containerPoint);
        props.map.setCenter(offsetLatLng);
      }
    }
  };

  const endDrag = () => {
    window.removeEventListener('mousemove', onDrag);
    window.removeEventListener('mouseup', endDrag);
    window.removeEventListener('touchmove', onDrag);
    window.removeEventListener('touchend', endDrag);
  };

  window.addEventListener('mousemove', onDrag);
  window.addEventListener('mouseup', endDrag);
  window.addEventListener('touchmove', onDrag, { passive: false });
  window.addEventListener('touchend', endDrag);
}
</script>

<style scoped>
.sidebar-panel {
  display: flex;
  flex-direction: column;
  gap: 1.25rem;
  height: 100%;
  overflow-y: hidden;
  padding-right: 0.5rem;
}
.sidebar-panel::-webkit-scrollbar {
  width: 6px;
}
.sidebar-panel::-webkit-scrollbar-thumb {
  background: rgba(0, 0, 0, 0.08);
  border-radius: 10px;
}

/* 데스크톱: 드래그 핸들 숨김 */
.sheet-drag-handle {
  display: none;
}

@media (max-width: 1023px) {
  .sidebar-panel {
    position: absolute;
    bottom: 0;
    left: 0;
    right: 0;
    z-index: 10;
    background: rgba(255, 255, 255, 0.96);
    backdrop-filter: blur(20px);
    -webkit-backdrop-filter: blur(20px);
    border-top: 1px solid rgba(0, 0, 0, 0.08);
    border-radius: 24px 24px 0 0;
    box-shadow: 0 -10px 30px rgba(0, 0, 0, 0.12);
    padding: 0 1.25rem 1.5rem 1.25rem;
    overflow-y: hidden;
    gap: 0.75rem;
    display: flex;
    flex-direction: column;
  }

  .sheet-drag-handle {
    display: flex;
    justify-content: center;
    align-items: center;
    width: 100%;
    height: 28px;
    cursor: ns-resize;
    flex-shrink: 0;
    user-select: none;
    touch-action: none;
    margin-top: 0.2rem;
  }

  .handle-bar {
    width: 44px;
    height: 5px;
    background: rgba(0, 0, 0, 0.15);
    border-radius: 10px;
    transition: background 0.2s ease;
  }

  .sheet-drag-handle:hover .handle-bar {
    background: rgba(0, 0, 0, 0.25);
  }
}
</style>
