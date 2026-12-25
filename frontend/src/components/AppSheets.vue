<template>
  <Transition name="sheet">
    <div
      v-if="ui.sheet"
      class="sheet-backdrop"
      @click.self="ui.close()"
      @keydown.esc="ui.close()"
    >
      <div
        ref="panel"
        class="sheet"
        role="dialog"
        aria-modal="true"
        :aria-label="ui.sheet === 'profile' ? t('nav.profile') : t('nav.create')"
        tabindex="-1"
      >
        <div class="sheet__handle" />

        <!-- Create: new project, or a new report for a project -->
        <template v-if="ui.sheet === 'create'">
          <h2 class="sheet__title">{{ t("sheet.createTitle") }}</h2>
          <button
            type="button"
            class="btn btn--outline btn--block btn--lg"
            @click="go('/projects/new')"
          >
            <FolderPlusIcon :size="18" /> {{ t("nav.newProject") }}
          </button>

          <div class="sheet__section">
            <p class="sheet__label">{{ t("sheet.newReportFor") }}</p>
            <div v-if="projects.length" class="list-card">
              <button
                v-for="(p, i) in projects"
                :key="p.id"
                type="button"
                class="row sheet-row"
                @click="go(`/reports/new?project_id=${p.id}`)"
              >
                <span class="avatar avatar--sm" :class="{ 'avatar--grey': i % 2 }">
                  {{ initials(p.name) }}
                </span>
                <span class="row__body">
                  <span class="row__title">{{ p.name }}</span>
                  <span v-if="p.address" class="row__sub">{{ p.address }}</span>
                </span>
                <span class="row__end"><FilePlusIcon :size="18" /></span>
              </button>
            </div>
            <p v-else class="text-muted">{{ t("sheet.noProjects") }}</p>
          </div>
        </template>

        <!-- Profile: user, language, logout -->
        <template v-else-if="ui.sheet === 'profile'">
          <div v-if="auth.user" class="sheet-profile">
            <UserAvatar />
            <span>
              <strong>{{ auth.user.name }} {{ auth.user.surname }}</strong>
              <span>{{ auth.user.email }}</span>
            </span>
          </div>

          <div v-if="auth.user" class="sheet__section">
            <button type="button" class="sheet-role" @click="go('/settings')">
              <component :is="roleIcon(auth.user.role)" v-if="auth.user.role" :size="20" />
              <span>{{ auth.user.role ? t(`roles.${auth.user.role}.label`) : t("sheet.role") }}</span>
              <span class="sheet-role__change">
                <SettingsIcon :size="16" /> {{ t("nav.settings") }}
              </span>
            </button>
          </div>

          <div v-if="auth.user" class="sheet__section">
            <button type="button" class="sheet-role" @click="go('/notifications')">
              <BellIcon :size="20" />
              <span>{{ t("nav.notifications") }}</span>
              <span v-if="notes.count" class="count-badge">{{ notes.count }}</span>
            </button>
            <button v-if="firms.managed.length" type="button" class="sheet-role" @click="go('/firm')">
              <BriefcaseIcon :size="20" />
              <span>{{ t("nav.firm") }}</span>
            </button>
            <button type="button" class="sheet-role" @click="go('/support')">
              <LifeBuoyIcon :size="20" />
              <span>{{ t("nav.support") }}</span>
              <span v-if="support.unread" class="count-badge">{{ support.unread }}</span>
            </button>
            <button v-if="auth.user.is_admin" type="button" class="sheet-role" @click="go('/admin')">
              <ShieldIcon :size="20" />
              <span>{{ t("nav.admin") }}</span>
              <span v-if="support.adminUnread" class="count-badge">{{ support.adminUnread }}</span>
            </button>
          </div>

          <div class="sheet__section">
            <p class="sheet__label">{{ t("nav.language") }}</p>
            <button
              v-for="(lang, code) in LANGS"
              :key="code"
              type="button"
              class="lang-option"
              :class="{ 'lang-option--active': locale === code }"
              @click="setLocale(locale, code)"
            >
              <span>{{ lang.flag }}</span>
              <span>{{ lang.name }}</span>
            </button>
          </div>

          <div class="sheet__section">
            <button
              type="button"
              class="btn btn--outline btn--block btn--lg"
              @click="logout"
            >
              <LogOutIcon :size="18" /> {{ t("nav.logout") }}
            </button>
          </div>
          <p class="app-version">DoneGo {{ versionLabel() }}</p>
        </template>
      </div>
    </div>
  </Transition>
</template>

<script setup>
import { versionLabel } from "../utils/version";
import { computed, nextTick, ref, watch } from "vue";
import { useI18n } from "vue-i18n";
import { useRouter } from "vue-router";
import { BellIcon, BriefcaseIcon, FolderPlusIcon, FilePlusIcon, LifeBuoyIcon, LogOutIcon, SettingsIcon, ShieldIcon } from "lucide-vue-next";
import { useUiStore } from "../stores/ui";
import { useAuthStore } from "../stores/auth";
import { useSupportStore } from "../stores/support";
import { useFirmsStore } from "../stores/firms";
import { useNotificationsStore } from "../stores/notifications";
import { roleIcon } from "../constants/roles";
import UserAvatar from "./UserAvatar.vue";
import { useProjectsStore } from "../stores/projects";
import { initials } from "../utils/format";
import { LANGS, setLocale } from "../utils/languages";

const emit = defineEmits(["logout"]);

const { t, locale } = useI18n();
const ui = useUiStore();
const auth = useAuthStore();
const support = useSupportStore();
const firms = useFirmsStore();
const notes = useNotificationsStore();
const projectsStore = useProjectsStore();
const router = useRouter();
const panel = ref(null);

const projects = computed(() => projectsStore.projects);
watch(
  () => ui.sheet,
  async (sheet) => {
    if (!sheet) return;
    if (sheet === "create" && !projectsStore.projects.length) {
      projectsStore.fetchProjects().catch(() => {});
    }
    await nextTick();
    panel.value?.focus();
  },
);

// Close on navigation (e.g. browser back)
watch(
  () => router.currentRoute.value.fullPath,
  () => ui.close(),
);

function go(path) {
  ui.close();
  router.push(path);
}

function logout() {
  ui.close();
  emit("logout");
}
</script>

<style scoped>
.sheet-row {
  width: 100%;
  border: none;
  background: none;
  text-align: left;
  font: inherit;
  min-height: 64px;
}

.sheet-profile {
  display: flex;
  align-items: center;
  gap: 12px;
  padding-bottom: 4px;
}

.sheet-profile > span:last-child {
  display: flex;
  flex-direction: column;
  min-width: 0;
}

.sheet-profile strong {
  color: #111a21;
  font-size: 1.05rem;
}

.sheet-profile > span:last-child > span {
  color: #6b7682;
  font-size: 0.85rem;
}

.sheet-role {
  display: flex;
  align-items: center;
  gap: 10px;
  width: 100%;
  min-height: 52px;
  padding: 0 14px;
  border: 1px solid #e2e7ed;
  border-radius: 14px;
  background: #fff;
  font: inherit;
  font-weight: 600;
  color: #111a21;
  text-align: left;
  cursor: pointer;
}

.sheet-role svg {
  color: #00b384;
  flex-shrink: 0;
}

.sheet-role__change {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  margin-left: auto;
  color: #00b384;
  font-size: 0.875rem;
}

.sheet:focus {
  outline: none;
}
</style>
