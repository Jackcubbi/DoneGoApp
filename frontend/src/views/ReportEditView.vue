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
      <div>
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
            <div v-if="hasItems" class="rentry__grid">
              <label class="rf rf--wide">
                <span>{{ t("report.hoursCol") }}</span>
                <HoursPicker v-model="entry.hours" :label="t('report.hoursCol')" />
              </label>
              <div class="rf rf--wide">
                <span>{{ t("prices.report.item") }}</span>
                <PriceItemPicker
                  :model-value="entry.price_item_id"
                  :custom="entry.custom"
                  :items="priceList.items"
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
              <label v-if="entry.custom" class="rf rf--wide">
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
            <div v-else class="rentry__grid">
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
        <colgroup v-if="hasItems">
          <col style="width: 100px" />
          <col style="width: 180px" />
          <col />
          <col style="width: 120px" />
          <col style="width: 170px" />
          <col v-if="showPrices" style="width: 100px" />
          <col style="width: 60px" />
        </colgroup>
        <colgroup v-else>
          <col style="width: 100px" />
          <col style="width: 200px" />
          <col style="width: 90px" />
          <col />
          <col />
          <col style="width: 60px" />
        </colgroup>
        <thead>
          <tr v-if="hasItems">
            <th>{{ t("report.dayCol") }}</th>
            <th>{{ t("report.hoursCol") }}</th>
            <th>{{ t("prices.report.item") }}</th>
            <th>{{ t("prices.report.qty") }}</th>
            <th>{{ t("report.areaLabel") }}</th>
            <th v-if="showPrices" class="num">€</th>
            <th></th>
          </tr>
          <tr v-else>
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
              <template v-if="hasItems">
                <td>
                  <PriceItemPicker
                    small
                    :model-value="entry.price_item_id"
                    :custom="entry.custom"
                    :items="priceList.items"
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
              </template>
              <template v-else>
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
              </template>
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
            <template v-if="hasItems">
              <td></td>
              <td class="muted-note">{{ totalArea ? `${formatQty(totalArea, locale)} m²` : "" }}</td>
              <td></td>
              <td v-if="showPrices" class="num">
                <strong>{{ money(weekEarnings) }}</strong>
              </td>
              <td></td>
            </template>
            <template v-else>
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
            </template>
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
  RotateCwIcon,
} from "lucide-vue-next";
import { useRoute, useRouter, onBeforeRouteLeave } from "vue-router";
import { useReportsStore } from "../stores/reports";
import { useProjectsStore } from "../stores/projects";
import ConfirmModal from "../components/ConfirmModal.vue";
import PdfChoiceModal from "../components/PdfChoiceModal.vue";
import { reportHasPrices } from "../utils/reportTable";
import ReviewBanner from "../components/ReviewBanner.vue";
import HoursPicker from "../components/HoursPicker.vue";
import HoursValue from "../components/HoursValue.vue";
import PriceItemPicker from "../components/PriceItemPicker.vue";
import api from "../api";
import { formatHours, formatMoney, parseHours } from "../utils/format";
import { flatItems, formatQty, itemMap, parseQty, previewAmount } from "../utils/pricing";

const { t, locale } = useI18n();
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

const totalArea = computed(() => {
  const sum = form.value.entries.reduce((acc, e) => {
    if (e.price_item_id) return acc; // a price-list row has a quantity instead
    const v = parseFloat(String(e.area ?? "").replace(",", "."));
    return acc + (isNaN(v) ? 0 : v);
  }, 0);
  return sum === 0 ? "" : sum % 1 === 0 ? String(sum) : String(sum);
});
// The project's price list (hinnasto): rows pick an item and a quantity
const priceList = ref(null);
const hasItems = computed(() => (priceList.value?.items?.length ?? 0) > 0);
const showPrices = computed(() => hasItems.value && !!priceList.value?.prices_visible);
const items = computed(() => itemMap(priceList.value?.items));
const hourPrice = computed(() => priceList.value?.hour_price ?? null);
const baseOptions = computed(() =>
  flatItems(priceList.value?.items).filter(({ item }) => item.kind === "qty"),
);

watch(
  () => [project.value?.id, project.value?.price_item_count],
  async ([id, count]) => {
    if (!id || !count) {
      priceList.value = null;
      return;
    }
    try {
      priceList.value = (await api.get(`/projects/${id}/price-items`)).data;
    } catch {
      priceList.value = null;
    }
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
  const p = project.value;
  const sum =
    parseHours(e.hours) * (parseFloat(p?.hour_price) || 0) +
    (parseQty(e.area) ?? 0) * (parseFloat(p?.m2_price) || 0);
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
            item_name: e.item_name ?? null,
            custom: !e.price_item_id && !e.item_name && !!e.description,
          }))
        : [blankRow(day)];
    });
  }
  form.value.entries.forEach((e) => !isBlank(e) && openDays.add(e.day));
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
