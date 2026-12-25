// The app's version (package.json), set by vite.config.js
/* global __APP_VERSION__ */
export const APP_VERSION = typeof __APP_VERSION__ !== "undefined" ? __APP_VERSION__ : "dev";
// "v0.1.0"
export const versionLabel = () => `v${APP_VERSION}`;
