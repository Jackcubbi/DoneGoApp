import { defineConfig } from "vitest/config";
import vue from "@vitejs/plugin-vue";

// Separate config for Vitest — excludes the PWA plugin which causes
// asset resolution errors in the jsdom test environment.
// transformAssetUrls:false stops @vitejs/plugin-vue from converting
// <img src="..."> attributes into JS import() calls (breaks on Windows).
export default defineConfig({
  plugins: [vue({ template: { transformAssetUrls: false } })],
  test: {
    environment: "jsdom",
    globals: true,
    include: ["src/**/*.{test,spec}.{js,ts}"],
    coverage: {
      provider: "v8",
      reporter: ["text", "html"],
      include: ["src/**/*.{js,vue}"],
    },
  },
});
