<template>
  <nav class="tabbar" :aria-label="t('nav.main')">
    <RouterLink to="/dashboard" class="tabbar__item" :class="dashActive">
      <LayoutGridIcon :size="22" />
      <span>{{ t("nav.dashboard") }}</span>
    </RouterLink>
    <RouterLink to="/stats" class="tabbar__item">
      <ChartNoAxesColumnIcon :size="22" />
      <span>{{ t("nav.statsShort") }}</span>
    </RouterLink>
    <button
      type="button"
      class="tabbar__fab"
      :aria-label="t('nav.create')"
      @click="ui.open('create')"
    >
      <PlusIcon :size="26" :stroke-width="2.5" />
    </button>
    <RouterLink to="/workcodes" class="tabbar__item">
      <ListIcon :size="22" />
      <span>{{ t("nav.workCodes") }}</span>
    </RouterLink>
    <button
      type="button"
      class="tabbar__item"
      :class="{ 'tabbar__item--active': ui.sheet === 'profile' }"
      @click="ui.open('profile')"
    >
      <UserRoundIcon :size="22" />
      <span>{{ t("nav.profile") }}</span>
    </button>
  </nav>
</template>

<script setup>
import { computed } from "vue";
import { useI18n } from "vue-i18n";
import { useRoute } from "vue-router";
import {
  LayoutGridIcon,
  ChartNoAxesColumnIcon,
  PlusIcon,
  ListIcon,
  UserRoundIcon,
} from "lucide-vue-next";
import { useUiStore } from "../stores/ui";

const { t } = useI18n();
const ui = useUiStore();
const route = useRoute();

const dashActive = computed(() =>
  /^\/(projects|reports)\//.test(route.path) ? "router-link-active" : "",
);
</script>
