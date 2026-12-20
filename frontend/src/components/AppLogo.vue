<template>
  <img
    src="/logo.svg"
    alt="DoneGo App"
    class="app-logo"
    :class="{ 'app-logo--light': light }"
    :height="height"
    :width="Math.round(height * RATIO)"
  />
</template>

<script setup>
// The original hand-drawn DoneGo logo (infinity mark + "DONEGO APP" badge)
defineProps({
  height: { type: Number, default: 48 },
  // White version for dark backgrounds
  light: { type: Boolean, default: false },
});

// Width / height of the logo's viewBox in public/logo.svg
const RATIO = 296.08 / 135.71;
</script>
