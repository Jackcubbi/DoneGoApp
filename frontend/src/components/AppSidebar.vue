<template>
  <aside class="sidebar" :aria-label="t('nav.main')">
    <RouterLink to="/dashboard" class="brand" aria-label="DoneGo App">
      <AppLogo :height="58" />
    </RouterLink>

    <nav class="sidebar__nav">
      <RouterLink to="/dashboard" class="sidebar__link" :class="dashActive">
        <LayoutGridIcon :size="18" /> {{ t("nav.dashboard") }}
      </RouterLink>
      <RouterLink v-if="firms.managed.length" to="/firm" class="sidebar__link" :class="firmActive">
        <BriefcaseIcon :size="18" /> {{ t("nav.firm") }}
      </RouterLink>
      <RouterLink to="/workcodes" class="sidebar__link">
        <ListIcon :size="18" /> {{ t("nav.workCodes") }}
      </RouterLink>
      <RouterLink to="/stats" class="sidebar__link">
        <ChartNoAxesColumnIcon :size="18" /> {{ t("nav.stats") }}
      </RouterLink>
    </nav>

    <div class="sidebar__footer">
      <!-- Notifications, help and admin sit apart from the everyday links, above the account -->
      <nav class="sidebar__nav sidebar__nav--bottom" :aria-label="t('nav.help')">
        <RouterLink to="/notifications" class="sidebar__link">
          <BellIcon :size="18" /> {{ t("nav.notifications") }}
          <span v-if="notes.count" class="count-badge" :aria-label="t('support.unreadCount', { n: notes.count })">{{ notes.count }}</span>
        </RouterLink>
        <RouterLink to="/support" class="sidebar__link">
          <LifeBuoyIcon :size="18" /> {{ t("nav.support") }}
          <span v-if="support.unread" class="count-badge" :aria-label="t('support.unreadCount', { n: support.unread })">{{ support.unread }}</span>
        </RouterLink>
        <RouterLink v-if="auth.user?.is_admin" to="/admin" class="sidebar__link">
          <ShieldIcon :size="18" /> {{ t("nav.admin") }}
          <span v-if="support.adminUnread" class="count-badge" :aria-label="t('support.unreadCount', { n: support.adminUnread })">{{ support.adminUnread }}</span>
        </RouterLink>
      </nav>
      <RouterLink
        v-if="auth.user"
        to="/settings"
        class="sidebar__user"
        :title="t('nav.settings')"
      >
        <UserAvatar class="avatar--sm" />
        <span class="sidebar__user-text">
          <strong>{{ auth.user.name }} {{ auth.user.surname }}</strong>
          <span>{{ auth.user.email }}</span>
          <span v-if="auth.user.role" class="sidebar__role">
            {{ t(`roles.${auth.user.role}.label`) }}
          </span>
        </span>
        <SettingsIcon :size="16" class="sidebar__gear" />
      </RouterLink>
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
      <p class="app-version" data-app-version>DoneGo {{ versionLabel() }}</p>
    </div>
  </aside>
</template>

<script setup>
import { computed } from "vue";
import { useI18n } from "vue-i18n";
import { useRoute } from "vue-router";
import { versionLabel } from "../utils/version";
import {
  LayoutGridIcon,
  ListIcon,
  ChartNoAxesColumnIcon,
  BellIcon,
  BriefcaseIcon,
  LifeBuoyIcon,
  SettingsIcon,
  ShieldIcon,
} from "lucide-vue-next";
import { useAuthStore } from "../stores/auth";
import { useSupportStore } from "../stores/support";
import { useFirmsStore } from "../stores/firms";
import { useNotificationsStore } from "../stores/notifications";
import LangSwitch from "./LangSwitch.vue";
import AppLogo from "./AppLogo.vue";
import UserAvatar from "./UserAvatar.vue";

defineEmits(["logout"]);

const { t } = useI18n();
const auth = useAuthStore();
const support = useSupportStore();
const firms = useFirmsStore();
const notes = useNotificationsStore();
const firmActive = computed(() => (route.path.startsWith("/firm/") ? "router-link-active" : ""));
const route = useRoute();

// Projects and reports live "under" the dashboard
const dashActive = computed(() =>
  /^\/(projects|reports)\//.test(route.path) ? "router-link-active" : "",
);
</script>
