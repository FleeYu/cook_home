import { defineConfig, loadEnv } from 'vite'
import vue from '@vitejs/plugin-vue'

export default defineConfig(({ mode }) => {
  const { COOK_PROXY_TARGET } = loadEnv(mode, process.cwd(), 'COOK_PROXY_')
  const target = COOK_PROXY_TARGET || 'http://127.0.0.1:5000'
  const proxy = { '/api': target, '/uploads': target }

  return {
    plugins: [vue()],
    server: { host: true, port: 5173, proxy },
    preview: { port: 4173, proxy },
  }
})
