<template>
  <!-- A running timer stays in sight on every page; it opens the dashboard card -->
  <RouterLink
    v-if="timer.running && route.path !== '/dashboard'"
    to="/dashboard"
    class="timer-pill"
    :class="{ 'is-paused': timer.paused }"
    :aria-label="t('timer.open')"
    data-timer-pill
  >
    <span class="timer-pill__dot" aria-hidden="true" />
    <span class="timer-pill__name">{{ timer.entry.project_name }}</span>
    <strong>{{ timer.paused ? t("timer.onBreakShort") : clock(timer.workedSeconds) }}</strong>
  </RouterLink>
</template>

<script setup>
import { useI18n } from "vue-i18n";
import { useRoute } from "vue-router";
import { clock, useTimerStore } from "../stores/timer";

const { t } = useI18n();
const route = useRoute();
const timer = useTimerStore();
</script>
