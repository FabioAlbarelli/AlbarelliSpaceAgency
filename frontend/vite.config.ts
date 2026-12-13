import { defineConfig } from "vite";
const port = process.env.ASA_PORT || "8000";
export default defineConfig({
  server: {
    host: "127.0.0.1",
    port: 5173,
    strictPort: true,
    proxy: {
      "/api": {
        target: "http://127.0.0.1:" + port,
        ws: true,
        changeOrigin: false,
      },
    },
  },
});
