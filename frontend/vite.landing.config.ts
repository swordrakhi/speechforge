import { fileURLToPath } from "node:url";

import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

const here = (p: string) => fileURLToPath(new URL(p, import.meta.url));

/**
 * The public landing page, built on its own: `npm run build:landing` writes a static
 * site to dist-landing/ that needs no backend, so any static host can serve it. The
 * relative base lets it live at a sub-path (e.g. GitHub Pages).
 */
export default defineConfig({
  root: here("./landing"),
  base: "./",
  publicDir: here("./public"),
  envDir: here("."),
  plugins: [react(), tailwindcss()],
  server: {
    port: 5174,
    // The engineering figures import ml/artifacts/metrics.json from the repo root.
    fs: { allow: [here("..")] },
  },
  preview: { port: 4174 },
  build: {
    outDir: here("./dist-landing"),
    emptyOutDir: true,
  },
});
