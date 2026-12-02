
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import { rollup } from '@rollup/wasm-node'

export default defineConfig({
  plugins: [react()],
  build: {
    rollupOptions: {},
  },
  server: {
    port: 5173,
    proxy: {
      '/api': 'http://127.0.0.1:8000',
      '/uploads': 'http://127.0.0.1:8000',
    },
  },
})
