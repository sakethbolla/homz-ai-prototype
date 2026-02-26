import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    port: 3000,
    // Proxy API calls to the FastAPI backend during development.
    // Teaching: Without this, React (port 3000) can't call FastAPI (port 8000)
    // because of CORS. The proxy makes requests look like they come from
    // the same origin. In production, you'd use a reverse proxy (Nginx/CloudFront).
    proxy: {
      "/api": {
        target: "http://localhost:8000",
        changeOrigin: true,
      },
      "/health": {
        target: "http://localhost:8000",
        changeOrigin: true,
      },
    },
  },
});
