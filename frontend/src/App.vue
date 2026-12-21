<template>
  <div id="app">
    <!-- Signed-in app: sidebar on desktop, tab bar on mobile -->
    <template v-if="inApp">
      <AppSidebar @logout="showLogout = true" />
      <main class="app-main">
        <RouterView />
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
import { computed, onMounted, ref } from "vue";
import { useI18n } from "vue-i18n";
import { useRoute, useRouter } from "vue-router";
import { useAuthStore } from "./stores/auth";
import AppSidebar from "./components/AppSidebar.vue";
import AppTabBar from "./components/AppTabBar.vue";
import AppSheets from "./components/AppSheets.vue";
import ConfirmModal from "./components/ConfirmModal.vue";
import RoleDialog from "./components/RoleDialog.vue";

const { t } = useI18n();
const auth = useAuthStore();
const route = useRoute();
const router = useRouter();
const showLogout = ref(false);
const needsRole = computed(() => !!auth.user && !auth.user.role);

const inApp = computed(
  () => auth.isLoggedIn && !route.meta.public && !route.meta.guest,
);

function handleLogout() {
  showLogout.value = false;
  auth.logout();
  router.push("/login");
}

onMounted(async () => {
  if (auth.isLoggedIn && !auth.user) {
    try {
      await auth.fetchMe();
    } catch {
      auth.logout();
    }
  }
});
</script>
