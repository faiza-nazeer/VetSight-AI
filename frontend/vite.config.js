
import { defineConfig, searchForWorkspaceRoot } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig({
  base: './',

  plugins: [react()],

  server: {
    fs: {
      allow: [
        searchForWorkspaceRoot(process.cwd()),
        'C:/VetSight-AI',
      ],
    },
  },

  build: {
    sourcemap: false,
    chunkSizeWarningLimit: 900,

    rollupOptions: {
      output: {
        manualChunks: {
          vendor: ['react', 'react-dom', 'react-router-dom', 'axios'],
          map: ['leaflet', 'react-leaflet'],
        },
      },
    },
  },
});
