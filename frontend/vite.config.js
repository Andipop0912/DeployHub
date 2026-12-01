import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      '/auth': 'http://localhost:5000',
      '/applications': {
        target: 'http://localhost:5000',
        changeOrigin: true,
        bypass: (req) => {
          if (req.headers.accept && req.headers.accept.indexOf('html') !== -1) {
            return '/index.html';
          }
        }
      },
      '/dashboard': 'http://localhost:5000',
      '/deployments': {
        target: 'http://localhost:5000',
        changeOrigin: true,
        bypass: (req) => {
          if (req.headers.accept && req.headers.accept.indexOf('html') !== -1) {
            return '/index.html';
          }
        }
      },
      '/deployment-servers': 'http://localhost:5000',
      '/cloud-accounts': 'http://localhost:5000',
      '/deploy': 'http://localhost:5000',
      '/detect': 'http://localhost:5000',
      '/build': 'http://localhost:5000',
      '/stop': 'http://localhost:5000',
      '/status': 'http://localhost:5000',
      '/history': 'http://localhost:5000',
      '/logs': 'http://localhost:5000',
      '/health': 'http://localhost:5000',
    }
  }
})
