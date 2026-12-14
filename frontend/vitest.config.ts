import { defineConfig } from "vitest/config";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  test: {
    environment: "jsdom",
    setupFiles: "./src/test/setup.ts",
    globals: true,
    // Dexie/fake-indexeddb tests intentionally share browser-like globals;
    // parallel files can close another test's database between seed and read.
    fileParallelism: false,
    include: ["src/**/*.{test,spec}.{js,ts,jsx,tsx}"],
    exclude: ["e2e/**"],
  },
});
