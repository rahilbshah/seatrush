import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

const BACKEND_URL = process.env.BACKEND_URL ?? "http://localhost:8000";

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    port: 5173,
    strictPort: true,
    // The browser only talks to this server, so no CORS setup, and the session cookie just works.
    // The /api prefix keeps API paths apart from page paths: both have an /events.
    proxy: {
      "/api": { target: BACKEND_URL, rewrite: (path) => path.replace(/^\/api/, "") },
    },
  },
  test: { environment: "jsdom" },
});
