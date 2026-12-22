<template>
  <div class="project-page">
    <!-- Mobile top bar -->
    <div class="topbar only-mobile">
      <RouterLink to="/dashboard" class="back-pill">
        <ArrowLeftIcon :size="18" /> {{ t("project.backToDashboard") }}
      </RouterLink>
      <RouterLink
        v-if="project?.can_manage"
        :to="`/projects/${project.id}/edit`"
        class="icon-btn icon-btn--round"
        :aria-label="t('project.edit')"
      >
        <PencilIcon :size="17" />
      </RouterLink>
    </div>

    <RouterLink to="/dashboard" class="back-link-sm only-desktop">
      <ArrowLeftIcon :size="15" /> {{ t("project.backToDashboard") }}
    </RouterLink>

    <template v-if="loading">
      <div class="skeleton" style="height: 60px; margin-top: 12px" />
      <div class="skeleton" style="height: 200px" />
    </template>

    <div v-else-if="!project" class="card empty">
      <p>{{ t("projectForm.notFound") }}</p>
      <RouterLink to="/dashboard" class="btn btn--outline">
        {{ t("projectForm.backToHome") }}
      </RouterLink>
    </div>

    <template v-else>
      <div class="page-head project-page__head">
        <div>
          <span class="eyebrow only-mobile">{{ t("project.eyebrow") }}</span>
          <h1>{{ project.name }}</h1>
        </div>
        <div class="page-head__actions only-desktop">
          <RouterLink v-if="project.can_manage" :to="`/projects/${project.id}/edit`" class="btn btn--outline">
            <PencilIcon :size="15" /> {{ t("project.edit") }}
          </RouterLink>
          <RouterLink :to="newReportPath" class="btn btn--primary">
            <PlusIcon :size="16" /> {{ t("project.newReport") }}
          </RouterLink>
        </div>
      </div>

      <div class="chips">
        <span v-if="project.org" class="chip chip--firm">
          <BriefcaseIcon :size="14" /> {{ project.org.name }}
        </span>
        <span v-if="project.project_code" class="chip">
          <HashIcon :size="14" /> {{ project.project_code }}
        </span>
        <span v-if="project.address" class="chip">
          <MapPinIcon :size="14" /> {{ project.address }}
        </span>
        <span v-if="project.general_company" class="chip">
          <Building2Icon :size="14" /> {{ project.general_company }}
        </span>
        <span v-if="project.employer" class="chip">
          <UserIcon :size="14" /> {{ project.employer }}
        </span>
        <span class="chip">
          <CalendarDaysIcon :size="14" />
          <span class="only-mobile">{{ formatDate(project.created_at, locale) }}</span>
          <span class="only-desktop">
            {{ t("project.started", { date: formatDate(project.created_at, locale) }) }}
          </span>
        </span>
      </div>

      <!-- Totals -->
      <div class="overview" style="--tiles: 3; --hero: 2.4fr">
        <section class="hero">
          <div class="hero__head">
            <div>
              <span class="hero__label">{{ t("project.totalHours") }}</span>
              <div class="hero__value">
                <HoursValue :value="sum.hours" />
              </div>
            </div>
            <div v-if="hasPrice" class="hero__money hero__money--pill">
              <span>{{ t("project.earnings") }}</span>
              <strong>{{ formatMoney(sum.earnings, locale) }}</strong>
            </div>
          </div>
          <div class="hero__tiles" style="--cols: 3">
            <div class="hero__tile">
              <span>m²</span>
              <strong>{{ formatNumber(sum.area) }}</strong>
            </div>
            <div class="hero__tile">
              <span>{{ t("project.reports") }}</span>
              <strong>{{ projectReports.length }}</strong>
            </div>
            <div class="hero__tile">
              <span>{{ t("project.sent") }}</span>
              <strong>{{ sentCount }}</strong>
            </div>
          </div>
        </section>
        <div class="tile">
          <span class="tile__label">{{ t("project.totalArea") }}</span>
          <span class="tile__value">{{ formatNumber(sum.area) }}</span>
        </div>
        <div class="tile">
          <span class="tile__label">{{ t("project.reports") }}</span>
          <span class="tile__value">{{ projectReports.length }}</span>
        </div>
        <div class="tile">
          <span class="tile__label">{{ t("project.sent") }}</span>
          <span class="tile__value">{{ sentCount }}</span>
        </div>
      </div>

      <RouterLink :to="newReportPath" class="btn btn--primary btn--lg btn--block only-mobile">
        <PlusIcon :size="18" /> {{ t("project.newReport") }}
      </RouterLink>

      <!-- Price list (hinnasto): managers always, workers once there are items -->
      <div v-if="project.can_manage || project.price_item_count" class="card price-card">
        <span class="price-card__icon"><ReceiptTextIcon :size="22" /></span>
        <span class="price-card__body">
          <strong>{{ t("prices.title") }}</strong>
          <span>
            {{ project.price_item_count ? t("prices.count", project.price_item_count) : t("prices.cardHint") }}
          </span>
        </span>
        <RouterLink :to="`/projects/${project.id}/prices`" class="btn btn--outline">
          {{ project.price_item_count ? t("prices.open") : t("prices.create") }}
        </RouterLink>
      </div>

      <!-- Reports -->
      <div class="section-head">
        <h2>{{ t("project.reportsTitle") }}</h2>
        <div v-if="projectReports.length" class="seg only-mobile" role="tablist">
          <button
            type="button"
            role="tab"
            :class="{ 'is-active': filter === 'all' }"
            :aria-selected="filter === 'all'"
            @click="filter = 'all'"
          >
            {{ t("project.filterAll") }} {{ projectReports.length }}
          </button>
          <button
            type="button"
            role="tab"
            :class="{ 'is-active': filter === 'sent' }"
            :aria-selected="filter === 'sent'"
            @click="filter = 'sent'"
          >
            {{ t("project.filterSent") }} {{ sentCount }}
          </button>
        </div>
        <span v-if="projectReports.length" class="section-head__meta only-desktop">
          {{ t("project.summary", { saved: savedCount, sent: sentCount }) }}
        </span>
      </div>

      <div v-if="!projectReports.length" class="card empty">
        <ClipboardListIcon :size="44" :stroke-width="1.3" />
        <p>{{ t("project.noReports") }}</p>
        <RouterLink :to="newReportPath" class="btn btn--primary">
          <PlusIcon :size="16" /> {{ t("project.createReport") }}
        </RouterLink>
      </div>

      <template v-else>
        <!-- mobile list -->
        <div class="list-card only-mobile">
          <div
            v-for="r in filteredReports"
            :key="r.id"
            class="row"
            role="link"
            tabindex="0"
            @click="openReport(r.id)"
            @keydown.enter="openReport(r.id)"
          >
            <span class="vk">
              <span>{{ t("dashboard.weekShort") }}</span>
              <strong>{{ r.week_number }}</strong>
            </span>
            <span class="row__body">
              <span class="row__title">
                {{ t("dashboard.weekLong", { week: r.week_number, year: r.year }) }}
              </span>
              <span v-if="r.review_status" class="rchip" :class="`rchip--${r.review_status}`">
                {{ t(`review.status.${r.review_status}`) }}
              </span>
              <span class="row__sub">
                <span
                  class="status status--dot-only"
                  :class="`status--${r.status}`"
                  :title="t('status.' + r.status)"
                />
                {{ t("project.entriesShort", r.entries.length) }} ·
                {{ formatDate(r.created_at, locale) }}
              </span>
            </span>
            <span class="row__end">
              <RouterLink
                v-if="!isLocked(r)"
                :to="`/reports/${r.id}/edit`"
                class="icon-btn icon-btn--ghost"
                :aria-label="t('project.edit2')"
                @click.stop
              >
                <PencilIcon :size="17" />
              </RouterLink>
              <button
                v-if="!isLocked(r)"
                type="button"
                class="icon-btn icon-btn--ghost icon-btn--danger"
                :aria-label="t('project.delete')"
                :disabled="deletingId === r.id"
                @click.stop="confirmDelete(r.id)"
              >
                <Trash2Icon :size="17" />
              </button>
            </span>
          </div>
          <p v-if="!filteredReports.length" class="empty">
            {{ t("project.noSentReports") }}
          </p>
        </div>

        <!-- desktop table -->
        <table class="dtable only-desktop">
          <thead>
            <tr>
              <th>{{ t("dashboard.colWeek") }}</th>
              <th>{{ t("dashboard.colEntries") }}</th>
              <th>{{ t("dashboard.colDate") }}</th>
              <th>{{ t("dashboard.colStatus") }}</th>
              <th class="end">{{ t("project.colActions") }}</th>
            </tr>
          </thead>
          <tbody>
            <tr
              v-for="r in projectReports"
              :key="r.id"
              tabindex="0"
              @click="openReport(r.id)"
              @keydown.enter="openReport(r.id)"
            >
              <td class="strong">
                {{ t("dashboard.weekLong", { week: r.week_number, year: r.year }) }}
              </td>
              <td>{{ r.entries.length }}</td>
              <td class="muted">{{ formatDate(r.created_at, locale) }}</td>
              <td>
                <span v-if="r.review_status" class="rchip" :class="`rchip--${r.review_status}`">
                  {{ t(`review.status.${r.review_status}`) }}
                </span>
                <span v-else class="status" :class="`status--${r.status}`">
                  {{ statusLabel(r.status) }}
                </span>
              </td>
              <td class="end">
                <span class="actions">
                  <RouterLink
                    v-if="!isLocked(r)"
                    :to="`/reports/${r.id}/edit`"
                    class="icon-btn"
                    :aria-label="t('project.edit2')"
                    @click.stop
                  >
                    <PencilIcon :size="15" />
                  </RouterLink>
                  <button
                    v-if="!isLocked(r)"
                    type="button"
                    class="icon-btn icon-btn--danger"
                    :aria-label="t('project.delete')"
                    :disabled="deletingId === r.id"
                    @click.stop="confirmDelete(r.id)"
                  >
                    <Trash2Icon :size="15" />
                  </button>
                </span>
              </td>
            </tr>
          </tbody>
        </table>
      </template>

      <div v-if="project.can_manage" class="danger-action">
        <button type="button" @click="showDeleteProject = true">
          <Trash2Icon :size="16" /> {{ t("project.deleteProject") }}
        </button>
      </div>
    </template>
  </div>

  <ConfirmModal
    v-model="showDeleteModal"
    :title="t('project.deleteReportTitle')"
    :message="t('project.deleteReportMsg')"
    :confirm-label="t('project.delete')"
    icon="trash"
    variant="danger"
    :loading="deletingId !== null"
    @confirm="handleDelete"
    @cancel="showDeleteModal = false"
  />

  <ConfirmModal
    v-model="showDeleteProject"
    :title="t('dashboard.deleteProjectConfirmTitle')"
    :message="t('dashboard.deleteProjectConfirmMsg')"
    :confirm-label="t('project.delete')"
    icon="trash"
    variant="danger"
    :loading="deletingProject"
    @confirm="handleDeleteProject"
    @cancel="showDeleteProject = false"
  />
</template>

<script setup>
import HoursValue from "../components/HoursValue.vue";
import { computed, onMounted, ref } from "vue";
import { useI18n } from "vue-i18n";
import { useRoute, useRouter } from "vue-router";
import {
  ArrowLeftIcon,
  PlusIcon,
  PencilIcon,
  Trash2Icon,
  ClipboardListIcon,
  MapPinIcon,
  Building2Icon,
  UserIcon,
  CalendarDaysIcon,
  HashIcon,
  BriefcaseIcon,
  ReceiptTextIcon,
} from "lucide-vue-next";
import { useReportsStore } from "../stores/reports";
import { useProjectsStore } from "../stores/projects";
import ConfirmModal from "../components/ConfirmModal.vue";
import {
  formatDate,
  formatMoney,
  formatNumber,
  sortReports,
  totals,
} from "../utils/format";

const { t, locale } = useI18n();
const route = useRoute();
const router = useRouter();
const reportsStore = useReportsStore();
const projectsStore = useProjectsStore();

const loading = ref(true);
const filter = ref("all");
const showDeleteModal = ref(false);
const deletingId = ref(null);
const pendingDeleteId = ref(null);
const showDeleteProject = ref(false);
const deletingProject = ref(false);

const projectId = computed(() => parseInt(route.params.id));
const project = computed(() =>
  projectsStore.projects.find((p) => p.id === projectId.value),
);
const projectReports = computed(() =>
  sortReports(
    reportsStore.reports.filter((r) => r.project_id === projectId.value),
  ),
);
const filteredReports = computed(() =>
  filter.value === "sent"
    ? projectReports.value.filter((r) => r.status === "sent")
    : projectReports.value,
);

const sum = computed(() =>
  totals(projectReports.value, project.value ? [project.value] : []),
);
const isLocked = (r) => ["submitted", "approved"].includes(r.review_status) || !!r.contractor_status;

const hasPrice = computed(
  () =>
    parseFloat(project.value?.hour_price) > 0 ||
    parseFloat(project.value?.m2_price) > 0 ||
    (project.value?.price_item_count > 0 && sum.value.earnings > 0),
);
const sentCount = computed(
  () => projectReports.value.filter((r) => r.status === "sent").length,
);
const savedCount = computed(
  () => projectReports.value.filter((r) => r.status === "saved").length,
);
const newReportPath = computed(
  () => `/reports/new?project_id=${projectId.value}`,
);

function statusLabel(status) {
  const s = t("status." + status);
  return s.charAt(0).toUpperCase() + s.slice(1);
}

function openReport(id) {
  router.push(`/reports/${id}/view`);
}

function confirmDelete(id) {
  pendingDeleteId.value = id;
  showDeleteModal.value = true;
}

async function handleDelete() {
  deletingId.value = pendingDeleteId.value;
  showDeleteModal.value = false;
  try {
    await reportsStore.deleteReport(pendingDeleteId.value);
  } finally {
    deletingId.value = null;
    pendingDeleteId.value = null;
  }
}

async function handleDeleteProject() {
  deletingProject.value = true;
  try {
    await projectsStore.deleteProject(projectId.value);
    showDeleteProject.value = false;
    // The backend deleted this project's reports too
    await reportsStore.fetchReports();
    router.replace("/dashboard");
  } finally {
    deletingProject.value = false;
  }
}

onMounted(async () => {
  try {
    await Promise.all([
      projectsStore.fetchProjects(),
      reportsStore.fetchReports(),
    ]);
  } finally {
    loading.value = false;
  }
});
</script>
