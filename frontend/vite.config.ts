import { defineConfig, loadEnv } from 'vite'
import react from '@vitejs/plugin-react'
import { fileURLToPath } from 'node:url'

const projectRoot = fileURLToPath(new URL('..', import.meta.url))

export default defineConfig(({ mode }) => {
  const rootEnv = loadEnv(mode, projectRoot, '')
  const token = process.env.API_AUTH_TOKEN || rootEnv.API_AUTH_TOKEN || ''
  const target = process.env.VITE_API_TARGET || rootEnv.VITE_API_TARGET || 'http://127.0.0.1:5000'

  return {
    base: './',
    plugins: [react()],
    server: {
      proxy: {
        '/api': {
          target,
          changeOrigin: true,
          // Injected server-side so the bearer token is never bundled into the browser.
          headers: token ? { Authorization: `Bearer ${token}` } : {},
        },
      },
    },
  }
})
