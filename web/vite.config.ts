import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

// Geliştirmede API aynı kaynaktan okunur: Vite bu yolları yerel FastAPI'ye
// iletir. Böylece API'ye CORS izni eklenmez (Faz C gateway'iyle aynı düzen).
const API_TARGET = "http://127.0.0.1:8000";
const API_PATHS = ["/api", "/health", "/livez", "/docs", "/openapi.json"];

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    host: "127.0.0.1",
    port: 5173,
    strictPort: true,
    proxy: Object.fromEntries(
      API_PATHS.map((path) => [path, { target: API_TARGET }]),
    ),
  },
  preview: { host: "127.0.0.1", port: 4173, strictPort: true },
  test: {
    environment: "jsdom",
    setupFiles: ["./src/test/setup.ts"],
    restoreMocks: true,
  },
});
