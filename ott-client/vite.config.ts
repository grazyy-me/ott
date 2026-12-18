import path from 'path'
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

// https://vite.dev/config/
// `--mode demo` (npm run build:demo) builds the website-only demo: no server, sample catalog
export default defineConfig(({ mode }) => ({
  plugins: [react(), tailwindcss()],
  resolve: {
    alias: {
      '@': path.resolve(__dirname, './src'),
    },
  },
  define:
    mode === 'demo'
      ? { 'import.meta.env.VITE_DEMO': JSON.stringify('true') }
      : undefined,
  server: { port: 5173 },
}))
