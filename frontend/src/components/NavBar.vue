<template>
  <nav class="navbar">
    <div class="navbar__brand">
      <RouterLink to="/dashboard">
        <img src="/logo.svg" alt="DoneGo" class="navbar-logo" />
      </RouterLink>
    </div>

    <div class="navbar__links" :class="{ 'navbar__links--open': menuOpen }">
      <RouterLink to="/dashboard" @click="menuOpen = false">
        <LayoutDashboardIcon :size="18" /> {{ t("nav.dashboard") }}
      </RouterLink>
      <RouterLink to="/projects/new" @click="menuOpen = false">
        <FilePlusIcon :size="18" /> {{ t("nav.newProject") }}
      </RouterLink>
      <RouterLink to="/workcodes" @click="menuOpen = false">
        <ListIcon :size="18" /> {{ t("nav.workCodes") }}
      </RouterLink>
      <RouterLink to="/stats" @click="menuOpen = false">
        <BarChart2Icon :size="18" /> {{ t("nav.stats") }}
      </RouterLink>
      <!-- Mobile-only user info + logout inside the drawer -->
      <div class="navbar__mobile-user">
        <select
          class="lang-switcher"
          :value="locale"
          @change="changeLocale($event.target.value)"
        >
          <option value="fi">🇫🇮 FI</option>
          <option value="en">🇬🇧 EN</option>
          <option value="lv">🇱🇻 LV</option>
          <option value="et">🇪🇪 ET</option>
          <option value="ru">🇷🇺 RU</option>
        </select>
        <span v-if="auth.user" class="navbar__name">
          <UserIcon :size="16" />
          {{ auth.user.name }} {{ auth.user.surname }}
        </span>

        <button
          class="btn btn--sm btn--outline-light"
          @click="
            showLogout = true;
            menuOpen = false;
          "
        >
          <LogOutIcon :size="16" /> {{ t("nav.logout") }}
        </button>
      </div>
    </div>

    <div class="navbar__user">
      <span v-if="auth.user" class="navbar__name">
        <UserIcon :size="18" />
        {{ auth.user.name }} {{ auth.user.surname }}
      </span>
      <select
        class="lang-switcher"
        :value="locale"
        @change="changeLocale($event.target.value)"
      >
        <option value="fi">🇫🇮 FI</option>
        <option value="en">🇬🇧 EN</option>
        <option value="lv">🇱🇻 LV</option>
        <option value="et">🇪🇪 ET</option>
        <option value="ru">🇷🇺 RU</option>
      </select>
      <button class="btn btn--sm btn--outline-light" @click="showLogout = true">
        <LogOutIcon :size="18" /> {{ t("nav.logout") }}
      </button>
    </div>

    <!-- Hamburger button (mobile only) -->
    <button
      class="navbar__hamburger"
      :class="{ 'navbar__hamburger--open': menuOpen }"
      :aria-expanded="menuOpen"
      :aria-label="t('nav.toggleMenu')"
      @click="menuOpen = !menuOpen"
    >
      <span /><span /><span />
    </button>
  </nav>

  <!-- Backdrop -->
  <div v-if="menuOpen" class="navbar__backdrop" @click="menuOpen = false" />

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
</template>

<script setup>
import {
  LayoutDashboardIcon,
  FilePlusIcon,
  ListIcon,
  BarChart2Icon,
  UserIcon,
  LogOutIcon,
} from "lucide-vue-next";
import { ref } from "vue";
import { useI18n } from "vue-i18n";
import { useAuthStore } from "../stores/auth";
import { useRouter } from "vue-router";
import ConfirmModal from "./ConfirmModal.vue";

const { t, locale } = useI18n();
const auth = useAuthStore();
const router = useRouter();
const showLogout = ref(false);
const menuOpen = ref(false);

function changeLocale(lang) {
  locale.value = lang;
  localStorage.setItem("locale", lang);
}

function handleLogout() {
  showLogout.value = false;
  auth.logout();
  router.push("/login");
}
</script>

<style scoped>
.lang-switcher {
  background: transparent;
  border: 1px solid rgba(255, 255, 255, 0.35);
  border-radius: 6px;
  color: inherit;
  cursor: pointer;
  font-size: 0.8rem;
  padding: 4px 6px;
}
.lang-switcher option {
  background: #1e293b;
  color: #fff;
}
</style>
