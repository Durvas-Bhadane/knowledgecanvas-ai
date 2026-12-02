import { defineConfig } from "vitest/config";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";
const target = process.env.API_PROXY_TARGET || "http://127.0.0.1:8001";
export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: { proxy: { "/api": target, "/health": target, "/ready": target } },
  build:{rollupOptions:{output:{manualChunks:{charts:['recharts']}}}},
  test: {
    environment: "jsdom",
    setupFiles: ["./src/test-setup.ts"],
    exclude: ["e2e/**", "node_modules/**"],
  },
});
