<template>
  <div class="report-view">
    <!-- Mobile top bar -->
    <div class="topbar only-mobile">
      <RouterLink :to="backTo" class="back-pill">
        <ArrowLeftIcon :size="18" /> {{ backLabel }}
      </RouterLink>
      <span v-if="report" class="status" :class="`status--${report.status}`">
        {{ t("status." + report.status) }}
      </span>
    </div>

    <div class="report-view__header only-desktop">
      <RouterLink :to="backTo" class="back-link">
        <ArrowLeftIcon />
        {{ backLabel }}
      </RouterLink>

      <h1>
        {{
          t("report.titleView", {
            week: report?.week_number,
            year: report?.year,
          })
        }}
      </h1>
    </div>

    <div v-if="loading" class="loading">{{ t("report.loading") }}</div>
    <div v-else-if="loadFailed" class="card report-edit__failed" role="alert">
      <p class="error-msg">{{ t("report.loadFailed") }}</p>
      <button type="button" class="btn btn--primary" @click="load">
        <RotateCwIcon :size="17" /> {{ t("report.retry") }}
      </button>
    </div>

    <template v-else-if="report">
      <h1 class="rtitle only-mobile">
        {{ t("report.week") }} {{ report.week_number }}
        <small>/ {{ report.year }}</small>
      </h1>
      <p class="rdate only-mobile">{{ formatDate(report.created_at, locale) }}</p>

      <ReviewBanner :report="report" :project="project" />

      <div class="rsum only-mobile">
        <div>
          <span class="hero__label">{{ t("report.hoursTotal") }}</span>
          <strong><HoursValue :value="totalHours" /></strong>
        </div>
        <div>
          <span class="hero__label">{{ t("report.areaTotal") }}</span>
          <strong>{{ totalArea || 0 }}<small>m²</small></strong>
        </div>
        <div v-if="showMoney" class="rsum__money">
          <span class="hero__label">{{ t("prices.report.earnings") }}</span>
          <strong>{{ formatMoney(table.amount, locale) }}</strong>
        </div>
      </div>

      <div class="report-view__meta only-desktop">
        <span
          class="badge"
          :class="{
            'badge--draft': report.status === 'draft',
            'badge--saved': report.status === 'saved',
            'badge--sent': report.status === 'sent',
          }"
          >{{ t("status." + report.status) }}</span
        >
        <span class="text-muted">{{ formatDate(report.created_at, locale) }}</span>
      </div>

      <div v-if="project" class="project-meta-card">
        <div v-if="project.address" class="project-meta-card__item">
          <MapPinIcon :size="14" />
          <span
            ><b>{{ project.address }}</b></span
          >
        </div>
        <div v-if="project.general_company" class="project-meta-card__item">
          <Building2Icon :size="14" />
          <span
            ><b>{{ project.general_company }} </b></span
          >
        </div>
        <div v-if="project.employer" class="project-meta-card__item">
          <UserIcon :size="14" />
          <span
            ><b>{{ project.employer }} </b></span
          >
        </div>
      </div>

      <ReportTable v-model:prices="priceView.show" :report="report" :code-label="workCodeLabel" />

      <div class="report-view__actions">
        <button
          v-if="isFirm && canSubmit"
          class="btn btn--primary btn--lg rview-send"
          :disabled="submitting"
          @click="submitConfirmOpen = true"
        >
          <LoaderIcon v-if="submitting" :size="18" class="spin" />
          <CheckIcon v-else-if="ownApproval" :size="18" />
          <SendIcon v-else :size="18" />
          {{ ownApproval ? t("firm.report.approve") : t("review.submit") }}
        </button>
        <button
          v-if="canForward"
          class="btn btn--primary btn--lg rview-send"
          :disabled="forwarding"
          @click="forwardConfirmOpen = true"
        >
          <LoaderIcon v-if="forwarding" :size="18" class="spin" />
          <SendIcon v-else :size="18" />
          {{ t("firm.report.forward") }}
        </button>
        <button
          v-if="!isFirm"
          class="btn btn--primary btn--lg rview-send"
          :disabled="sending"
          @click="sendConfirmOpen = true"
        >
          <LoaderIcon v-if="sending" :size="18" class="spin" />
          <SendIcon v-else :size="18" />
          {{
            sending
              ? t("report.sending")
              : report.status === "sent"
                ? t("report.sendAgain")
                : t("report.sendWhatsApp")
          }}
        </button>
        <RouterLink v-if="!locked" :to="`/reports/${report.id}/edit`" class="btn btn--outline btn--lg">
          <PencilIcon :size="18" /> {{ t("report.edit") }}
        </RouterLink>
        <button class="btn btn--outline btn--lg" @click="askPdf">
          <FileDownIcon :size="18" /> {{ t("report.downloadPdf") }}
        </button>
      </div>

      <p v-if="sendError" class="error-msg">{{ sendError }}</p>
    </template>
  </div>

  <PdfChoiceModal v-model="pdfChoiceOpen" @choose="handleDownloadPdf" />
  <ConfirmModal
    v-model="submitConfirmOpen"
    :title="ownApproval ? t('review.approveOwnTitle') : t('review.submitTitle')"
    :message="ownApproval ? t('review.approveOwnMsg') : t('review.submitMsg', { firm: project?.org?.name ?? '' })"
    :confirm-label="ownApproval ? t('firm.report.approve') : t('review.submit')"
    variant="success"
    :icon="ownApproval ? 'check' : 'send'"
    :loading="submitting"
    @confirm="handleSubmit"
    @cancel="submitConfirmOpen = false"
  />
  <ConfirmModal
    v-model="forwardConfirmOpen"
    :title="t('review.forwardTitle')"
    :message="t('review.forwardMsg')"
    :confirm-label="t('firm.report.forward')"
    variant="success"
    icon="send"
    :loading="forwarding"
    @confirm="handleForward"
    @cancel="forwardConfirmOpen = false"
  />
  <ConfirmModal
    v-model="sendConfirmOpen"
    :title="t('report.sendWaTitle')"
    :message="t('report.sendWaMsg')"
    :confirm-label="t('report.sendConfirm')"
    variant="info"
    icon="send"
    :loading="sending"
    @confirm="handleSend"
    @cancel="sendConfirmOpen = false"
  />
</template>

<script setup>
import { ref, computed, onMounted } from "vue";
import { useI18n } from "vue-i18n";
import {
  ArrowLeftIcon,
  Building2Icon,
  CheckIcon,
  FileDownIcon,
  LoaderIcon,
  MapPinIcon,
  PencilIcon,
  RotateCwIcon,
  SendIcon,
  UserIcon,
} from "lucide-vue-next";
import ConfirmModal from "../components/ConfirmModal.vue";
import PdfChoiceModal from "../components/PdfChoiceModal.vue";
import ReportTable from "../components/ReportTable.vue";
import { buildTable, reportHasPrices } from "../utils/reportTable";
import { priceView } from "../utils/showPrices";
import ReviewBanner from "../components/ReviewBanner.vue";
import { formatDate, formatMoney } from "../utils/format";
import HoursValue from "../components/HoursValue.vue";
import { useRoute } from "vue-router";
import { useReportsStore } from "../stores/reports";
import { useProjectsStore } from "../stores/projects";
import { useFirmsStore } from "../stores/firms";

const { t, locale } = useI18n();
const route = useRoute();
const store = useReportsStore();
const projectsStore = useProjectsStore();
const firmsStore = useFirmsStore();
const loading = ref(true);
const sendConfirmOpen = ref(false);
const sending = ref(false);
const sendError = ref("");

const reportId = computed(() => parseInt(route.params.id));
const report = computed(() => store.currentReport);
const workCodes = computed(() => store.workCodes);

const project = computed(() => {
  if (!report.value?.project_id) return null;
  return (
    projectsStore.projects.find((p) => p.id === report.value.project_id) ?? null
  );
});

const isFirm = computed(() => !!project.value?.org);
const locked = computed(() => ["submitted", "approved"].includes(report.value?.review_status));
const canSubmit = computed(() => !locked.value && report.value?.entries?.length > 0);
const submitConfirmOpen = ref(false);
const submitting = ref(false);

// The firm's owner/admin approves their own week (no one above them in the firm)
const ownApproval = computed(() => !!project.value?.can_manage);
// A shared site: the approved week goes on to the main contractor
const canForward = computed(
  () =>
    isFirm.value &&
    !!project.value?.can_manage &&
    !!project.value?.parent_project_id &&
    report.value?.review_status === "approved" &&
    !["forwarded", "accepted"].includes(report.value?.contractor_status),
);
const forwardConfirmOpen = ref(false);
const forwarding = ref(false);

async function handleForward() {
  forwardConfirmOpen.value = false;
  forwarding.value = true;
  sendError.value = "";
  try {
    await firmsStore.forward(project.value.org.id, report.value.id);
    await store.fetchReport(report.value.id);
  } catch (e) {
    sendError.value = e.response?.data?.detail || t("report.errorSend");
  } finally {
    forwarding.value = false;
  }
}

async function handleSubmit() {
  submitConfirmOpen.value = false;
  submitting.value = true;
  sendError.value = "";
  try {
    await store.submitReport(report.value.id);
  } catch (e) {
    sendError.value = e.response?.data?.detail || t("report.errorSend");
  } finally {
    submitting.value = false;
  }
}

// The universal table's totals; € only when the server sent prices and the switch is on
const table = computed(() => buildTable(report.value));
const canPrice = computed(() => reportHasPrices(report.value));
const showMoney = computed(() => canPrice.value && priceView.show);
const totalHours = computed(() => table.value.hours || "");

const totalArea = computed(() => {
  if (!report.value) return "";
  const sum = report.value.entries.reduce((acc, e) => {
    if (e.item_name) return acc;
    const v = parseFloat(e.area);
    return acc + (isNaN(v) ? 0 : v);
  }, 0);
  return sum === 0 ? "" : String(sum);
});

const backTo = computed(() =>
  project.value ? `/projects/${project.value.id}` : "/dashboard",
);
const backLabel = computed(() =>
  project.value
    ? `${project.value.project_code ? project.value.project_code + " – " : ""}${project.value.name}`
    : t("report.backToDashboard"),
);

function workCodeLabel(code) {
  if (!code) return "–";
  const wc = workCodes.value.find((w) => w.code === code);
  // The name explains the work to the client; the number is the author's own shortcut
  return wc?.description || String(code);
}

const pdfChoiceOpen = ref(false);
function askPdf() {
  if (canPrice.value) pdfChoiceOpen.value = true;
  else handleDownloadPdf(false);
}

function handleDownloadPdf(withPrices) {
  store
    .downloadPdf(reportId.value, report.value.week_number, report.value.year, withPrices)
    .catch(() => {
      sendError.value = t("report.errorPdf");
    });
}

async function handleSend() {
  sending.value = true;
  sendError.value = "";
  try {
    await store.sendReport(reportId.value);
    sendConfirmOpen.value = false;
  } catch (err) {
    sendError.value =
      err.response?.data?.detail ??
      "Lähetys epäonnistui. Tarkista WhatsApp-asetukset.";
  } finally {
    sending.value = false;
  }
}

const loadFailed = ref(false);
async function load() {
  loading.value = true;
  loadFailed.value = false;
  try {
    await Promise.all([
      store.fetchReport(reportId.value),
      store.fetchWorkCodes(),
      projectsStore.fetchProjects(),
    ]);
  } catch {
    loadFailed.value = true;
  } finally {
    loading.value = false;
  }
}
onMounted(load);
</script>
