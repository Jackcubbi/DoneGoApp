<template>
  <aside class="sidebar" :aria-label="t('nav.main')">
    <RouterLink to="/dashboard" class="brand" aria-label="DoneGo App">
      <AppLogo :height="58" />
    </RouterLink>

    <nav class="sidebar__nav">
      <RouterLink to="/dashboard" class="sidebar__link" :class="dashActive">
        <LayoutGridIcon :size="18" /> {{ t("nav.dashboard") }}
      </RouterLink>
      <RouterLink to="/workcodes" class="sidebar__link">
        <ListIcon :size="18" /> {{ t("nav.workCodes") }}
      </RouterLink>
      <RouterLink to="/stats" class="sidebar__link">
        <ChartNoAxesColumnIcon :size="18" /> {{ t("nav.stats") }}
      </RouterLink>
    </nav>

    <div class="sidebar__footer">
      <div v-if="auth.user" class="sidebar__user">
        <span class="avatar avatar--sm avatar--round">{{ userInitials }}</span>
        <span class="sidebar__user-text">
          <strong>{{ auth.user.name }} {{ auth.user.surname }}</strong>
          <span>{{ auth.user.email }}</span>
          <button
            type="button"
            class="sidebar__role"
            :title="t('sheet.changeRole')"
            @click="showRole = true"
          >
            {{ auth.user.role ? t(`roles.${auth.user.role}.label`) : t("sheet.role") }}
          </button>
        </span>
      </div>
      <div class="sidebar__actions">
        <LangSwitch square up />
        <button
          type="button"
          class="btn btn--outline btn--sm"
          @click="$emit('logout')"
        >
          {{ t("nav.logout") }}
        </button>
      </div>
    </div>
    <RoleDialog v-model="showRole" />
  </aside>
</template>

<script setup>
import { computed, ref } from "vue";
import { useI18n } from "vue-i18n";
import { useRoute } from "vue-router";
import {
  LayoutGridIcon,
  ListIcon,
  ChartNoAxesColumnIcon,
} from "lucide-vue-next";
import { useAuthStore } from "../stores/auth";
import { initials } from "../utils/format";
import LangSwitch from "./LangSwitch.vue";
import AppLogo from "./AppLogo.vue";
import RoleDialog from "./RoleDialog.vue";

defineEmits(["logout"]);

const { t } = useI18n();
const auth = useAuthStore();
const route = useRoute();
const showRole = ref(false);

const userInitials = computed(() =>
  initials(`${auth.user?.name ?? ""} ${auth.user?.surname ?? ""}`),
);

// Projects and reports live "under" the dashboard
const dashActive = computed(() =>
  /^\/(projects|reports)\//.test(route.path) ? "router-link-active" : "",
);
</script>
