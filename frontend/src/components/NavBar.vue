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
      <button class="btn btn--sm btn--outline-light" @click="showLogout = true">
        <LogOutIcon :size="18" /> {{ t("nav.logout") }}
      </button>
    </div>

    <!-- Hamburger button (mobile only) -->
    <!-- Mobile lang button (shown in header on mobile, hidden on desktop) -->
    <div class="navbar__lang" :class="{ 'navbar__lang--open': langOpen }">
      <div
        v-if="langOpen"
        class="navbar__lang-backdrop"
        @click="langOpen = false"
      />
      <button
        class="navbar__lang-btn"
        :aria-label="t('nav.language', 'Language')"
        @click="langOpen = !langOpen"
      >
        <GlobeIcon :size="18" />
        <span>{{ LANGS[locale]?.display ?? locale.toUpperCase() }}</span>
      </button>
      <Transition name="lang-drop">
        <div v-if="langOpen" class="navbar__lang-menu">
          <button
            v-for="(label, code) in LANGS"
            :key="code"
            class="navbar__lang-option"
            :class="{ 'navbar__lang-option--active': locale === code }"
            @click="selectLang(code)"
          >
            <span>{{ label.flag }}</span>
            <span>{{ label.name }}</span>
          </button>
        </div>
      </Transition>
    </div>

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
  GlobeIcon,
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
const langOpen = ref(false);

const LANGS = {
  fi: { flag: "🇫🇮", name: "Suomi", display: "FI" },
  en: { flag: "🇬🇧", name: "English", display: "EN" },
  lv: { flag: "🇱🇻", name: "Latviešu", display: "LV" },
  et: { flag: "🇪🇪", name: "Eesti", display: "EE" },
  ru: { flag: "🇷🇺", name: "Русский", display: "RU" },
};

function selectLang(code) {
  locale.value = code;
  localStorage.setItem("locale", code);
  langOpen.value = false;
}

function handleLogout() {
  showLogout.value = false;
  auth.logout();
  router.push("/login");
}
</script>

<style scoped></style>
