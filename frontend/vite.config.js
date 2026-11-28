import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

// 开发模式：监听所有网卡（局域网手机可直接访问），/api 代理到本地 Flask 服务
export default defineConfig({
  plugins: [vue()],
  server: {
    host: true,
    port: 5173,
    proxy: {
      '/api': 'http://127.0.0.1:5000',
      '/uploads': 'http://127.0.0.1:5000',
    },
  },
})
