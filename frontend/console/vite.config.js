import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
// Served by the Frappe site at /assets/aintrix_os/console/ or at /console/ behind nginx; relative base works for both.
export default defineConfig({ plugins: [vue()], base: './', build: { outDir: 'dist', emptyOutDir: true } })
