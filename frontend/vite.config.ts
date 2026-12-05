import { defineConfig, loadEnv } from 'vite'
import react from '@vitejs/plugin-react'

// The browser always calls relative paths (/api/..., /media/...).
// The dev server forwards them to the backend, so no CORS is needed.
// BACKEND_URL (in .env.local) points to the backend; default is the local one.
export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), '')
  const proxyToBackend = {
    target: env.BACKEND_URL || 'http://localhost:8000',
    changeOrigin: true,
    // Without this header an ngrok tunnel to the backend returns its warning page instead of JSON.
    headers: { 'ngrok-skip-browser-warning': '1' },
  }

  return {
    plugins: [react()],
    server: {
      port: 5173,
      host: true,
      // Phone access goes through an HTTPS tunnel (camera and sensors require HTTPS).
      allowedHosts: ['.ngrok-free.app', '.ngrok-free.dev', '.trycloudflare.com'],
      proxy: {
        '/api': proxyToBackend,
        '/media': proxyToBackend,
      },
    },
  }
})
