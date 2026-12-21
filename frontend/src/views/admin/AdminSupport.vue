<template>
  <div>
    <div class="admin-filters">
      <div class="seg" role="tablist" :aria-label="t('support.status')">
        <button
          v-for="s in ['open', 'answered', 'closed', '']"
          :key="s || 'all'"
          type="button"
          role="tab"
          :aria-selected="status === s"
          :class="{ 'is-active': status === s }"
          @click="setStatus(s)"
        >
          {{ s ? t(`support.statuses.${s}`) : t("support.all") }}
        </button>
      </div>
      <select v-model="category" :aria-label="t('support.category')" @change="reload">
        <option value="">{{ t("support.allCategories") }}</option>
        <option v-for="c in CATEGORIES" :key="c" :value="c">{{ t(`support.categories.${c}`) }}</option>
      </select>
      <input
        v-model="q"
        type="search"
        class="admin-filters__q"
        :placeholder="t('support.searchHint')"
        :aria-label="t('support.searchHint')"
        @keyup.enter="reload"
      />
      <RouterLink to="/admin/support/canned" class="btn btn--outline btn--sm">
        <MessageSquareTextIcon :size="16" /> {{ t("support.canned") }}
      </RouterLink>
    </div>

    <p class="admin-count">{{ t("support.ticketCount", { n: result.total }) }}</p>
    <p v-if="error" class="auth-error">{{ error }}</p>
    <div v-else-if="loading && !result.items.length" class="skeleton" style="height: 240px" />
    <div v-else-if="!result.items.length" class="empty"><p>{{ t("support.inboxEmpty") }}</p></div>
    <div v-else class="list-card">
      <RouterLink v-for="tk in result.items" :key="tk.id" :to="`/admin/support/${tk.id}`" class="row">
        <span class="row__body">
          <span class="row__title">
            <span v-if="tk.unread" class="dot-unread" :aria-label="t('support.unread')" />
            {{ tk.subject }}
          </span>
          <span class="row__sub">
            {{ tk.user.name }} · {{ t(`support.categories.${tk.category}`) }} · {{ formatDateTime(tk.last_message_at, locale) }}
          </span>
        </span>
        <span class="tstatus" :class="`tstatus--${tk.status}`">{{ t(`support.statuses.${tk.status}`) }}</span>
        <ChevronRightIcon :size="18" />
      </RouterLink>
    </div>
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
import { computed, onBeforeUnmount, onMounted, ref } from "vue";
import { useI18n } from "vue-i18n";
import { ChevronLeftIcon, ChevronRightIcon, MessageSquareTextIcon } from "lucide-vue-next";
import { useSupportStore } from "../../stores/support";
import { formatDateTime } from "../../utils/format";

const CATEGORIES = ["question", "bug", "account", "billing", "idea"];

const { t, locale } = useI18n();
const support = useSupportStore();
const status = ref("open");
const category = ref("");
const q = ref("");
const page = ref(1);
const result = ref({ total: 0, items: [], page_size: 25 });
const loading = ref(false);
const error = ref("");
let timer = null;

const pages = computed(() => Math.max(1, Math.ceil(result.value.total / result.value.page_size)));

async function load() {
  loading.value = true;
  error.value = "";
  try {
    result.value = await support.inbox({ status: status.value, category: category.value, q: q.value, page: page.value });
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

function setStatus(s) {
  status.value = s;
  reload();
}

function go(p) {
  page.value = p;
  load();
}

onMounted(() => {
  load();
  // New tickets show up without a reload
  timer = setInterval(() => document.visibilityState === "visible" && load(), 30_000);
});
onBeforeUnmount(() => clearInterval(timer));
</script>
