import react from '@vitejs/plugin-react';
import { defineConfig } from 'vite';

// Proxies /api to the Django dev server so no CORS setup is needed locally.
export default defineConfig({
  plugins: [react()],
  server: { proxy: { '/api': 'http://localhost:8000' } },
});
