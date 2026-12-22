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
          <strong>{{ formatMoney(earnings, locale) }}</strong>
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

      <!-- Mobile: days with work -->
      <div class="rdays only-mobile">
        <section v-for="day in filledDays" :key="day" class="rday rday--open">
          <header class="rday__head">
            <div class="rday__name">
              <strong>{{ t("report.days." + day) }}</strong>
              <span>{{ weekDates[day] }}</span>
            </div>
            <span v-if="dayHours(day)" class="rday__total">{{ formatHours(dayHours(day)) }}</span>
          </header>
          <div
            v-for="(entry, i) in groupedEntries[day].filter((e) => !isBlank(e))"
            :key="entry.id ?? i"
            class="rline"
          >
            <div class="rline__nums">
              <strong>{{ entry.hours ? formatHours(entry.hours) : "–" }}</strong>
              <span v-if="entry.item_name">{{ entryQtyLabel(entry, locale) }}</span>
              <span v-else-if="entry.area">{{ entry.area }} m²</span>
            </div>
            <div class="rline__text">
              <span v-if="entry.item_name" class="rline__item">{{ entryItemLabel(entry, locale) }}</span>
              <span v-else-if="entry.work_code" class="rline__code">
                {{ workCodeLabel(entry.work_code) }}
              </span>
              <span v-if="!entry.item_name && entry.description" class="rline__item">{{ entry.description }}</span>
              <span v-if="entry.objects">{{ entry.objects }}</span>
            </div>
            <span v-if="showMoney && entry.amount !== null" class="rline__money">
              {{ formatMoney(entry.amount, locale) }}
            </span>
          </div>
        </section>
        <p v-if="!filledDays.length" class="empty">{{ t("report.emptyWeek") }}</p>
      </div>

      <div class="table-scroll only-desktop">
        <table class="report-table">
          <colgroup>
            <col style="width: 100px" />
            <col style="width: 130px" />
            <col style="width: 90px" />
            <col />
            <col />
            <col v-if="showMoney" style="width: 110px" />
          </colgroup>
          <thead>
            <tr>
              <th>{{ t("report.dayCol") }}</th>
              <th>{{ t("report.hoursCol") }}</th>
              <th>{{ hasItems ? t("prices.report.qty") : t("report.areaCol") }}</th>
              <th>{{ t("report.areaLabel") }}</th>
              <th>{{ hasItems ? t("prices.report.itemOrPhase") : t("report.workPhase") }}</th>
              <th v-if="showMoney" class="num">€</th>
            </tr>
          </thead>
          <tbody>
            <template v-for="(day, dayIdx) in DAYS" :key="day">
              <tr
                v-for="(entry, rowIdx) in groupedEntries[day]"
                :key="entry.id ?? rowIdx"
                :class="rowIdx === 0 ? 'row-day-alt' : ''"
              >
                <td
                  v-if="rowIdx === 0"
                  :rowspan="groupedEntries[day].length"
                  class="day-label"
                >
                  <span class="day-label__name">{{
                    t("report.days." + day)
                  }}</span>
                  <span class="day-label__date">{{ weekDates[day] }}</span>
                </td>
                <td>{{ entry.hours ? formatHours(entry.hours) : "–" }}</td>
                <td>
                  {{ entry.item_name ? entryQtyLabel(entry, locale) || "–" : entry.area ? (hasItems ? `${entry.area} m²` : entry.area) : "–" }}
                </td>
                <td>{{ entry.objects || "–" }}</td>
                <td>{{ entry.item_name ? entryItemLabel(entry, locale) : entry.work_code ? workCodeLabel(entry.work_code) : entry.description || "–" }}</td>
                <td v-if="showMoney" class="num">
                  {{ entry.amount !== null ? formatMoney(entry.amount, locale) : "–" }}
                </td>
              </tr>
            </template>
          </tbody>
          <tfoot>
            <tr class="report-table__summary">
              <td class="day-label">
                <strong>{{ t("report.total") }}</strong>
              </td>
              <td>
                <strong>{{ totalHours ? formatHours(totalHours) : "–" }}</strong>
              </td>
              <td>
                <strong>{{ totalArea ? (hasItems ? `${totalArea} m²` : totalArea) : "–" }}</strong>
              </td>
              <td></td>
              <td></td>
              <td v-if="showMoney" class="num">
                <strong>{{ formatMoney(earnings, locale) }}</strong>
              </td>
            </tr>
          </tfoot>
        </table>
      </div>

      <div class="report-view__actions">
        <button
          v-if="isFirm && canSubmit"
          class="btn btn--primary btn--lg rview-send"
          :disabled="submitting"
          @click="submitConfirmOpen = true"
        >
          <LoaderIcon v-if="submitting" :size="18" class="spin" />
          <SendIcon v-else :size="18" />
          {{ t("review.submit") }}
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
        <button class="btn btn--outline btn--lg" @click="handleDownloadPdf">
          <FileDownIcon :size="18" /> {{ t("report.downloadPdf") }}
        </button>
      </div>

      <p v-if="sendError" class="error-msg">{{ sendError }}</p>
    </template>
  </div>

  <ConfirmModal
    v-model="submitConfirmOpen"
    :title="t('review.submitTitle')"
    :message="t('review.submitMsg', { firm: project?.org?.name ?? '' })"
    :confirm-label="t('review.submit')"
    variant="success"
    icon="send"
    :loading="submitting"
    @confirm="handleSubmit"
    @cancel="submitConfirmOpen = false"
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
  PencilIcon,
  FileDownIcon,
  MapPinIcon,
  Building2Icon,
  UserIcon,
  SendIcon,
  LoaderIcon,
} from "lucide-vue-next";
import ConfirmModal from "../components/ConfirmModal.vue";
import ReviewBanner from "../components/ReviewBanner.vue";
import { formatDate, formatHours, formatMoney, parseHours } from "../utils/format";
import { entryItemLabel, entryQtyLabel } from "../utils/pricing";
import HoursValue from "../components/HoursValue.vue";
import { useRoute } from "vue-router";
import { useReportsStore } from "../stores/reports";
import { useProjectsStore } from "../stores/projects";

const { t, locale } = useI18n();
const route = useRoute();
const store = useReportsStore();
const projectsStore = useProjectsStore();
const loading = ref(true);
const sendConfirmOpen = ref(false);
const sending = ref(false);
const sendError = ref("");

const DAYS = ["Ma", "Ti", "Ke", "To", "Pe", "La", "Su"];

const reportId = computed(() => parseInt(route.params.id));
const report = computed(() => store.currentReport);
const workCodes = computed(() => store.workCodes);

const weekDates = computed(() => {
  if (!report.value) return {};
  const week = report.value.week_number;
  const year = report.value.year;
  const jan4 = new Date(year, 0, 4);
  const monday = new Date(jan4);
  monday.setDate(jan4.getDate() - ((jan4.getDay() + 6) % 7) + (week - 1) * 7);
  const pad = (n) => String(n).padStart(2, "0");
  return Object.fromEntries(
    DAYS.map((_, i) => {
      const d = new Date(monday);
      d.setDate(monday.getDate() + i);
      return [DAYS[i], `${pad(d.getDate())}.${pad(d.getMonth() + 1)}`];
    }),
  );
});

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

const groupedEntries = computed(() => {
  const map = Object.fromEntries(DAYS.map((d) => [d, []]));
  if (report.value) {
    report.value.entries.forEach((e) => {
      if (map[e.day]) map[e.day].push(e);
    });
  }
  return map;
});

const totalHours = computed(() => {
  if (!report.value) return "";
  const sum = report.value.entries.reduce((acc, e) => acc + parseHours(e.hours), 0);
  return sum === 0 ? "" : sum;
});

// Price-list rows (hinnasto): item + quantity, and their € when the user may see prices
const hasItems = computed(() => !!report.value?.entries.some((e) => e.item_name));
const showMoney = computed(() => !!report.value?.entries.some((e) => e.item_name && e.amount !== null));
const earnings = computed(() =>
  (report.value?.entries ?? []).reduce((acc, e) => {
    if (e.item_name) return acc + (Number(e.amount) || 0);
    const p = project.value;
    return acc + parseHours(e.hours) * (parseFloat(p?.hour_price) || 0) + parseHours(e.area) * (parseFloat(p?.m2_price) || 0);
  }, 0),
);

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

const isBlank = (e) =>
  !e.hours && !e.area && !e.objects && !e.description && !e.work_code && !e.item_name;
const filledDays = computed(() =>
  DAYS.filter((d) => groupedEntries.value[d].some((e) => !isBlank(e))),
);
function dayHours(day) {
  const sum = groupedEntries.value[day].reduce((acc, e) => acc + parseHours(e.hours), 0);
  return sum || "";
}

function workCodeLabel(code) {
  if (!code) return "–";
  const wc = workCodes.value.find((w) => w.code === code);
  if (!wc) return String(code);
  return `${wc.code} – ${wc.description}`;
}

function handleDownloadPdf() {
  store
    .downloadPdf(reportId.value, report.value.week_number, report.value.year)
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

onMounted(async () => {
  await Promise.all([
    store.fetchReport(reportId.value),
    store.fetchWorkCodes(),
    projectsStore.fetchProjects(),
  ]);
  loading.value = false;
});
</script>
