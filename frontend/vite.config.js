import { fileURLToPath, URL } from 'node:url';
import { defineConfig } from 'vite';
import vue from '@vitejs/plugin-vue';

// 개발 시 Django 백엔드 주소. SPA(:5173)에서 동일 출처처럼 보이도록 프록시한다.
const DJANGO_ORIGIN = process.env.DJANGO_ORIGIN || 'http://localhost:8000';

// Django로 그대로 흘려보낼 경로들 (API / 미디어 / 관리자 / 정적파일 / OAuth 리다이렉트)
const PROXY_PATHS = ['/api', '/media', '/admin'];
const proxy = {};
for (const p of PROXY_PATHS) {
  proxy[p] = { target: DJANGO_ORIGIN, changeOrigin: false };
}

export default defineConfig(({ command }) => ({
  plugins: [vue()],
  // dev: 루트('/')에서 서빙 / build: Django staticfiles 경로(/static/spa/)에서 서빙
  base: command === 'build' ? '/static/spa/' : '/',
  resolve: {
    alias: { '@': fileURLToPath(new URL('./src', import.meta.url)) },
  },
  server: {
    port: 5173,
    strictPort: true,
    // Django(:8000) 페이지가 이 dev 서버의 에셋을 모듈로 불러올 수 있도록 (django-vite 패턴)
    origin: 'http://localhost:5173',
    cors: true,
    // 상위 디렉터리(레포 루트)의 기존 static/css/common.css 등을 import 할 수 있도록 허용
    fs: { allow: ['..'] },
    proxy,
  },
  build: {
    outDir: '../static/spa',
    emptyOutDir: true,
  },
}));
