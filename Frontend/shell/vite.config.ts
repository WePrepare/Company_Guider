import { fileURLToPath } from "node:url";
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";

/**
 * The shell: one app that mounts every built module, on :5173.
 *
 * This is what a student uses — they should never hop between ports to move
 * from the company guider to a mock interview. Individual module apps exist
 * for focused development: see each module's own vite config, and PORTS.txt.
 */
const API_TARGET = process.env.VITE_API_BASE ?? "http://127.0.0.1:8000";
const r = (p: string) => fileURLToPath(new URL(p, import.meta.url));

export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: {
    alias: {
      "@ai/core/styles.css": r("../core/src/styles.css"),
      "@ai/core": r("../core/src/index.ts"),
      "@ai/m15-company-guider": r("../frontend_M15_Company_Guider/src/index.ts"),
    },
  },
  server: {
    port: 5173,
    // Proxy to the gateway so the browser sees one origin and CORS never comes up.
    proxy: {
      "/v1": { target: API_TARGET, changeOrigin: true },
      "/health": { target: API_TARGET, changeOrigin: true },
    },
  },
  preview: { port: 4173 },
});
