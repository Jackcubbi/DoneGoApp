<template>
  <div id="app">
    <!-- Signed-in app: sidebar on desktop, tab bar on mobile -->
    <template v-if="inApp">
      <AppSidebar @logout="showLogout = true" />
      <main class="app-main">
        <div
          v-if="showAnnouncement"
          class="announce app-announce"
          :class="`announce--${appConfig.announcement.level}`"
          role="status"
        >
          <InfoIcon v-if="appConfig.announcement.level === 'info'" :size="18" />
          <TriangleAlertIcon v-else :size="18" />
          <span>{{ appConfig.announcement.text }}</span>
          <button type="button" class="announce__close" :aria-label="t('admin.settings.dismiss')" @click="dismiss">
            <XIcon :size="16" />
          </button>
        </div>
        <RouterView />
        <TimerPill />
      </main>
      <AppTabBar v-if="!route.meta.hideTabbar" />
      <AppSheets @logout="showLogout = true" />
      <ConfirmModal
        v-model="showLogout"
        :title="t('nav.logoutTitle')"
        :message="t('nav.logoutMsg')"
        :confirm-label="t('nav.logout')"
        icon="logout"
        variant="warning"
        @confirm="handleLogout"
        @cancel="showLogout = false"
      />
      <!-- Accounts made before roles existed pick one once -->
      <RoleDialog :model-value="needsRole" required />
    </template>

    <!-- Public and guest pages -->
    <template v-else>
      <main
        :class="['main-content', { 'main-content--full': route.meta.public || route.meta.guest }]"
      >
        <RouterView />
      </main>
    </template>
  </div>
</template>

<script setup>
import { computed, onMounted, ref, watch } from "vue";
import { useI18n } from "vue-i18n";
import { useRoute, useRouter } from "vue-router";
import { useAuthStore } from "./stores/auth";
import AppSidebar from "./components/AppSidebar.vue";
import AppTabBar from "./components/AppTabBar.vue";
import AppSheets from "./components/AppSheets.vue";
import ConfirmModal from "./components/ConfirmModal.vue";
import RoleDialog from "./components/RoleDialog.vue";
import TimerPill from "./components/TimerPill.vue";
import { useTimerStore } from "./stores/timer";
import { InfoIcon, TriangleAlertIcon, XIcon } from "lucide-vue-next";
import { useAppConfigStore } from "./stores/appConfig";
import { useSupportStore } from "./stores/support";
import { useFirmsStore } from "./stores/firms";

const { t } = useI18n();
const auth = useAuthStore();
const route = useRoute();
const router = useRouter();
const showLogout = ref(false);
const needsRole = computed(() => !!auth.user && !auth.user.role);

// Announcement banner set by an admin; hiding it remembers that exact text
const appConfig = useAppConfigStore();
const support = useSupportStore();
const firms = useFirmsStore();
const timer = useTimerStore();

// Support badges refresh while someone is signed in
watch(
  () => auth.user?.id,
  (id) => {
    if (id) {
      support.startPolling();
      firms.loadMine().catch(() => {});
      timer.load();
    } else {
      support.stopPolling();
      firms.reset();
      timer.reset();
    }
  },
  { immediate: true },
);
const DISMISS_KEY = "announcement_dismissed";
const dismissed = ref(localStorage.getItem(DISMISS_KEY) ?? "");
const showAnnouncement = computed(() => {
  const a = appConfig.announcement;
  return !!a?.active && !!a.text && dismissed.value !== a.text;
});
function dismiss() {
  dismissed.value = appConfig.announcement.text;
  localStorage.setItem(DISMISS_KEY, dismissed.value);
}

const inApp = computed(
  () => auth.isLoggedIn && !route.meta.public && !route.meta.guest,
);

function handleLogout() {
  showLogout.value = false;
  auth.logout();
  router.push("/login");
}

onMounted(async () => {
  appConfig.load();
  if (auth.isLoggedIn && !auth.user) {
    try {
      await auth.fetchMe();
    } catch {
      auth.logout();
    }
  }
});
</script>
