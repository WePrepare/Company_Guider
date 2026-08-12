import { fileURLToPath } from "node:url";
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";

/**
 * M15 running ALONE on its reserved port 5215 (PORTS.txt).
 *
 * For focused development and debugging without the rest of the app in the
 * way. Students use the shell on :5173, which mounts this same module — the
 * components are identical either way, so what you fix here is what they get.
 */
const API_TARGET = process.env.VITE_API_BASE ?? "http://127.0.0.1:8000";
const r = (p: string) => fileURLToPath(new URL(p, import.meta.url));

export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: {
    alias: {
      "@ai/core/styles.css": r("../core/src/styles.css"),
      "@ai/core": r("../core/src/index.ts"),
    },
  },
  server: {
    port: 5215,
    proxy: {
      // Point at the gateway (:8000) or at M15 standalone (:8115) — both serve
      // the same routes. See PORTS.txt.
      "/v1": { target: API_TARGET, changeOrigin: true },
      "/health": { target: API_TARGET, changeOrigin: true },
    },
  },
});
