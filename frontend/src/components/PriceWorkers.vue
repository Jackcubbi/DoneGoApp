<template>
  <div class="pworkers">
    <p class="pworkers__intro">{{ t("prices.workers.intro") }}</p>

    <div v-if="loading" class="skeleton" style="height: 160px" />
    <div v-else-if="loadFailed" class="card empty">
      <p>{{ t("prices.workers.loadFailed") }}</p>
      <button type="button" class="btn btn--outline" @click="load">{{ t("report.retry") }}</button>
    </div>
    <div v-else-if="!workers.length" class="card empty">{{ t("prices.workers.none") }}</div>

    <div v-else class="card pworkers__list">
      <div v-for="w in workers" :key="w.user_id" class="pworker" :class="{ 'is-open': openId === w.user_id }">
        <div class="pworker__row">
          <span class="pworker__name">{{ w.name }}</span>
          <!-- The worker's own hour price; empty: the project's -->
          <label class="pworker__rate" :class="{ 'is-own': w.rateSaved !== '', 'is-bad': rateBad(w) }">
            <span class="pworker__rate-label">{{ t("prices.workers.hourRate") }}</span>
            <span class="pworker__rate-box">
              <input
                v-model="w.rate"
                inputmode="decimal"
                :placeholder="projectRateText"
                :disabled="rateBusy === w.user_id"
                :aria-label="t('prices.workers.hourRateFor', { name: w.name })"
                :aria-invalid="rateBad(w)"
                @keydown.enter.prevent="$event.target.blur()"
                @blur="saveRate(w)"
              />
              <span class="pworker__rate-unit">€/{{ t("units.h") }}</span>
            </span>
            <span v-if="rateDone === w.user_id" class="pworker__rate-ok" role="status">
              <CheckIcon :size="15" /> {{ t("prices.workers.hourRateSaved") }}
            </span>
          </label>
          <label class="pworker__list">
            <select
              :value="w.price_list_id ?? ''"
              :class="{ 'is-none': !w.price_list_id }"
              :disabled="busyId === w.user_id"
              :aria-label="t('prices.workers.listFor', { name: w.name })"
              @change="askMove(w, $event)"
            >
              <option value="">{{ t("prices.workers.noList") }}</option>
              <option v-for="l in lists" :key="l.id" :value="l.id">{{ l.name }}</option>
            </select>
          </label>
          <button
            type="button"
            class="btn btn--outline pworker__own"
            :disabled="!w.price_list_id"
            :aria-expanded="openId === w.user_id"
            @click="toggle(w)"
          >
            <UserCogIcon :size="15" />
            {{ t("prices.workers.ownPrices", { n: w.override_count }) }}
          </button>
        </div>

        <!-- The worker's own prices on top of their list -->
        <div v-if="openId === w.user_id" class="pworker__panel">
          <div v-if="!panel" class="skeleton" style="height: 120px" />
          <template v-else>
            <p class="pworker__hint">{{ t("prices.workers.ownHint", { name: panel.list?.name ?? "" }) }}</p>
            <p v-if="!rows.length" class="pworker__hint">{{ t("prices.workers.listEmpty") }}</p>
            <div v-else class="pown">
              <div class="pown__head only-desktop" aria-hidden="true">
                <span>{{ t("prices.col.name") }}</span>
                <span>{{ t("prices.workers.listPrice") }}</span>
                <span>{{ t("prices.workers.ownPrice") }}</span>
              </div>
              <div
                v-for="r in rows"
                :key="r.id"
                class="pown__row"
                :class="{ 'pown__row--sub': r.sub, 'is-own': r.value.trim() !== '', 'is-bad': bad(r) }"
              >
                <span class="pown__name"><b v-if="r.code">{{ r.code }}</b> {{ r.name }}</span>
                <span class="pown__list">
                  <span class="only-mobile">{{ t("prices.workers.listPrice") }}:</span>
                  {{ listLabel(r) || "–" }}
                </span>
                <label class="pown__input">
                  <input
                    :aria-label="t('prices.workers.ownPriceFor', { item: r.name })"
                    v-model="r.value"
                    inputmode="decimal"
                    :placeholder="asText(r.list_price) || t('prices.workers.useList')"
                    :aria-invalid="bad(r)"
                  />
                  <span class="pown__suffix">{{ r.kind === "pct" ? "%" : r.kind === "hourly" ? `€/${t("units.h")}` : r.unit ? `€/${r.unit}` : "€" }}</span>
                </label>
              </div>
            </div>
            <div v-if="panelError" class="error-msg" role="alert">{{ panelError }}</div>
            <div v-if="panelSaved" class="success-msg" role="status">{{ t("prices.workers.saved") }}</div>
            <div class="pworker__actions">
              <button type="button" class="btn btn--outline" :disabled="!panelDirty" @click="resetPanel">
                {{ t("prices.discard") }}
              </button>
              <button type="button" class="btn btn--primary" :disabled="!panelDirty || savingPanel" @click="savePanel">
                <SaveIcon :size="16" /> {{ savingPanel ? t("report.saving") : t("prices.workers.save") }}
              </button>
            </div>
          </template>
        </div>
      </div>
    </div>
    <div v-if="error" class="error-msg" role="alert" style="margin-top: 12px">{{ error }}</div>
  </div>

  <ConfirmModal
    v-model="moveOpen"
    :title="t('prices.workers.moveTitle')"
    :message="t('prices.workers.moveMsg', { name: moving?.worker.name ?? '', n: moving?.worker.override_count ?? 0 })"
    :confirm-label="t('prices.workers.move')"
    :cancel-label="t('confirm.cancel')"
    variant="warning"
    @confirm="doMove"
    @cancel="cancelMove"
  />
</template>

<script setup>
import { computed, onMounted, ref } from "vue";
import { useI18n } from "vue-i18n";
import { CheckIcon, SaveIcon, UserCogIcon } from "lucide-vue-next";
import api from "../api";
import ConfirmModal from "./ConfirmModal.vue";
import { formatQty, parseQty, priceLabel } from "../utils/pricing";

const props = defineProps({
  projectId: { type: Number, required: true },
  lists: { type: Array, required: true },
  projectHourPrice: { type: Number, default: null }, // shown where a worker has no own hour price
});
const emit = defineEmits(["changed"]);

const { t, locale } = useI18n();

const loading = ref(true);
const loadFailed = ref(false);
const workers = ref([]);
const error = ref("");
const busyId = ref(null);

async function load() {
  loading.value = true;
  loadFailed.value = false;
  try {
    workers.value = (await api.get(`/projects/${props.projectId}/price-workers`)).data.map((w) => ({
      ...w,
      rate: asText(w.hour_price),
      rateSaved: asText(w.hour_price),
    }));
  } catch {
    loadFailed.value = true;
  } finally {
    loading.value = false;
  }
}
onMounted(load);

// --- the worker's own hour price: saved when the field is left
const rateBusy = ref(null);
const rateDone = ref(null);
let rateTimer = null;
const projectRateText = computed(() =>
  props.projectHourPrice !== null && props.projectHourPrice !== undefined
    ? t("prices.workers.hourRateProject", { price: formatQty(props.projectHourPrice, locale.value) })
    : "–",
);
const rateBad = (w) => w.rate.trim() !== "" && (parseQty(w.rate) === null || parseQty(w.rate) < 0 || parseQty(w.rate) >= 10000);

async function saveRate(w) {
  if (w.rate.trim() === w.rateSaved) return;
  if (rateBad(w)) {
    error.value = t("prices.workers.hourRateBad");
    return;
  }
  error.value = "";
  rateBusy.value = w.user_id;
  try {
    const price = w.rate.trim() === "" ? null : parseQty(w.rate);
    const { data } = await api.put(`/projects/${props.projectId}/price-workers/${w.user_id}/hour-price`, { hour_price: price });
    w.hour_price = data.hour_price;
    w.rate = w.rateSaved = asText(data.hour_price);
    rateDone.value = w.user_id;
    clearTimeout(rateTimer);
    rateTimer = setTimeout(() => (rateDone.value = null), 2500);
  } catch {
    error.value = t("prices.errors.save");
  } finally {
    rateBusy.value = null;
  }
}

// --- moving a worker to another list (their own prices were for the old list: they go)
const moveOpen = ref(false);
const moving = ref(null); // { worker, listId, select }

function askMove(worker, e) {
  const listId = e.target.value === "" ? null : parseInt(e.target.value);
  if (worker.override_count > 0) {
    moving.value = { worker, listId, select: e.target };
    moveOpen.value = true;
  } else move(worker, listId, e.target);
}
function cancelMove() {
  if (moving.value) moving.value.select.value = String(moving.value.worker.price_list_id ?? "");
  moving.value = null;
  moveOpen.value = false;
}
function doMove() {
  const m = moving.value;
  moveOpen.value = false;
  moving.value = null;
  if (m) move(m.worker, m.listId, m.select);
}
async function move(worker, listId, select) {
  error.value = "";
  busyId.value = worker.user_id;
  try {
    await api.put(`/projects/${props.projectId}/price-workers/${worker.user_id}`, { price_list_id: listId });
    worker.price_list_id = listId;
    worker.override_count = 0;
    if (openId.value === worker.user_id) {
      if (listId) openPanel(worker);
      else openId.value = null;
    }
    emit("changed");
  } catch {
    select.value = String(worker.price_list_id ?? "");
    error.value = t("prices.errors.save");
  } finally {
    busyId.value = null;
  }
}

// --- own prices
const openId = ref(null);
const panel = ref(null);
const rows = ref([]);
const panelError = ref("");
const panelSaved = ref(false);
const savingPanel = ref(false);

const asText = (v) => (v === null || v === undefined ? "" : formatQty(v, locale.value));

function fill(data) {
  panel.value = data;
  rows.value = data.items.flatMap((m) => [m, ...(m.children ?? []).map((c) => ({ ...c, sub: true }))]).map((i) => ({
    id: i.id,
    code: i.code,
    name: i.name,
    kind: i.kind,
    unit: i.unit,
    sub: !!i.sub,
    list_price: i.list_price,
    saved: asText(i.own_price),
    value: asText(i.own_price),
  }));
}

async function openPanel(worker) {
  panel.value = null;
  panelError.value = "";
  panelSaved.value = false;
  try {
    fill((await api.get(`/projects/${props.projectId}/price-workers/${worker.user_id}/overrides`)).data);
  } catch {
    openId.value = null;
    error.value = t("prices.workers.loadFailed");
  }
}

function toggle(worker) {
  if (openId.value === worker.user_id) {
    openId.value = null;
    return;
  }
  openId.value = worker.user_id;
  openPanel(worker);
}

const bad = (r) => r.value.trim() !== "" && (parseQty(r.value) === null || (r.kind === "pct" && parseQty(r.value) > 1000));
const changed = computed(() => rows.value.filter((r) => r.value.trim() !== r.saved));
const panelDirty = computed(() => !!panel.value && changed.value.length > 0);

function listLabel(r) {
  return priceLabel({ kind: r.kind, unit: r.unit, price: r.list_price }, locale.value, panel.value?.hour_price);
}

function resetPanel() {
  rows.value.forEach((r) => (r.value = r.saved));
  panelError.value = "";
}

async function savePanel() {
  panelError.value = "";
  panelSaved.value = false;
  if (rows.value.some(bad)) {
    panelError.value = t("prices.errors.price");
    return;
  }
  savingPanel.value = true;
  const uid = openId.value;
  try {
    const items = changed.value.map((r) => ({ item_id: r.id, price: r.value.trim() === "" ? null : parseQty(r.value) }));
    const { data } = await api.put(`/projects/${props.projectId}/price-workers/${uid}/overrides`, { items });
    fill(data);
    const w = workers.value.find((x) => x.user_id === uid);
    if (w) w.override_count = rows.value.filter((r) => r.saved !== "").length;
    panelSaved.value = true;
  } catch {
    panelError.value = t("prices.errors.save");
  } finally {
    savingPanel.value = false;
  }
}

defineExpose({ dirty: panelDirty, reload: load });
</script>
