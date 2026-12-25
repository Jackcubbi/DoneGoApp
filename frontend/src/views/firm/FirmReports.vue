<template>
  <div>
    <div class="admin-filters">
      <div class="seg firm-status-seg" role="tablist" :aria-label="t('firm.reports.status')">
        <button
          v-for="s in ['', 'submitted', 'approved', 'returned']"
          :key="s || 'all'"
          type="button"
          role="tab"
          :aria-selected="status === s"
          :class="{ 'is-active': status === s }"
          @click="setFilter({ status: s })"
        >
          {{ s ? t(`review.status.${s}`) : t("support.all") }}
          <span v-if="s === 'submitted' && waiting" class="seg-count">{{ waiting }}</span>
        </button>
      </div>
      <select :value="projectId" :aria-label="t('firm.project')" @change="setFilter({ project: $event.target.value })">
        <option value="">{{ t("firm.reports.allProjects") }}</option>
        <option v-for="p in projects" :key="p.id" :value="String(p.id)">{{ p.name }}</option>
      </select>
      <select :value="size" :aria-label="t('firm.reports.perPage')" @change="setFilter({ size: Number($event.target.value) })">
        <option v-for="n in PAGE_SIZES" :key="n" :value="n">{{ t("firm.reports.perPageN", { n }) }}</option>
      </select>
    </div>

    <!-- Choose reports (this page, or every report the filter matches) and download them as a ZIP -->
    <div class="selbar">
      <label v-if="result.items.length" class="selbar__page">
        <input
          type="checkbox"
          :checked="pageChecked"
          :indeterminate.prop="pagePartly"
          :aria-label="t('firm.reports.selectPage')"
          @change="togglePage"
        />
      </label>
      <span class="selbar__count">
        {{ t("firm.reports.count", { n: result.total }) }}
        <template v-if="selectedCount"> · <strong>{{ t("firm.reports.selected", { n: selectedCount }) }}</strong></template>
      </span>
      <button v-if="pageChecked && !allMode && result.total > result.items.length" type="button" class="linklike" @click="allMode = true">
        {{ t("firm.reports.selectAll", { n: result.total }) }}
      </button>
      <button v-if="selectedCount" type="button" class="linklike" @click="clearSelection">
        {{ t("firm.reports.clearSelection") }}
      </button>
      <button
        type="button"
        class="btn btn--outline btn--sm selbar__zip"
        :disabled="!selectedCount || selectedCount > ARCHIVE_MAX"
        :title="selectedCount > ARCHIVE_MAX ? t('firm.reports.zipTooMany', { n: ARCHIVE_MAX }) : ''"
        @click="pdfChoiceOpen = true"
      >
        <FileArchiveIcon :size="16" /> {{ t("firm.reports.downloadZip") }}
      </button>
    </div>
    <p v-if="zipError" class="auth-error">{{ zipError }}</p>
    <p v-if="error" class="auth-error">{{ error }}</p>
    <div v-else-if="loading && !result.items.length" class="skeleton" style="height: 200px" />
    <div v-else-if="!result.items.length" class="empty"><p>{{ t("firm.reports.empty") }}</p></div>
    <div v-else class="list-card">
      <RouterLink
        v-for="r in result.items"
        :key="r.id"
        :to="`/firm/${firm.id}/reports/${r.id}`"
        class="row row--pick"
        :class="{ 'is-picked': isPicked(r.id) }"
      >
        <!-- Inside the row's link: a checkbox role, so a tick never opens the report -->
        <span
          class="rsel"
          role="checkbox"
          tabindex="0"
          :aria-checked="isPicked(r.id)"
          :aria-label="t('firm.reports.pick', { name: r.worker.name, week: r.week_number })"
          @click.stop.prevent="togglePick(r.id)"
          @keydown.space.stop.prevent="togglePick(r.id)"
          @keydown.enter.stop.prevent="togglePick(r.id)"
        >
          <span class="rsel__box"><CheckIcon v-if="isPicked(r.id)" :size="14" /></span>
        </span>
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
    <PdfChoiceModal v-model="pdfChoiceOpen" @choose="downloadZip" />
  </div>
</template>

<script setup>
import { formatHours } from "../../utils/format";
import { computed, onMounted, ref, watch } from "vue";
import { useI18n } from "vue-i18n";
import { useRoute, useRouter } from "vue-router";
import { CheckIcon, ChevronLeftIcon, ChevronRightIcon, FileArchiveIcon } from "lucide-vue-next";
import { useFirmsStore } from "../../stores/firms";
import PdfChoiceModal from "../../components/PdfChoiceModal.vue";

const props = defineProps({ firm: { type: Object, required: true } });
const { t } = useI18n();
const route = useRoute();
const router = useRouter();
const firms = useFirmsStore();

const projects = ref([]);
const result = ref({ total: 0, items: [], page_size: 25 });
const loading = ref(false);
const error = ref("");

// Kaikki by default: waiting reports are sorted first, and links to approve open ?status=submitted
const status = computed(() => route.query.status ?? "");
const waiting = ref(0);
const projectId = computed(() => route.query.project ?? "");
const page = computed(() => Number(route.query.page) || 1);
const PAGE_SIZES = [10, 25, 50, 100];
const ARCHIVE_MAX = 500;
const size = computed(() => (PAGE_SIZES.includes(Number(route.query.size)) ? Number(route.query.size) : 25));
const pages = computed(() => Math.max(1, Math.ceil(result.value.total / result.value.page_size)));
const n = (v) => (Math.round(v * 100) / 100).toLocaleString("fi-FI");

function setFilter(patch) {
  const q = { status: status.value, project: projectId.value, size: size.value, page: 1, ...patch };
  if (q.size === 25) q.size = "";
  router.replace({ query: Object.fromEntries(Object.entries(q).filter(([k, v]) => v !== "" || k === "status")) });
}

// ── Selection: ticked ids (kept across pages), or every report the filter matches ──
const picked = ref(new Set());
const allMode = ref(false);
const pdfChoiceOpen = ref(false);
const zipError = ref("");
const isPicked = (id) => allMode.value || picked.value.has(id);
const selectedCount = computed(() => (allMode.value ? result.value.total : picked.value.size));
const pageChecked = computed(() => result.value.items.length > 0 && result.value.items.every((r) => isPicked(r.id)));
const pagePartly = computed(() => !pageChecked.value && result.value.items.some((r) => isPicked(r.id)));

function togglePick(id) {
  if (allMode.value) {
    // Leaving "all": keep this page ticked except the one clicked
    allMode.value = false;
    picked.value = new Set(result.value.items.map((r) => r.id));
  }
  const next = new Set(picked.value);
  next.has(id) ? next.delete(id) : next.add(id);
  picked.value = next;
}
function togglePage() {
  if (pageChecked.value) {
    allMode.value = false;
    const next = new Set(picked.value);
    result.value.items.forEach((r) => next.delete(r.id));
    picked.value = next;
  } else {
    picked.value = new Set([...picked.value, ...result.value.items.map((r) => r.id)]);
  }
}
function clearSelection() {
  allMode.value = false;
  picked.value = new Set();
}

async function downloadZip(withPrices) {
  zipError.value = "";
  const params = allMode.value
    ? { all: true, status: status.value || undefined, project_id: projectId.value || undefined }
    : { ids: [...picked.value].join(",") };
  try {
    await firms.reportsArchive(props.firm.id, params, withPrices);
  } catch {
    zipError.value = t("firm.reports.zipError");
  }
}

async function load() {
  loading.value = true;
  error.value = "";
  try {
    // How many wait for approval (this project filter): the count on that tab
    firms
      .reports(props.firm.id, { status: "submitted", project_id: projectId.value || undefined, size: 10 })
      .then((r) => (waiting.value = r.total))
      .catch(() => {});
    result.value = await firms.reports(props.firm.id, {
      status: status.value || undefined,
      project_id: projectId.value || undefined,
      page: page.value,
      size: size.value,
    });
  } catch {
    error.value = t("admin.loadError");
  } finally {
    loading.value = false;
  }
}

watch(() => route.query, () => route.path.endsWith("/reports") && load());
// Another status or project: a different set of reports, so the selection starts over
watch([status, projectId], clearSelection);
onMounted(async () => {
  load();
  projects.value = await firms.projects(props.firm.id);
});
</script>
