/// <reference types="vitest/config" />
import { fileURLToPath, URL } from 'node:url'
import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: {
    alias: {
      '@': fileURLToPath(new URL('./src', import.meta.url)),
      // Motor ile site arasındaki ortak veri biçimi deponun docs/ klasöründe durur.
      '@docs': fileURLToPath(new URL('../docs', import.meta.url)),
    },
  },
  server: {
    // ../docs/sample-result.json dosyasını geliştirme sunucusunda okuyabilmek için.
    fs: { allow: ['..'] },
  },
  test: {
    environment: 'jsdom',
    setupFiles: ['./src/test/setup.ts'],
    css: false,
  },
})
