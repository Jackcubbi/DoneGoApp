<template>
  <div class="admin firm">
    <div class="topbar only-mobile">
      <RouterLink to="/dashboard" class="back-pill">
        <ArrowLeftIcon :size="18" /> {{ t("nav.dashboard") }}
      </RouterLink>
      <span class="eyebrow">{{ t("firm.eyebrow") }}</span>
    </div>

    <p v-if="error" class="auth-error">{{ error }}</p>
    <div v-else-if="!firm" class="skeleton" style="height: 120px" />
    <template v-else>
      <div class="page-head">
        <div>
          <span class="eyebrow only-desktop">{{ t("firm.eyebrow") }}</span>
          <h1>{{ firm.name }}</h1>
          <p class="page-head__sub">
            <template v-if="firm.business_id">{{ firm.business_id }} · </template>
            {{ t(`firm.roles.${firm.my_role}`) }} · {{ t("firm.memberCount", { n: firm.member_count }) }}
          </p>
        </div>
        <select
          v-if="firms.managed.length > 1"
          class="firm__switch"
          :value="firm.id"
          :aria-label="t('firm.switch')"
          @change="router.push(`/firm/${$event.target.value}`)"
        >
          <option v-for="f in firms.managed" :key="f.id" :value="f.id">{{ f.name }}</option>
        </select>
      </div>

      <nav class="admin__tabs firm__tabs" :aria-label="firm.name">
        <RouterLink
          v-for="tab in TABS"
          :key="tab.to"
          :to="base + tab.to"
          class="admin__tab"
          :class="{ 'is-active': isActive(tab) }"
        >
          <component :is="tab.icon" :size="16" /> {{ t(tab.label) }}
        </RouterLink>
      </nav>

      <RouterView :key="`${firm.id}`" :firm="firm" @changed="load" />
    </template>
  </div>
</template>

<script setup>
import { computed, onMounted, ref, watch } from "vue";
import { useI18n } from "vue-i18n";
import { useRoute, useRouter } from "vue-router";
import {
  ArrowLeftIcon,
  ChartNoAxesColumnIcon,
  ClipboardCheckIcon,
  FolderIcon,
  HandshakeIcon,
  SlidersHorizontalIcon,
  UsersIcon,
} from "lucide-vue-next";
import { MANAGE, useFirmsStore } from "../../stores/firms";

const { t } = useI18n();
const route = useRoute();
const router = useRouter();
const firms = useFirmsStore();

const firm = ref(null);
const error = ref("");
const base = computed(() => `/firm/${route.params.id}`);

const TABS = [
  { to: "", label: "firm.tabs.overview", icon: ChartNoAxesColumnIcon, exact: true },
  { to: "/reports", label: "firm.tabs.reports", icon: ClipboardCheckIcon },
  { to: "/members", label: "firm.tabs.members", icon: UsersIcon },
  { to: "/projects", label: "firm.tabs.projects", icon: FolderIcon },
  { to: "/partners", label: "firm.tabs.partners", icon: HandshakeIcon, also: "/incoming" },
  { to: "/settings", label: "firm.tabs.settings", icon: SlidersHorizontalIcon },
];

const isActive = (tab) => {
  const p = route.path;
  if (tab.exact) return p === base.value || p === `${base.value}/`;
  return p.startsWith(base.value + tab.to) || (tab.also && p.startsWith(base.value + tab.also));
};

async function load() {
  error.value = "";
  try {
    const data = await firms.firm(route.params.id);
    if (!MANAGE.includes(data.my_role)) {
      router.replace("/settings#firms");
      return;
    }
    firm.value = data;
    if (!firms.mine) firms.loadMine();
  } catch (e) {
    if (e?.response?.status === 403) {
      router.replace("/settings#firms"); // paused firm
      return;
    }
    error.value = e?.response?.status === 404 ? t("firm.notFound") : t("admin.loadError");
  }
}

onMounted(load);
watch(() => route.params.id, (id, old) => id && id !== old && load());
</script>
