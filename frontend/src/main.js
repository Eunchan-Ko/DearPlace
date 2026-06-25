import { createApp } from 'vue';
import { createPinia } from 'pinia';

// 기존 디자인 시스템을 단일 출처로 그대로 재사용 (레포 루트 static/css/common.css)
import '../../static/css/common.css';
import './styles/shared.css';

import App from './App.vue';
import router from './router';

const app = createApp(App);
app.use(createPinia());
app.use(router);
app.mount('#app');
