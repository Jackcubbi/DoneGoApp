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
          isNew || loadState !== "ready"
            ? t("report.titleNew")
            : t("report.titleEdit", { week: form.week_number, year: form.year })
        }}
      </h1>
    </div>

    <div v-if="loadState === 'loading'" class="loading">{{ t("report.loading") }}</div>
    <div v-else-if="loadState === 'failed'" class="card report-edit__failed" role="alert">
      <p class="error-msg">{{ t("report.loadFailed") }}</p>
      <button type="button" class="btn btn--primary" @click="load">
        <RotateCwIcon :size="17" /> {{ t("report.retry") }}
      </button>
    </div>

    <template v-else>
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
      <div v-if="useHours">
        <span class="hero__label">{{ t("report.hoursTotal") }}</span>
        <strong><HoursValue :value="totalHours" /></strong>
      </div>
      <div>
        <span class="hero__label">{{ t("report.areaTotal") }}</span>
        <strong>{{ totalArea || 0 }}<small>m²</small></strong>
      </div>
      <div v-if="showPrices" class="rsum__money">
        <span class="hero__label">{{ t("prices.report.earnings") }}</span>
        <strong>{{ money(weekEarnings) }}</strong>
      </div>
    </div>

    <div class="report-edit__top">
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

    <!-- Which columns this report uses: an hours-only week, an items-only week, overtime -->
    <div class="report-edit__cols" role="group" :aria-label="t('report.columns')">
      <span class="report-edit__cols-label">{{ t("report.columns") }}</span>
      <button
        v-for="c in COLUMN_SWITCHES"
        :key="c.key"
        type="button"
        class="colsw"
        :class="{ 'is-on': useCol(c.key) }"
        :aria-pressed="useCol(c.key)"
        :disabled="colLocked(c.key)"
        :data-col="c.key"
        @click="toggleCol(c.key)"
      >
        <CheckIcon v-if="useCol(c.key)" :size="14" />
        {{ t(c.label) }}
      </button>
    </div>
    </div>

    <!-- The hour price the author's hours are paid at (a firm worker's own, if set) -->
    <p v-if="showPrices && hourPrice && useHours" class="report-edit__rate">
      <ClockIcon :size="15" />
      {{ t("report.yourHourRate", { price: `${formatMoney(hourPrice, locale)}/${t("units.h")}` }) }}
    </p>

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
              <div v-if="useHours" class="rf rf--wide">
                <span>{{ t("report.hoursCol") }}<template v-if="useOt"> · {{ t("report.overtime") }}</template></span>
                <div class="rf__hours">
                  <HoursPicker v-model="entry.hours" :label="t('report.hoursCol')" />
                  <select
                    v-if="useOt"
                    v-model="entry.overtime"
                    class="rf__ot"
                    :class="{ 'is-set': entry.overtime }"
                    :aria-label="t('report.overtime')"
                  >
                    <option :value="null">{{ t("report.overtimeNone") }}</option>
                    <option v-for="r in OVERTIME_RATES" :key="r" :value="r">+{{ r }} %</option>
                  </select>
                </div>
              </div>
              <div v-if="useItem" class="rf rf--wide">
                <span>{{ t("prices.report.item") }}</span>
                <PriceItemPicker
                  :model-value="entry.price_item_id"
                  :custom="entry.custom"
                  :items="listItems"
                  :list-name="priceList?.list?.name || ''"
                  :hour-price="hourPrice"
                  :fallback="entry.item_name || ''"
                  :label="t('prices.report.item')"
                  @update:model-value="setItem(entry, $event)"
                  :codes="workCodes"
                  :work-code="entry.work_code"
                  @custom="setCustom(entry, $event, idx)"
                  @code="setCode(entry, $event)"
                />
              </div>
              <label v-if="useItem && entry.custom" class="rf rf--wide">
                <span>{{ t("prices.report.customName") }}</span>
                <input
                  v-model="entry.description"
                  type="text"
                  maxlength="500"
                  :data-custom-name="idx"
                  :class="{ 'is-invalid': !String(entry.description ?? '').trim() }"
                  :placeholder="t('prices.report.customNamePh')"
                />
              </label>
              <label v-if="itemOf(entry)?.kind === 'pct'" class="rf rf--wide">
                <span>{{ t("prices.report.base") }}</span>
                <select v-model="entry.base_item_id" :class="{ 'is-invalid': !entry.base_item_id }">
                  <option :value="null">{{ t("prices.report.basePick") }}</option>
                  <option v-for="{ item, depth } in baseOptions" :key="item.id" :value="item.id">
                    {{ depth ? "– " : "" }}{{ item.code ? item.code + " " : "" }}{{ item.name }}
                  </option>
                </select>
              </label>
              <label class="rf" :class="{ 'rf--wide': !showPrices }">
                <span>{{ entry.price_item_id ? t("prices.report.qty") : t("report.areaCol") }}</span>
                <div v-if="itemOf(entry)?.kind === 'hourly'" class="rf__note">
                  {{ t("prices.report.byHours") }}
                </div>
                <div v-else-if="entry.price_item_id" class="qty-input">
                  <input
                    v-model="entry.quantity"
                    type="text"
                    inputmode="decimal"
                    :class="{ 'is-invalid': qtyInvalid(entry) }"
                  />
                  <span class="qty-input__unit">{{ unitOf(entry) }}</span>
                </div>
                <div v-else class="qty-input">
                  <input v-model="entry.area" type="text" inputmode="decimal" />
                  <span class="qty-input__unit">m²</span>
                </div>
              </label>
              <div v-if="showPrices" class="rf">
                <span>€</span>
                <output class="rf__out">{{ money(rowAmount(entry)) }}</output>
              </div>
              <label class="rf rf--wide">
                <span>{{ t("report.areaLabel") }}</span>
                <input v-model="entry.objects" type="text" />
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
          <col v-if="useHours" style="width: 180px" />
          <col v-if="useOt" style="width: 100px" />
          <col v-if="useItem" />
          <col style="width: 110px" />
          <col :style="useItem ? 'width: 140px' : ''" />
          <col v-if="showPrices" style="width: 100px" />
          <col style="width: 60px" />
        </colgroup>
        <thead>
          <tr>
            <th>{{ t("report.dayCol") }}</th>
            <th v-if="useHours">{{ t("report.hoursCol") }}</th>
            <th v-if="useOt">{{ t("report.overtime") }}</th>
            <th v-if="useItem">{{ t("prices.report.item") }}</th>
            <th>{{ t("prices.report.qty") }}</th>
            <th>{{ t("report.areaLabel") }}</th>
            <th v-if="showPrices" class="num">€</th>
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
              <td v-if="useHours">
                <HoursPicker v-model="entry.hours" :label="t('report.hoursCol')" class="hours-picker--sm" />
              </td>
              <td v-if="useOt">
                <select
                  v-model="entry.overtime"
                  class="input-sm report-table__ot"
                  :class="{ 'is-set': entry.overtime }"
                  :aria-label="t('report.overtime')"
                >
                  <option :value="null">{{ t("report.overtimeNone") }}</option>
                  <option v-for="r in OVERTIME_RATES" :key="r" :value="r">+{{ r }} %</option>
                </select>
              </td>
                <td v-if="useItem">
                  <PriceItemPicker
                    small
                    :model-value="entry.price_item_id"
                    :custom="entry.custom"
                    :items="listItems"
                    :list-name="priceList?.list?.name || ''"
                    :hour-price="hourPrice"
                    :fallback="entry.item_name || ''"
                    :label="t('prices.report.item')"
                    @update:model-value="setItem(entry, $event)"
                    :codes="workCodes"
                    :work-code="entry.work_code"
                    @custom="setCustom(entry, $event, idx)"
                    @code="setCode(entry, $event)"
                  />
                  <input
                    v-if="entry.custom"
                    v-model="entry.description"
                    type="text"
                    maxlength="500"
                    class="input-sm custom-desc"
                    :data-custom-name="idx"
                    :class="{ 'is-invalid': !String(entry.description ?? '').trim() }"
                    :placeholder="t('prices.report.customNamePh')"
                    :aria-label="t('prices.report.customName')"
                  />
                  <select
                    v-if="itemOf(entry)?.kind === 'pct'"
                    v-model="entry.base_item_id"
                    class="input-sm report-table__base"
                    :class="{ 'is-invalid': !entry.base_item_id }"
                    :aria-label="t('prices.report.base')"
                  >
                    <option :value="null">{{ t("prices.report.basePick") }}</option>
                    <option v-for="{ item, depth } in baseOptions" :key="item.id" :value="item.id">
                      {{ depth ? "– " : "" }}{{ item.code ? item.code + " " : "" }}{{ item.name }}
                    </option>
                  </select>
                </td>
                <td>
                  <span v-if="itemOf(entry)?.kind === 'hourly'" class="muted-note">
                    {{ t("prices.report.byHours") }}
                  </span>
                  <span v-else-if="entry.price_item_id" class="qty-input qty-input--sm">
                    <input
                      v-model="entry.quantity"
                      type="text"
                      inputmode="decimal"
                      class="input-sm"
                      :class="{ 'is-invalid': qtyInvalid(entry) }"
                      :aria-label="t('prices.report.qty')"
                    />
                    <span class="qty-input__unit">{{ unitOf(entry) }}</span>
                  </span>
                  <span v-else class="qty-input qty-input--sm">
                    <input v-model="entry.area" type="text" inputmode="decimal" class="input-sm" :aria-label="t('report.areaCol')" />
                    <span class="qty-input__unit">m²</span>
                  </span>
                </td>
                <td>
                  <input v-model="entry.objects" type="text" class="input-sm" />
                </td>
                <td v-if="showPrices" class="num">{{ money(rowAmount(entry)) }}</td>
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
            <td v-if="useHours">
              <input
                :value="totalHours ? formatHours(totalHours) : ''"
                type="text"
                class="input-sm input-sm--summary"
                readonly
              />
            </td>
              <td v-if="useOt">
                <span v-if="overtimeHours" class="ot-chip ot-chip--flush" :title="t('report.overtime')">
                  {{ formatHours(overtimeHours) }}
                </span>
              </td>
              <td v-if="useItem"></td>
              <td class="muted-note">{{ totalArea ? `${formatQty(totalArea, locale)} m²` : "" }}</td>
              <td></td>
              <td v-if="showPrices" class="num">
                <strong>{{ money(weekEarnings) }}</strong>
              </td>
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
        @click="askPdf"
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
        <CheckIcon v-if="project?.can_manage" :size="18" />
        <SendIcon v-else :size="18" />
        <span class="only-desktop">{{ project?.can_manage ? t("firm.report.approve") : t("review.submit") }}</span>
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
    </template>
  </div>

  <PdfChoiceModal v-model="pdfChoiceOpen" @choose="handleDownloadPdf" />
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
    v-model="showColModal"
    :title="t('report.clearColTitle', { col: pendingCol ? t(colLabel(pendingCol)) : '' })"
    :message="t('report.clearColText', { days: pendingColDays })"
    :confirm-label="t('report.clearColOk')"
    icon="trash"
    variant="danger"
    @confirm="confirmColOff"
    @cancel="showColModal = false"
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
    :title="project?.can_manage ? t('review.approveOwnTitle') : t('review.submitTitle')"
    :message="project?.can_manage ? t('review.approveOwnMsg') : t('review.submitMsg', { firm: project?.org?.name ?? '' })"
    :confirm-label="project?.can_manage ? t('firm.report.approve') : t('review.submit')"
    :icon="project?.can_manage ? 'check' : 'send'"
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
  ArrowLeftIcon,
  CheckIcon,
  ClockIcon,
  FileDownIcon,
  PlusIcon,
  RotateCwIcon,
  SaveIcon,
  SendIcon,
  Trash2Icon,
  XIcon,
} from "lucide-vue-next";
import { useRoute, useRouter, onBeforeRouteLeave } from "vue-router";
import { useReportsStore } from "../stores/reports";
import { useProjectsStore } from "../stores/projects";
import ConfirmModal from "../components/ConfirmModal.vue";
import PdfChoiceModal from "../components/PdfChoiceModal.vue";
import { REPORT_COLUMNS, reportColumns, reportHasPrices } from "../utils/reportTable";
import ReviewBanner from "../components/ReviewBanner.vue";
import HoursPicker from "../components/HoursPicker.vue";
import HoursValue from "../components/HoursValue.vue";
import PriceItemPicker from "../components/PriceItemPicker.vue";
import api from "../api";
import { entryM2, formatHours, formatMoney, parseHours } from "../utils/format";
import {
  OVERTIME_RATES,
  flatItems,
  formatQty,
  itemMap,
  overtimeFactor,
  parseQty,
  previewAmount,
} from "../utils/pricing";

const { t, locale } = useI18n();
const DAYS = ["Ma", "Ti", "Ke", "To", "Pe", "La", "Su"];
const ALL_COLUMNS = REPORT_COLUMNS;
const DEFAULT_COLUMNS = ["hours", "item"];

function getISOWeek(date) {
  const d = new Date(
    Date.UTC(date.getFullYear(), date.getMonth(), date.getDate()),
  );
  const dayNum = d.getUTCDay() || 7;
  d.setUTCDate(d.getUTCDate() + 4 - dayNum);
  const yearStart = new Date(Date.UTC(d.getUTCFullYear(), 0, 1));
  return Math.ceil(((d - yearStart) / 86400000 + 1) / 7);
}

function blankRow(day) {
  return {
    day,
    hours: null,
    area: null,
    objects: null,
    description: null,
    work_code: null,
    price_item_id: null,
    quantity: null,
    base_item_id: null,
    overtime: null, // premium on the hours (%): 50, 100 or 200
    item_name: null, // saved name, shown if the item was later removed from the list
    custom: false, // "Oma kuvaus": no list item, the worker describes the work (description)
  };
}

function emptyEntries() {
  return DAYS.map(blankRow);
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
  columns: [...DEFAULT_COLUMNS],
});

// ── Column switches: hours / overtime / item, saved with the report ──
const COLUMN_SWITCHES = [
  { key: "hours", label: "report.colHours" },
  { key: "overtime", label: "report.colOvertime" },
  { key: "item", label: "report.colItem" },
];
const colLabel = (key) => COLUMN_SWITCHES.find((c) => c.key === key)?.label ?? "";
const useCol = (key) => form.value.columns.includes(key);
const useHours = computed(() => useCol("hours"));
const useOt = computed(() => useCol("hours") && useCol("overtime"));
const useItem = computed(() => useCol("item"));
// Hours or item always stays on; overtime goes with hours
function colLocked(key) {
  if (key === "overtime") return !useCol("hours");
  const other = key === "hours" ? "item" : "hours";
  return useCol(key) && !useCol(other);
}
// Does a row have something in this column (that switching it off would clear)?
const COLUMN_HAS = {
  hours: (e) => !!e.hours || !!e.overtime,
  overtime: (e) => !!e.overtime,
  item: (e) => !!(e.price_item_id || e.work_code || e.custom || e.description || e.quantity || e.item_name),
};
const COLUMN_CLEAR = {
  hours: (e) => Object.assign(e, { hours: null, overtime: null }),
  overtime: (e) => Object.assign(e, { overtime: null }),
  item: (e) =>
    Object.assign(e, {
      price_item_id: null, base_item_id: null, quantity: null, item_name: null,
      work_code: null, description: null, custom: false,
    }),
};
const showColModal = ref(false);
const pendingCol = ref(null);
const pendingColDays = computed(() => {
  const key = pendingCol.value;
  if (!key) return "";
  const days = DAYS.filter((d) => form.value.entries.some((e) => e.day === d && COLUMN_HAS[key](e)));
  return days.map((d) => t("report.days." + d)).join(", ");
});
function setColumns(keys) {
  form.value.columns = ALL_COLUMNS.filter((c) => keys.includes(c));
}
function toggleCol(key) {
  if (colLocked(key)) return;
  if (!useCol(key)) {
    setColumns([...form.value.columns, key]);
    return;
  }
  if (form.value.entries.some(COLUMN_HAS[key])) {
    pendingCol.value = key;
    showColModal.value = true;
    return;
  }
  colOff(key);
}
function colOff(key) {
  form.value.entries.forEach(COLUMN_CLEAR[key]);
  setColumns(form.value.columns.filter((c) => c !== key && !(key === "hours" && c === "overtime")));
}
function confirmColOff() {
  if (pendingCol.value) colOff(pendingCol.value);
  pendingCol.value = null;
  showColModal.value = false;
}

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
  !e.hours && !e.area && !e.objects && !e.description && !e.work_code && !e.price_item_id && !e.quantity && !e.custom;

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
  form.value.entries.push(blankRow(day));
}

function removeRow(idx) {
  form.value.entries.splice(idx, 1);
}

const totalHours = computed(() => {
  const sum = form.value.entries.reduce((acc, e) => acc + parseHours(e.hours), 0);
  return sum === 0 ? "" : sum;
});

// Hours with an overtime premium (included in the total hours)
const overtimeHours = computed(() =>
  form.value.entries.reduce((acc, e) => acc + (e.overtime ? parseHours(e.hours) : 0), 0),
);

const totalArea = computed(() => {
  // Plain m² and whole price-list items in m² (their sub-parts are stages on the same m²)
  const sum = form.value.entries.reduce((acc, e) => {
    if (!e.price_item_id) return acc + entryM2(e);
    const item = itemOf(e);
    if (!item) return acc;
    return acc + entryM2({ ...e, item_kind: item.kind, item_unit: item.unit }, partIds.value.has(item.id));
  }, 0);
  return sum === 0 ? "" : sum % 1 === 0 ? String(sum) : String(sum);
});
// The project's price list (hinnasto): rows pick an item and a quantity
const priceList = ref(null);
// Without the hours column an hourly item can't be counted: it isn't offered
const listItems = computed(() => {
  const tree = priceList.value?.items ?? [];
  if (useHours.value) return tree;
  return tree
    .filter((i) => i.kind !== "hourly")
    .map((i) => (i.children?.length ? { ...i, children: i.children.filter((c) => c.kind !== "hourly") } : i));
});
const hasItems = computed(() => listItems.value.length > 0);
// € column: prices may be seen, and something is priced (items, an hour or m² price)
const showPrices = computed(
  () => !!priceList.value?.prices_visible && (hasItems.value || !!hourPrice.value || !!m2Price.value),
);
const items = computed(() => itemMap(priceList.value?.items));
const partIds = computed(() => new Set(flatItems(listItems.value).filter((x) => x.depth === 1).map((x) => x.item.id)));
// The project's prices as this user may see them (a firm's workers: when the owner shows prices)
const hourPrice = computed(() => priceList.value?.hour_price ?? null);
const m2Price = computed(() => priceList.value?.m2_price ?? null);
const baseOptions = computed(() =>
  flatItems(priceList.value?.items).filter(({ item }) => item.kind === "qty"),
);

// The list being loaded: the first load waits for it, so the form never shows without its items
let priceListLoading = Promise.resolve();
watch(
  () => [project.value?.id, project.value?.price_item_count],
  ([id]) => {
    // Also without items: the answer carries the hour and m² price the user may see
    priceListLoading = (async () => {
      if (!id) {
        priceList.value = null;
        return;
      }
      try {
        const { data } = await api.get(`/projects/${id}/price-items`);
        if (project.value?.id === id) priceList.value = data;
      } catch {
        priceList.value = null;
      }
    })();
  },
  { immediate: true },
);

const itemOf = (e) => items.value.get(e.price_item_id) ?? null;

/** The unit shown after a row's quantity: the item's, or the base item's for a % row. */
function unitOf(e) {
  const item = itemOf(e);
  if (!item) return "";
  if (item.kind === "pct") return items.value.get(e.base_item_id)?.unit ?? "";
  return item.unit ?? "";
}

function setItem(e, id) {
  const before = e.price_item_id;
  e.price_item_id = id;
  if (e.custom) e.description = null;
  e.custom = false;
  if (id) e.work_code = null;
  const item = itemOf(e);
  // The number typed in the m² field carries over to the quantity, and back
  if (!before && id && !e.quantity && e.area) {
    e.quantity = e.area;
    e.area = null;
  } else if (before && !id && e.quantity && !e.area) {
    e.area = e.quantity;
    e.quantity = null;
  }
  if (item?.kind === "hourly") e.quantity = null;
  if (item?.kind !== "pct") e.base_item_id = null;
  e.item_name = item?.name ?? null;
}

/** "Oma kuvaus": a plain row (hours, m²) with the worker's own description of the work. */
async function setCustom(e, name, idx) {
  if (e.price_item_id && e.quantity && !e.area) e.area = e.quantity;
  e.price_item_id = null;
  e.base_item_id = null;
  e.quantity = null;
  e.item_name = null;
  e.work_code = null;
  e.custom = true;
  if (name) e.description = name;
  await nextTick();
  // The name field of this row that is on screen (desktop table or mobile card)
  [...document.querySelectorAll(`[data-custom-name="${idx}"]`)]
    .find((el) => el.offsetParent !== null)
    ?.focus();
}

/** A work code: a plain row (hours, m²) under the worker's own code, as without a price list. */
function setCode(e, code) {
  if (e.price_item_id && e.quantity && !e.area) e.area = e.quantity;
  e.price_item_id = null;
  e.base_item_id = null;
  e.quantity = null;
  e.item_name = null;
  if (e.custom) e.description = null;
  e.custom = false;
  e.work_code = code;
}

const qtyInvalid = (e) => !!e.quantity && parseQty(e.quantity) === null;


/** The row's € as the server will count it (null: nothing to count or prices hidden). */
function rowAmount(e) {
  if (!showPrices.value) return null;
  if (e.price_item_id) return previewAmount(e, items.value, hourPrice.value, parseHours);
  const sum =
    parseHours(e.hours) * (Number(hourPrice.value) || 0) * overtimeFactor(e) +
    (parseQty(e.area) ?? 0) * (Number(m2Price.value) || 0);
  return sum ? Math.round(sum * 100) / 100 : null;
}
const money = (v) => (v === null || v === undefined ? "–" : formatMoney(v, locale.value));
const weekEarnings = computed(() =>
  form.value.entries.reduce((acc, e) => acc + (rowAmount(e) ?? 0), 0),
);

/** The rows as the server takes them (the "custom" flag is only for the form). */
function entriesPayload() {
  // eslint-disable-next-line no-unused-vars
  return form.value.entries.map(({ custom, ...e }) => e);
}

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
      entries: entriesPayload(),
      columns: form.value.columns,
    };
    try {
      await store.createReport(payload);
    } catch {
      // silently ignore – don't block navigation
    }
  }
});

// "loading" | "ready" | "failed". A failed load must never leave an empty, savable form:
// saving it would overwrite the report with empty rows.
const loadState = ref("loading");

onMounted(load);

async function load() {
  // A report always belongs to a project; new reports are started from ProjectView.
  if (isNew.value && !route.query.project_id) {
    savedOrNavigated.value = true;
    router.replace("/dashboard");
    return;
  }
  loadState.value = "loading";
  try {
    await loadForm();
    loadState.value = "ready";
  } catch {
    loadState.value = "failed";
  }
}

async function loadForm() {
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
    form.value.columns = reportColumns(r);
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
            price_item_id: e.price_item_id ?? null,
            quantity: e.quantity ?? null,
            base_item_id: e.base_item_id ?? null,
            overtime: e.overtime ?? null,
            time_entry_id: e.time_entry_id ?? null, // booked by the timer: the mark stays
            item_name: e.item_name ?? null,
            custom: !e.price_item_id && !e.item_name && !!e.description,
          }))
        : [blankRow(day)];
    });
  }
  form.value.entries.forEach((e) => !isBlank(e) && openDays.add(e.day));
  await nextTick(); // the watch above has started loading this project's price list
  await priceListLoading;
  // A new report starts with the switches of the previous one on this project
  if (isNew.value && priceList.value?.last_columns?.length) setColumns(priceList.value.last_columns);
}

/** A price-list row the server would refuse or can't count: say so before saving. */
function rowProblem() {
  if (form.value.entries.some(qtyInvalid)) return t("prices.report.badQty");
  if (form.value.entries.some((e) => e.custom && !String(e.description ?? "").trim()))
    return t("prices.report.needName");
  if (form.value.entries.some((e) => itemOf(e)?.kind === "pct" && !e.base_item_id))
    return t("prices.report.needBase");
  return "";
}

async function handleSave() {
  showSaveModal.value = false;
  error.value = "";
  successMsg.value = "";
  if ((error.value = rowProblem())) return;
  saving.value = true;
  try {
    const payload = {
      week_number: form.value.week_number,
      year: form.value.year,
      project_id: form.value.project_id,
      entries: entriesPayload(),
      columns: form.value.columns,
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

// "Lataa PDF": with or without prices, when this user may see the prices
const pdfChoiceOpen = ref(false);
function askPdf() {
  if (reportHasPrices(store.currentReport)) pdfChoiceOpen.value = true;
  else handleDownloadPdf(false);
}

function handleDownloadPdf(withPrices) {
  store
    .downloadPdf(reportId.value, form.value.week_number, form.value.year, withPrices)
    .catch(() => {
      error.value = t("report.errorPdf");
    });
}

async function handleSubmit() {
  showSubmitModal.value = false;
  error.value = "";
  successMsg.value = "";
  if ((error.value = rowProblem())) return;
  submitting.value = true;
  try {
    await store.updateReport(reportId.value, {
      week_number: form.value.week_number,
      year: form.value.year,
      project_id: form.value.project_id,
      entries: entriesPayload(),
      columns: form.value.columns,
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
