<template>
  <div>
    <div class="admin-filters">
      <div class="seg" role="tablist" :aria-label="t('firm.reports.status')">
        <button
          v-for="s in ['submitted', 'approved', 'returned', '']"
          :key="s || 'all'"
          type="button"
          role="tab"
          :aria-selected="status === s"
          :class="{ 'is-active': status === s }"
          @click="setFilter({ status: s })"
        >
          {{ s ? t(`review.status.${s}`) : t("support.all") }}
        </button>
      </div>
      <select :value="projectId" :aria-label="t('firm.project')" @change="setFilter({ project: $event.target.value })">
        <option value="">{{ t("firm.reports.allProjects") }}</option>
        <option v-for="p in projects" :key="p.id" :value="String(p.id)">{{ p.name }}</option>
      </select>
    </div>

    <p class="admin-count">{{ t("firm.reports.count", { n: result.total }) }}</p>
    <p v-if="error" class="auth-error">{{ error }}</p>
    <div v-else-if="loading && !result.items.length" class="skeleton" style="height: 200px" />
    <div v-else-if="!result.items.length" class="empty"><p>{{ t("firm.reports.empty") }}</p></div>
    <div v-else class="list-card">
      <RouterLink v-for="r in result.items" :key="r.id" :to="`/firm/${firm.id}/reports/${r.id}`" class="row">
        <span class="vk">
          <span>{{ t("dashboard.weekShort") }}</span>
          <strong>{{ r.week_number }}</strong>
        </span>
        <span class="row__body">
          <span class="row__title">{{ r.worker.name }}</span>
          <span class="row__sub">
            {{ r.project?.name }} · {{ formatHours(r.hours) }}<template v-if="r.area"> · {{ n(r.area) }} m²</template>
          </span>
        </span>
        <span class="rchip" :class="`rchip--${r.contractor_status ? 'c-' + r.contractor_status : r.review_status}`">
          {{ r.contractor_status ? t(`review.contractor.${r.contractor_status}`) : t(`review.status.${r.review_status}`) }}
        </span>
        <ChevronRightIcon :size="18" />
      </RouterLink>
    </div>
    <div v-if="pages > 1" class="admin-pager">
      <button type="button" class="btn btn--outline btn--sm" :disabled="page <= 1" @click="setFilter({ page: page - 1 })">
        <ChevronLeftIcon :size="16" />
      </button>
      <span>{{ page }} / {{ pages }}</span>
      <button type="button" class="btn btn--outline btn--sm" :disabled="page >= pages" @click="setFilter({ page: page + 1 })">
        <ChevronRightIcon :size="16" />
      </button>
    </div>
  </div>
</template>

<script setup>
import { formatHours } from "../../utils/format";
import { computed, onMounted, ref, watch } from "vue";
import { useI18n } from "vue-i18n";
import { useRoute, useRouter } from "vue-router";
import { ChevronLeftIcon, ChevronRightIcon } from "lucide-vue-next";
import { useFirmsStore } from "../../stores/firms";

const props = defineProps({ firm: { type: Object, required: true } });
const { t } = useI18n();
const route = useRoute();
const router = useRouter();
const firms = useFirmsStore();

const projects = ref([]);
const result = ref({ total: 0, items: [], page_size: 25 });
const loading = ref(false);
const error = ref("");

const status = computed(() => route.query.status ?? "submitted");
const projectId = computed(() => route.query.project ?? "");
const page = computed(() => Number(route.query.page) || 1);
const pages = computed(() => Math.max(1, Math.ceil(result.value.total / result.value.page_size)));
const n = (v) => (Math.round(v * 100) / 100).toLocaleString("fi-FI");

function setFilter(patch) {
  const q = { status: status.value, project: projectId.value, page: 1, ...patch };
  router.replace({ query: Object.fromEntries(Object.entries(q).filter(([k, v]) => v !== "" || k === "status")) });
}

async function load() {
  loading.value = true;
  error.value = "";
  try {
    result.value = await firms.reports(props.firm.id, {
      status: status.value || undefined,
      project_id: projectId.value || undefined,
      page: page.value,
    });
  } catch {
    error.value = t("admin.loadError");
  } finally {
    loading.value = false;
  }
}

watch(() => route.query, () => route.path.endsWith("/reports") && load());
onMounted(async () => {
  load();
  projects.value = await firms.projects(props.firm.id);
});
</script>
