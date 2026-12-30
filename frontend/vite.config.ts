import { defineConfig } from "vite";

const proxy = {
  "/v1": { target: "http://127.0.0.1:8000", changeOrigin: true },
  "/health": { target: "http://127.0.0.1:8000", changeOrigin: true },
};
export default defineConfig({
  server: { host: "127.0.0.1", port: 5173, strictPort: true, cors: false, proxy,
    fs: { strict: true } },
  preview: { host: "127.0.0.1", port: 4173, strictPort: true, cors: false, proxy },
  build: { sourcemap: false },
});
