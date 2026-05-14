import path from 'path'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

export default defineConfig(() => ({
  plugins: [react()],
  base: '/',
  resolve: {
    alias: {
      '@': path.resolve(__dirname, './src'),
    },
  },
  server: {
    host: true,
    proxy: {
      '/agent': 'http://localhost:8000',
      '/runs': 'http://localhost:8000',
      '/stream': 'http://localhost:8000',
      '/skills': 'http://localhost:8000',
      '/sessions': 'http://localhost:8000',
      '/setup': 'http://localhost:8000',
      '/health': 'http://localhost:8000',
      '/ws': { target: 'http://localhost:8000', ws: true },
      '/connector': 'http://localhost:8000',
    },
  },
}))
