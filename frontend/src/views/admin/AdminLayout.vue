<template>
  <div class="admin">
    <div class="topbar only-mobile">
      <RouterLink to="/dashboard" class="back-pill">
        <ArrowLeftIcon :size="18" /> {{ t("nav.dashboard") }}
      </RouterLink>
      <span class="eyebrow">{{ t("admin.eyebrow") }}</span>
    </div>

    <div class="page-head">
      <div>
        <span class="eyebrow only-desktop">{{ t("admin.eyebrow") }}</span>
        <h1>{{ t("admin.title") }}</h1>
      </div>
    </div>

    <nav class="admin__tabs" :aria-label="t('admin.title')">
      <RouterLink
        v-for="tab in TABS"
        :key="tab.to"
        :to="tab.to"
        class="admin__tab"
        :class="{ 'is-active': isActive(tab) }"
      >
        <span class="admin__tab-icon">
          <component :is="tab.icon" :size="16" />
          <span v-if="tab.badge && support.adminUnread" class="badge-dot" :aria-label="t('support.unread')" />
        </span>
        {{ t(tab.label) }}
      </RouterLink>
    </nav>

    <RouterView />
  </div>
</template>

<script setup>
import { useI18n } from "vue-i18n";
import { useRoute } from "vue-router";
import {
  ArrowLeftIcon,
  ChartNoAxesColumnIcon,
  LifeBuoyIcon,
  ScrollTextIcon,
  SlidersHorizontalIcon,
  UsersIcon,
} from "lucide-vue-next";
import { useSupportStore } from "../../stores/support";

const { t } = useI18n();
const route = useRoute();
const support = useSupportStore();

const TABS = [
  { to: "/admin", label: "admin.tabs.overview", icon: ChartNoAxesColumnIcon, exact: true },
  { to: "/admin/users", label: "admin.tabs.users", icon: UsersIcon },
  { to: "/admin/support", label: "admin.tabs.support", icon: LifeBuoyIcon, badge: true },
  { to: "/admin/settings", label: "admin.tabs.settings", icon: SlidersHorizontalIcon },
  { to: "/admin/audit", label: "admin.tabs.audit", icon: ScrollTextIcon },
];

const isActive = (tab) =>
  tab.exact ? route.path === tab.to : route.path.startsWith(tab.to);
</script>
