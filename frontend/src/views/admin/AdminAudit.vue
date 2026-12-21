<template>
  <div>
    <div class="admin-filters">
      <select v-model="action" :aria-label="t('admin.audit.filter')" @change="reload">
        <option value="">{{ t("admin.audit.all") }}</option>
        <option v-for="a in ACTIONS" :key="a" :value="a">{{ t(`admin.audit.actions.${a}`) }}</option>
      </select>
    </div>
    <p class="admin-count">{{ t("admin.audit.count", { n: result.total }) }}</p>
    <p v-if="error" class="auth-error">{{ error }}</p>
    <div v-else-if="loading && !result.items.length" class="skeleton" style="height: 260px" />
    <section v-else class="admin-card">
      <AuditList :items="result.items" />
    </section>
    <div v-if="pages > 1" class="admin-pager">
      <button type="button" class="btn btn--outline btn--sm" :disabled="page <= 1" @click="go(page - 1)">
        <ChevronLeftIcon :size="16" />
      </button>
      <span>{{ page }} / {{ pages }}</span>
      <button type="button" class="btn btn--outline btn--sm" :disabled="page >= pages" @click="go(page + 1)">
        <ChevronRightIcon :size="16" />
      </button>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from "vue";
import { useI18n } from "vue-i18n";
import { ChevronLeftIcon, ChevronRightIcon } from "lucide-vue-next";
import { useAdminStore } from "../../stores/admin";
import AuditList from "../../components/AuditList.vue";

const ACTIONS = [
  "login_failed", "login_throttled", "password_reset_used", "reset_link_created",
  "user_blocked", "user_unblocked", "user_deleted", "user_exported",
  "admin_granted", "admin_revoked", "settings_changed",
];

const { t } = useI18n();
const admin = useAdminStore();
const action = ref("");
const page = ref(1);
const result = ref({ total: 0, items: [], page_size: 25 });
const loading = ref(false);
const error = ref("");

const pages = computed(() => Math.max(1, Math.ceil(result.value.total / result.value.page_size)));

async function load() {
  loading.value = true;
  error.value = "";
  try {
    result.value = await admin.audit({ action: action.value, page: page.value });
  } catch {
    error.value = t("admin.loadError");
  } finally {
    loading.value = false;
  }
}

function reload() {
  page.value = 1;
  load();
}

function go(p) {
  page.value = p;
  load();
}

onMounted(load);
</script>
