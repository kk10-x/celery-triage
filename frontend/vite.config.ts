import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// Relative base so the same build works at any mount path — served from root
// in local dev and behind a /celery-triage/ prefix when bella-ingress strips
// it. Runtime URLs are resolved against document.baseURI (see src/api.ts), so
// no build-time host or path is baked in.
export default defineConfig({
  base: './',
  plugins: [react(), tailwindcss()],
  server: {
    proxy: {
      '/api': 'http://localhost:8000',
    },
  },
})
