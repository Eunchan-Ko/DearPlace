import { defineStore } from 'pinia';

// confirm() 의 resolve 콜백은 반응형 상태에 넣지 않고 모듈 스코프에 보관한다.
let _confirmResolve = null;

// 전역 토스트 + 모달 오케스트레이션. (기존 페이지별 show*Modal 불리언들을 통합)
export const useUiStore = defineStore('ui', {
  state: () => ({
    toast: '',
    _toastTimer: null,
    modals: {
      login: false,
      signup: false,
      nickname: false,
    },
    // 전역 확인(confirm) 대화상자 — 네이티브 confirm() 대체
    confirmBox: {
      open: false,
      title: '',
      message: '',
      confirmText: '확인',
      cancelText: '취소',
      danger: false,
    },
  }),
  actions: {
    showToast(message, ms = 2500) {
      this.toast = message;
      if (this._toastTimer) clearTimeout(this._toastTimer);
      this._toastTimer = setTimeout(() => { this.toast = ''; }, ms);
    },
    openModal(name) {
      this.modals[name] = true;
    },
    closeModal(name) {
      this.modals[name] = false;
    },
    // 네이티브 confirm() 대체. true(확인)/false(취소)를 resolve 하는 Promise 반환.
    // 예: if (await ui.confirm({ title, message })) { ... }
    confirm({ title = '', message = '', confirmText = '확인', cancelText = '취소', danger = false } = {}) {
      this.confirmBox = { open: true, title, message, confirmText, cancelText, danger };
      return new Promise((resolve) => { _confirmResolve = resolve; });
    },
    settleConfirm(result) {
      this.confirmBox.open = false;
      const resolve = _confirmResolve;
      _confirmResolve = null;
      if (resolve) resolve(Boolean(result));
    },
  },
});
