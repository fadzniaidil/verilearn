import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

// https://vite.dev/config/
// In Docker the backend is reachable as http://backend:8000, not localhost.
// Outside Docker the default keeps the plain `npm run dev` workflow unchanged.
const apiProxyTarget = process.env.VITE_API_PROXY_TARGET ?? 'http://localhost:8000'

// Vite rejects Host headers it does not recognise, which blocks tunnels used for
// demos. A leading dot matches every subdomain of that tunnel provider. Set
// VITE_ALLOWED_HOSTS (comma-separated) to add more.
const allowedHosts = [
  '.ngrok-free.dev',
  '.ngrok-free.app',
  ...(process.env.VITE_ALLOWED_HOSTS ?? '')
    .split(',')
    .map((host) => host.trim())
    .filter(Boolean),
]

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    allowedHosts,
    proxy: {
      '/api': {
        target: apiProxyTarget,
        changeOrigin: true,
      },
    },
  },
})
