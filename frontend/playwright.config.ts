import { defineConfig } from "@playwright/test";
export default defineConfig({
  testDir: "./tests",
  use: {
    channel: "msedge",
    viewport: { width: 1920, height: 1080 },
    baseURL: process.env.ASA_URL || "http://127.0.0.1:8000",
  },
  workers: 1,
});
