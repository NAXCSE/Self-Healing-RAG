import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Dev server config. The /api proxy here is used ONLY by local `npm run dev`;
// in Docker the frontend is served by nginx, which does its own /api proxy
// (see nginx.conf). No Node `process` global is referenced, so no @types/node
// is required to type-check this file.
export default defineConfig({
  plugins: [react()],
  server: {
    host: true,
    port: 5173,
    proxy: {
      "/api": {
        target: "http://localhost:8000",
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api/, ""),
      },
    },
  },
});
