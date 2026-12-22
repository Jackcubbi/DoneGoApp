<template>
  <div class="report-edit">
    <!-- Mobile top bar -->
    <div class="topbar only-mobile">
      <RouterLink :to="backTo" class="back-pill">
        <ArrowLeftIcon :size="18" /> {{ backLabel }}
      </RouterLink>
      <span class="eyebrow">{{ t("report.eyebrow") }}</span>
    </div>

    <div class="report-edit__header only-desktop">
      <RouterLink :to="backTo" class="back-link">
        <ArrowLeftIcon />
        {{ backLabel }}
      </RouterLink>
      <h1>
        {{
          isNew
            ? t("report.titleNew")
            : t("report.titleEdit", { week: form.week_number, year: form.year })
        }}
      </h1>
    </div>

    <h1 class="rtitle only-mobile">
      {{ t("report.week") }} {{ form.week_number }}
      <small>/ {{ form.year }}</small>
    </h1>

    <ReviewBanner :report="loadedReport" :project="project" />

    <!-- Save/send results and errors at the top of the form, scrolled into view -->
    <div v-if="project?.paused || error || successMsg" ref="msgBox" class="report-edit__msgs">
      <p v-if="project?.paused" class="error-msg">{{ t("report.firmPaused") }}</p>
      <p v-if="error" class="error-msg" role="alert">{{ error }}</p>
      <p v-if="successMsg" class="success-msg" role="status">{{ successMsg }}</p>
    </div>

    <!-- Mobile: week totals -->
    <div class="rsum only-mobile">
      <div>
        <span class="hero__label">{{ t("report.hoursTotal") }}</span>
        <strong><HoursValue :value="totalHours" /></strong>
      </div>
      <div>
        <span class="hero__label">{{ t("report.areaTotal") }}</span>
        <strong>{{ totalArea || 0 }}<small>m²</small></strong>
      </div>
    </div>

    <div class="fields fields--2-always report-edit__meta">
      <div class="field">
        <label for="re-week">{{ t("report.week") }}</label>
        <input
          id="re-week"
          v-model.number="form.week_number"
          type="number"
          min="1"
          max="53"
        />
      </div>
      <div class="field">
        <label for="re-year">{{ t("report.year") }}</label>
        <input
          id="re-year"
          v-model.number="form.year"
          type="number"
          min="2020"
          max="2100"
        />
      </div>
    </div>

    <!-- Mobile: one card per day -->
    <div class="rdays only-mobile">
      <section
        v-for="day in DAYS"
        :key="day"
        class="rday"
        :class="{ 'rday--open': isDayOpen(day) }"
      >
        <header class="rday__head">
          <div class="rday__name">
            <strong>{{ t("report.days." + day) }}</strong>
            <span>{{ weekDates[day] }}</span>
          </div>
          <span v-if="dayHours(day)" class="rday__total">
            {{ formatHours(dayHours(day)) }}
          </span>
          <button
            v-if="!isDayOpen(day)"
            type="button"
            class="rday__open"
            @click="openDays.add(day)"
          >
            <PlusIcon :size="16" /> {{ t("report.addWork") }}
          </button>
        </header>

        <template v-if="isDayOpen(day)">
          <div
            v-for="{ entry, idx } in groupedEntries[day]"
            :key="idx"
            class="rentry"
            :class="{ 'rentry--removable': groupedEntries[day].length > 1 }"
          >
            <div class="rentry__grid">
              <label class="rf rf--wide">
                <span>{{ t("report.hoursCol") }}</span>
                <HoursPicker v-model="entry.hours" :label="t('report.hoursCol')" />
              </label>
              <label class="rf">
                <span>{{ t("report.areaCol") }}</span>
                <input v-model="entry.area" type="text" />
              </label>
              <label class="rf rf--wide">
                <span>{{ t("report.areaLabel") }}</span>
                <input v-model="entry.objects" type="text" />
              </label>
              <label class="rf rf--wide">
                <span>{{ t("report.workPhase") }}</span>
                <select v-model.number="entry.work_code">
                  <option :value="null">–</option>
                  <option v-for="wc in workCodes" :key="wc.id" :value="wc.code">
                    {{ wc.code }} – {{ wc.description }}
                  </option>
                </select>
              </label>
            </div>
            <button
              v-if="groupedEntries[day].length > 1"
              type="button"
              class="rentry__remove"
              :aria-label="t('report.deleteRow')"
              @click="
                pendingDeleteIdx = idx;
                showDeleteRowModal = true;
              "
            >
              <Trash2Icon :size="16" />
            </button>
          </div>
          <button type="button" class="rday__add" @click="addRowForDay(day)">
            <PlusIcon :size="16" /> {{ t("report.addRow") }}
          </button>
        </template>
      </section>
    </div>

    <div class="table-scroll only-desktop">
      <table class="report-table">
        <colgroup>
          <col style="width: 100px" />
          <col style="width: 200px" />
          <col style="width: 90px" />
          <col />
          <col />
          <col style="width: 60px" />
        </colgroup>
        <thead>
          <tr>
            <th>{{ t("report.dayCol") }}</th>
            <th>{{ t("report.hoursCol") }}</th>
            <th>{{ t("report.areaCol") }}</th>
            <th>{{ t("report.areaLabel") }}</th>
            <th>{{ t("report.workPhase") }}</th>
            <th></th>
          </tr>
        </thead>
        <tbody>
          <template v-for="(day, dayIdx) in DAYS" :key="day">
            <tr
              v-for="({ entry, idx }, rowIdx) in groupedEntries[day]"
              :key="idx"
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
              <td>
                <HoursPicker v-model="entry.hours" :label="t('report.hoursCol')" class="hours-picker--sm" />
              </td>
              <td>
                <input v-model="entry.area" type="text" class="input-sm" />
              </td>
              <td>
                <input v-model="entry.objects" type="text" class="input-sm" />
              </td>
              <td>
                <select v-model.number="entry.work_code" class="input-sm">
                  <option :value="null">–</option>
                  <option v-for="wc in workCodes" :key="wc.id" :value="wc.code">
                    {{ wc.code }} – {{ wc.description }}
                  </option>
                </select>
              </td>
              <td class="row-actions">
                <button
                  v-if="rowIdx === groupedEntries[day].length - 1"
                  type="button"
                  class="btn-icon btn-icon--add"
                  :title="t('report.addRow')"
                  @click="addRowForDay(day)"
                >
                  <PlusIcon :size="13" />
                </button>
                <button
                  v-if="groupedEntries[day].length > 1"
                  type="button"
                  class="btn-icon btn-icon--remove"
                  :title="t('report.deleteRow')"
                  @click="
                    pendingDeleteIdx = idx;
                    showDeleteRowModal = true;
                  "
                >
                  <XIcon :size="13" />
                </button>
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
              <input
                :value="totalHours ? formatHours(totalHours) : ''"
                type="text"
                class="input-sm input-sm--summary"
                readonly
              />
            </td>
            <td>
              <input
                :value="totalArea"
                type="text"
                class="input-sm input-sm--summary"
                readonly
              />
            </td>
            <td></td>
            <td></td>
            <td></td>
          </tr>
        </tfoot>
      </table>
    </div>

    <div class="action-bar report-edit__actions">
      <button
        v-if="!isNew"
        class="btn btn--outline btn--lg rbtn"
        :aria-label="t('report.downloadPdf')"
        @click="handleDownloadPdf"
      >
        <FileDownIcon :size="18" />
        <span class="only-desktop">{{ t("report.downloadPdf") }}</span>
      </button>
      <button
        v-if="!isNew && isFirm"
        class="btn btn--outline btn--lg rbtn"
        :disabled="saving || submitting || project?.paused"
        @click="showSubmitModal = true"
      >
        <SendIcon :size="18" />
        <span class="only-desktop">{{ t("review.submit") }}</span>
      </button>
      <button
        v-if="!isNew && !isFirm"
        class="btn btn--outline btn--lg rbtn"
        :aria-label="t('report.send')"
        :disabled="sending"
        @click="showSendModal = true"
      >
        <SendIcon :size="18" />
        <span class="only-desktop">
          {{ sending ? t("report.sending") : t("report.send") }}
        </span>
      </button>
      <button
        class="btn btn--primary btn--lg"
        :disabled="saving || project?.paused"
        @click="showSaveModal = true"
      >
        <SaveIcon :size="18" />
        {{ saving ? t("report.saving") : t("report.save") }}
      </button>
    </div>
  </div>

  <ConfirmModal
    v-model="showDeleteRowModal"
    :title="t('report.deleteRowConfirmTitle')"
    :message="t('report.deleteRowConfirmMsg')"
    :confirm-label="t('report.deleteRow')"
    icon="trash"
    variant="danger"
    @confirm="
      removeRow(pendingDeleteIdx);
      showDeleteRowModal = false;
    "
    @cancel="showDeleteRowModal = false"
  />

  <ConfirmModal
    v-model="showSaveModal"
    :title="t('report.saveConfirmTitle')"
    :message="t('report.saveConfirmMsg')"
    :confirm-label="t('report.save')"
    icon="save"
    variant="info"
    :loading="saving"
    @confirm="handleSave"
    @cancel="showSaveModal = false"
  />

  <ConfirmModal
    v-model="showSubmitModal"
    :title="t('review.submitTitle')"
    :message="t('review.submitMsg', { firm: project?.org?.name ?? '' })"
    :confirm-label="t('review.submit')"
    icon="send"
    variant="success"
    :loading="submitting"
    @confirm="handleSubmit"
    @cancel="showSubmitModal = false"
  />

  <ConfirmModal
    v-model="showSendModal"
    :title="t('report.sendConfirmTitle')"
    :message="t('report.sendConfirmMsg')"
    :confirm-label="t('report.sendConfirm')"
    icon="send"
    variant="success"
    :loading="sending"
    @confirm="handleSend"
    @cancel="showSendModal = false"
  />
</template>

<script setup>
import { ref, reactive, computed, nextTick, onMounted, watch } from "vue";
import { useI18n } from "vue-i18n";
import {
  SaveIcon,
  FileDownIcon,
  SendIcon,
  ArrowLeftIcon,
  PlusIcon,
  XIcon,
  Trash2Icon,
} from "lucide-vue-next";
import { useRoute, useRouter, onBeforeRouteLeave } from "vue-router";
import { useReportsStore } from "../stores/reports";
import { useProjectsStore } from "../stores/projects";
import ConfirmModal from "../components/ConfirmModal.vue";
import ReviewBanner from "../components/ReviewBanner.vue";
import HoursPicker from "../components/HoursPicker.vue";
import HoursValue from "../components/HoursValue.vue";
import { formatHours, parseHours } from "../utils/format";

const { t } = useI18n();
const DAYS = ["Ma", "Ti", "Ke", "To", "Pe", "La", "Su"];

function getISOWeek(date) {
  const d = new Date(
    Date.UTC(date.getFullYear(), date.getMonth(), date.getDate()),
  );
  const dayNum = d.getUTCDay() || 7;
  d.setUTCDate(d.getUTCDate() + 4 - dayNum);
  const yearStart = new Date(Date.UTC(d.getUTCFullYear(), 0, 1));
  return Math.ceil(((d - yearStart) / 86400000 + 1) / 7);
}

function emptyEntries() {
  return DAYS.map((day) => ({
    day,
    hours: null,
    area: null,
    objects: null,
    description: null,
    work_code: null,
  }));
}

const now = new Date();
const route = useRoute();
const router = useRouter();
const store = useReportsStore();
const projectsStore = useProjectsStore();

const isNew = computed(() => route.path === "/reports/new");
const reportId = computed(() =>
  route.params.id ? parseInt(route.params.id) : null,
);

const form = ref({
  week_number: getISOWeek(now),
  year: now.getFullYear(),
  project_id: null,
  entries: emptyEntries(),
});

const workCodes = computed(() => store.workCodes);
const projects = computed(() => projectsStore.projects);
const project = computed(
  () => projects.value.find((p) => p.id === form.value.project_id) ?? null,
);
const isFirm = computed(() => !!project.value?.org);
const loadedReport = ref(null);
const showSubmitModal = ref(false);
const submitting = ref(false);

// Map day names to actual dates for the selected week/year
const weekDates = computed(() => {
  const week = form.value.week_number;
  const year = form.value.year;
  // Find Monday of the ISO week: Jan 4 is always in week 1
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

const groupedEntries = computed(() => {
  const map = Object.fromEntries(DAYS.map((d) => [d, []]));
  form.value.entries.forEach((entry, idx) => {
    if (map[entry.day]) map[entry.day].push({ entry, idx });
  });
  return map;
});

// Back link: the report's project, or the dashboard
const backTo = computed(() =>
  project.value ? `/projects/${project.value.id}` : "/dashboard",
);
const backLabel = computed(() =>
  project.value
    ? `${project.value.project_code ? project.value.project_code + " – " : ""}${project.value.name}`
    : t("report.backToDashboard"),
);

const isBlank = (e) =>
  !e.hours && !e.area && !e.objects && !e.description && !e.work_code;

// Mobile: days with work are open; empty days fold until tapped
const openDays = reactive(new Set());
function isDayOpen(day) {
  return openDays.has(day);
}

function dayHours(day) {
  const sum = groupedEntries.value[day].reduce((acc, { entry }) => acc + parseHours(entry.hours), 0);
  return sum || "";
}

function addRowForDay(day) {
  form.value.entries.push({
    day,
    hours: null,
    area: null,
    objects: null,
    description: null,
    work_code: null,
  });
}

function removeRow(idx) {
  form.value.entries.splice(idx, 1);
}

const totalHours = computed(() => {
  const sum = form.value.entries.reduce((acc, e) => acc + parseHours(e.hours), 0);
  return sum === 0 ? "" : sum;
});

const totalArea = computed(() => {
  const sum = form.value.entries.reduce((acc, e) => {
    const v = parseFloat(e.area);
    return acc + (isNaN(v) ? 0 : v);
  }, 0);
  return sum === 0 ? "" : sum % 1 === 0 ? String(sum) : String(sum);
});
const error = ref("");
const successMsg = ref("");
const msgBox = ref(null);

// A new message: bring the top of the form into view so it's seen
watch([error, successMsg], async ([err, ok]) => {
  if (!err && !ok) return;
  await nextTick();
  msgBox.value?.scrollIntoView({ behavior: "smooth", block: "center" });
});

const errorText = (e, fallback) => {
  const detail = e?.response?.data?.detail;
  return detail === "Firm is paused" ? t("report.firmPaused") : detail || fallback;
};
const saving = ref(false);
const sending = ref(false);
const savedOrNavigated = ref(false);
const showSaveModal = ref(false);
const showSendModal = ref(false);
const showDeleteRowModal = ref(false);
const pendingDeleteIdx = ref(null);

function isFormDirty() {
  return form.value.entries.some((e) => !isBlank(e));
}

onBeforeRouteLeave(async () => {
  if (isNew.value && isFormDirty() && !savedOrNavigated.value) {
    savedOrNavigated.value = true;
    const payload = {
      week_number: form.value.week_number,
      year: form.value.year,
      status: "draft",
      project_id: form.value.project_id,
      entries: form.value.entries,
    };
    try {
      await store.createReport(payload);
    } catch {
      // silently ignore – don't block navigation
    }
  }
});

onMounted(async () => {
  // A report always belongs to a project; new reports are started from ProjectView.
  if (isNew.value && !route.query.project_id) {
    savedOrNavigated.value = true;
    router.replace("/dashboard");
    return;
  }
  await Promise.all([store.fetchWorkCodes(), projectsStore.fetchProjects()]);
  // Pre-select project from query param (e.g. from ProjectView)
  if (route.query.project_id) {
    form.value.project_id = parseInt(route.query.project_id);
  }
  if (!isNew.value && reportId.value) {
    await store.fetchReport(reportId.value);
    const r = store.currentReport;
    loadedReport.value = r;
    // Waiting for or already approved by the firm: read-only
    if (["submitted", "approved"].includes(r.review_status)) {
      savedOrNavigated.value = true;
      router.replace(`/reports/${r.id}/view`);
      return;
    }
    form.value.week_number = r.week_number;
    form.value.year = r.year;
    form.value.project_id = r.project_id ?? null;
    form.value.entries = DAYS.flatMap((day) => {
      const existing = r.entries.filter((e) => e.day === day);
      return existing.length > 0
        ? existing.map((e) => ({
            day,
            hours: e.hours,
            area: e.area,
            objects: e.objects,
            description: e.description,
            work_code: e.work_code,
          }))
        : [
            {
              day,
              hours: null,
              area: null,
              objects: null,
              description: null,
              work_code: null,
            },
          ];
    });
  }
  form.value.entries.forEach((e) => !isBlank(e) && openDays.add(e.day));
});

async function handleSave() {
  showSaveModal.value = false;
  error.value = "";
  successMsg.value = "";
  saving.value = true;
  try {
    const payload = {
      week_number: form.value.week_number,
      year: form.value.year,
      project_id: form.value.project_id,
      entries: form.value.entries,
    };
    if (isNew.value) {
      const created = await store.createReport({ ...payload, status: "saved" });
      savedOrNavigated.value = true;
      successMsg.value = t("report.successSaved");
      router.replace(`/reports/${created.id}/edit`);
    } else {
      await store.updateReport(reportId.value, payload);
      successMsg.value = t("report.successUpdated");
    }
  } catch (e) {
    error.value = errorText(e, t("report.errorSave"));
  } finally {
    saving.value = false;
  }
}

function handleDownloadPdf() {
  store
    .downloadPdf(reportId.value, form.value.week_number, form.value.year)
    .catch(() => {
      error.value = t("report.errorPdf");
    });
}

async function handleSubmit() {
  showSubmitModal.value = false;
  error.value = "";
  successMsg.value = "";
  submitting.value = true;
  try {
    await store.updateReport(reportId.value, {
      week_number: form.value.week_number,
      year: form.value.year,
      project_id: form.value.project_id,
      entries: form.value.entries,
    });
    await store.submitReport(reportId.value);
    savedOrNavigated.value = true;
    router.replace(`/reports/${reportId.value}/view`);
  } catch (e) {
    error.value = errorText(e, t("report.errorSend"));
  } finally {
    submitting.value = false;
  }
}

async function handleSend() {
  showSendModal.value = false;
  error.value = "";
  successMsg.value = "";
  sending.value = true;
  try {
    await store.sendReport(reportId.value);
    successMsg.value = t("report.successSent");
  } catch (e) {
    error.value = e.response?.data?.detail || t("report.errorSend");
  } finally {
    sending.value = false;
  }
}
</script>
