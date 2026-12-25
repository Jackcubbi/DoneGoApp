<template>
  <div class="prices-page">
    <div class="topbar only-mobile">
      <RouterLink :to="backTo" class="back-pill">
        <ArrowLeftIcon :size="18" /> {{ project?.name || t("prices.title") }}
      </RouterLink>
    </div>
    <RouterLink :to="backTo" class="back-link-sm only-desktop">
      <ArrowLeftIcon :size="15" /> {{ project?.name || t("prices.title") }}
    </RouterLink>

    <div v-if="loading" class="skeleton" style="height: 240px; margin-top: 12px" />

    <div v-else-if="!list" class="card empty">
      <p>{{ t("projectForm.notFound") }}</p>
      <RouterLink to="/dashboard" class="btn btn--outline">{{ t("projectForm.backToHome") }}</RouterLink>
    </div>

    <template v-else>
      <div class="page-head">
        <div>
          <span class="eyebrow">{{ project?.name }}</span>
          <h1>{{ t("prices.title") }}</h1>
          <p class="page-head__sub">
            {{ tab === "workers" ? t("prices.workers.sub") : t("prices.count", itemCount) }}
          </p>
        </div>
        <div v-if="list.can_edit && tab === 'list'" class="page-head__actions prices-page__tools">
          <button type="button" class="btn btn--outline" :disabled="importing" @click="fileInput.click()">
            <LoaderIcon v-if="importing" :size="16" class="spin" />
            <FileUpIcon v-else :size="16" />
            {{ t("prices.importPdf") }}
          </button>
          <button
            v-if="copySources.length"
            type="button"
            class="btn btn--outline"
            :aria-expanded="copyOpen"
            @click="copyOpen = !copyOpen"
          >
            <CopyIcon :size="16" /> {{ t("prices.copyFrom") }}
          </button>
          <input ref="fileInput" type="file" accept="application/pdf,.pdf" hidden @change="onFile" />
        </div>
      </div>

      <!-- Several lists (firm projects): one tab per list, and the workers -->
      <template v-if="lists.length">
        <div class="ptabs" role="tablist" :aria-label="t('prices.lists.tabsLabel')">
          <button
            v-for="l in lists"
            :key="l.id"
            type="button"
            role="tab"
            class="ptabs__tab"
            :class="{ 'is-active': tab === 'list' && l.id === currentListId }"
            :aria-selected="tab === 'list' && l.id === currentListId"
            @click="go({ tab: 'list', listId: l.id })"
          >
            <StarIcon v-if="l.is_default" :size="13" class="ptabs__star" :aria-label="t('prices.lists.default')" />
            <span class="ptabs__name">{{ l.name }}</span>
            <span class="ptabs__count">{{ l.item_count }}</span>
          </button>
          <button
            type="button"
            role="tab"
            class="ptabs__tab ptabs__tab--workers"
            :class="{ 'is-active': tab === 'workers' }"
            :aria-selected="tab === 'workers'"
            @click="go({ tab: 'workers' })"
          >
            <UsersIcon :size="14" /> {{ t("prices.workers.tab") }}
          </button>
          <button
            v-if="lists.length < MAX_LISTS"
            type="button"
            class="ptabs__new"
            :aria-expanded="form?.kind === 'new'"
            @click="openForm('new')"
          >
            <PlusIcon :size="14" /> {{ t("prices.lists.new") }}
          </button>
        </div>

        <div v-if="tab === 'list' && currentMeta" class="plist-meta">
          <span class="plist-meta__info">
            {{ t("prices.lists.workerCount", currentMeta.worker_count) }}
            <template v-if="currentMeta.is_default"> · {{ t("prices.lists.defaultInfo") }}</template>
          </span>
          <span class="plist-meta__actions">
            <button type="button" class="link-btn" :aria-expanded="form?.kind === 'rename'" @click="openForm('rename')">
              <PencilIcon :size="14" /> {{ t("prices.lists.rename") }}
            </button>
            <button v-if="!currentMeta.is_default" type="button" class="link-btn" :disabled="metaBusy" @click="makeDefault">
              <StarIcon :size="14" /> {{ t("prices.lists.makeDefault") }}
            </button>
            <button v-if="!currentMeta.is_default" type="button" class="link-btn link-btn--danger" @click="deleteOpen = true">
              <Trash2Icon :size="14" /> {{ t("prices.lists.delete") }}
            </button>
          </span>
        </div>

        <form v-if="form" class="card prices-copy plist-form" @submit.prevent="submitForm">
          <div class="field">
            <label for="pl-name">{{ form.kind === "new" ? t("prices.lists.newName") : t("prices.lists.renameLabel") }}</label>
            <input id="pl-name" ref="nameInput" v-model="form.name" maxlength="60" :placeholder="t('prices.lists.namePh')" />
          </div>
          <div v-if="form.kind === 'new'" class="field">
            <label for="pl-from">{{ t("prices.lists.startFrom") }}</label>
            <select id="pl-from" v-model="form.copyFrom">
              <option :value="null">{{ t("prices.lists.startEmpty") }}</option>
              <option v-for="l in lists" :key="l.id" :value="l.id">{{ t("prices.lists.startCopy", { name: l.name }) }}</option>
            </select>
          </div>
          <div class="plist-form__btns">
            <button type="button" class="btn btn--outline" @click="form = null">{{ t("confirm.cancel") }}</button>
            <button type="submit" class="btn btn--primary" :disabled="!form.name.trim() || metaBusy">
              {{ form.kind === "new" ? t("prices.lists.create") : t("prices.lists.saveName") }}
            </button>
          </div>
        </form>
      </template>

      <div v-if="tab === 'workers'">
        <div v-if="error" class="error-msg" role="alert">{{ error }}</div>
        <PriceWorkers
          ref="workersRef"
          :project-id="projectId"
          :lists="lists"
          :project-hour-price="project?.hour_price ?? null"
          @changed="refreshLists"
        />
      </div>

      <template v-else>
      <div v-if="copyOpen" class="card prices-copy">
        <div class="field">
          <label for="pl-copy">{{ t("prices.copyPick") }}</label>
          <select id="pl-copy" v-model="copyFrom">
            <option :value="null" disabled>–</option>
            <option v-for="p in copySources" :key="p.id" :value="p.id">
              {{ p.name }} · {{ t("prices.count", p.price_item_count) }}
            </option>
          </select>
        </div>
        <button type="button" class="btn btn--primary" :disabled="!copyFrom || copying" @click="copy">
          {{ t("prices.copy") }}
        </button>
      </div>

      <div v-if="error" class="error-msg" role="alert">{{ error }}</div>
      <div v-if="success" class="success-msg" role="status">{{ success }}</div>

      <!-- Review after an import or a copy: nothing is saved yet -->
      <div v-if="review" class="prices-review" role="status">
        <ListChecksIcon :size="20" />
        <div>
          <strong>{{ t("prices.review.title") }}</strong>
          <p>
            {{
              review.source === "pdf"
                ? t("prices.review.fromPdf", { n: review.count, file: review.name })
                : t("prices.review.fromProject", { n: review.count, project: review.name })
            }}
          </p>
        </div>
      </div>

      <!-- Editor -->
      <template v-if="list.can_edit">
        <div class="plist">
          <div class="plist__head only-desktop" aria-hidden="true">
            <span>{{ t("prices.col.code") }}</span>
            <span>{{ t("prices.col.name") }}</span>
            <span>{{ t("prices.col.kind") }}</span>
            <span>{{ t("prices.col.unit") }}</span>
            <span>{{ t("prices.col.price") }}</span>
            <span></span>
          </div>

          <p v-if="!rows.length" class="plist__empty">{{ t("prices.empty") }}</p>

          <div v-for="(main, mi) in rows" :key="main.key" class="plist__group">
            <PriceRow
              :row="main"
              :main="true"
              :first="mi === 0"
              :last="mi === rows.length - 1"
              :hour-label="hourLabel"
              @add-sub="addSub(main)"
              @up="move(rows, mi, -1)"
              @down="move(rows, mi, 1)"
              @indent="demote(mi)"
              @remove="rows.splice(mi, 1)"
            />
            <PriceRow
              v-for="(child, ci) in main.children"
              :key="child.key"
              :row="child"
              :main="false"
              :first="ci === 0"
              :last="ci === main.children.length - 1"
              :hour-label="hourLabel"
              @up="move(main.children, ci, -1)"
              @down="move(main.children, ci, 1)"
              @outdent="promote(mi, ci)"
              @remove="main.children.splice(ci, 1)"
            />
          </div>

          <button type="button" class="plist__add" @click="addMain">
            <PlusIcon :size="16" /> {{ t("prices.addItem") }}
          </button>
        </div>

        <datalist id="price-units">
          <option v-for="u in UNITS" :key="u" :value="u" />
        </datalist>

        <div v-if="review?.unparsed?.length" class="card prices-unparsed">
          <h2>{{ t("prices.review.unparsedTitle", { n: review.unparsed.length }) }}</h2>
          <p class="muted">{{ t("prices.review.unparsedHint") }}</p>
          <ul>
            <li v-for="(line, i) in review.unparsed" :key="i">
              <code>{{ line }}</code>
              <button type="button" class="prices-unparsed__add" @click="fromUnparsed(i)">
                <PlusIcon :size="14" /> {{ t("prices.review.addAsItem") }}
              </button>
            </li>
          </ul>
        </div>

        <div class="card prices-extra">
          <div class="field">
            <label for="pl-notes">{{ t("prices.notes") }}</label>
            <textarea id="pl-notes" v-model="notes" rows="4" maxlength="5000" :placeholder="t('prices.notesHint')" />
          </div>
          <label v-if="list.is_firm" class="toggle">
            <input v-model="showPrices" type="checkbox" />
            <span class="toggle__track" aria-hidden="true" />
            <span class="toggle__text">
              <strong>{{ t("prices.showPrices") }}</strong>
              <small>{{ t("prices.showPricesHint") }}</small>
            </span>
          </label>
        </div>

        <div class="action-bar prices-page__actions">
          <button v-if="dirty || review" type="button" class="btn btn--outline btn--lg" @click="discard">
            <Undo2Icon :size="18" /> {{ review ? t("prices.cancelImport") : t("prices.discard") }}
          </button>
          <button type="button" class="btn btn--primary btn--lg" :disabled="saving || (!dirty && !review)" @click="save">
            <SaveIcon :size="18" /> {{ saving ? t("report.saving") : t("prices.save") }}
          </button>
        </div>
      </template>

      <!-- Read-only (workers) -->
      <template v-else>
        <p class="prices-readonly-note">
          <InfoIcon :size="16" />
          {{ list.prices_visible ? t("prices.readOnly") : t("prices.pricesHidden") }}
        </p>
        <div v-if="!list.items.length" class="card empty">
          {{ list.is_firm ? t("prices.workers.noListForYou") : t("prices.empty") }}
        </div>
        <div v-else class="card plist-ro">
          <template v-for="m in list.items" :key="m.id">
            <div class="plist-ro__row plist-ro__row--main">
              <span class="plist-ro__name">
                <b v-if="m.code">{{ m.code }}</b> {{ m.name }}
              </span>
              <span class="plist-ro__price">{{ priceText(m) }}</span>
            </div>
            <div v-for="c in m.children" :key="c.id" class="plist-ro__row plist-ro__row--sub">
              <span class="plist-ro__name">
                <b v-if="c.code">{{ c.code }}</b> {{ c.name }}
              </span>
              <span class="plist-ro__price">{{ priceText(c) }}</span>
            </div>
          </template>
        </div>
        <div v-if="list.notes" class="card prices-notes">
          <h2>{{ t("prices.notes") }}</h2>
          <p>{{ list.notes }}</p>
        </div>
      </template>
      </template>
    </template>
  </div>

  <ConfirmModal
    v-model="deleteOpen"
    :title="t('prices.lists.deleteTitle', { name: currentMeta?.name ?? '' })"
    :message="t('prices.lists.deleteMsg', { n: currentMeta?.worker_count ?? 0, to: defaultMeta?.name ?? '' })"
    :confirm-label="t('prices.lists.delete')"
    :cancel-label="t('confirm.cancel')"
    icon="trash"
    :loading="metaBusy"
    @confirm="deleteList"
    @cancel="deleteOpen = false"
  />

  <ConfirmModal
    v-model="leaveOpen"
    :title="t('prices.leaveTitle')"
    :message="t('prices.leaveMsg')"
    :confirm-label="t('prices.leave')"
    :cancel-label="t('confirm.cancel')"
    variant="warning"
    @confirm="leave"
    @cancel="leaveOpen = false"
  />
</template>

<script setup>
import { computed, h, nextTick, onMounted, ref } from "vue";
import { useI18n } from "vue-i18n";
import { onBeforeRouteLeave, useRoute, useRouter } from "vue-router";
import {
  ArrowDownIcon,
  ArrowLeftIcon,
  ArrowUpIcon,
  CopyIcon,
  CornerDownRightIcon,
  FileUpIcon,
  IndentDecreaseIcon,
  IndentIncreaseIcon,
  InfoIcon,
  ListChecksIcon,
  LoaderIcon,
  PencilIcon,
  PlusIcon,
  SaveIcon,
  StarIcon,
  Trash2Icon,
  Undo2Icon,
  UsersIcon,
} from "lucide-vue-next";
import api from "../api";
import ConfirmModal from "../components/ConfirmModal.vue";
import PriceWorkers from "../components/PriceWorkers.vue";
import { useProjectsStore } from "../stores/projects";
import { formatQty, parseQty, priceLabel } from "../utils/pricing";

const { t, locale } = useI18n();
const route = useRoute();
const router = useRouter();
const projectsStore = useProjectsStore();

// Suggestions only: a unit is free text, as written in the project's price document
const UNITS = ["m²", "jm", "m", "kpl", "tk", "m³", "kg", "t", "erä", "vrk", "kk", "h"];

const projectId = computed(() => parseInt(route.params.id));
const project = computed(() => projectsStore.projects.find((p) => p.id === projectId.value));
const backTo = computed(() => `/projects/${projectId.value}`);
const hourLabel = computed(() => t("units.h"));

const loading = ref(true);
const list = ref(null); // the saved list from the server
const rows = ref([]); // the editable copy
const notes = ref("");
const showPrices = ref(false);
const review = ref(null); // { source: "pdf" | "copy", name, count, unparsed }
const error = ref("");
const success = ref("");
const saving = ref(false);
const importing = ref(false);
const copying = ref(false);
const copyOpen = ref(false);
const copyFrom = ref(null);
const fileInput = ref(null);
let snapshot = "";

// Several lists (managers of firm projects); empty for personal projects and workers
const MAX_LISTS = 30;
const lists = ref([]);
const currentListId = ref(null);
const tab = ref("list"); // "list" | "workers"
const workersRef = ref(null);
const currentMeta = computed(() => lists.value.find((l) => l.id === currentListId.value) ?? null);
const defaultMeta = computed(() => lists.value.find((l) => l.is_default) ?? null);

let keySeq = 0;
const nextKey = () => ++keySeq;

/** A number for an input: 18 -> "18", 5.55 -> "5,55" (fi). */
const priceText2 = (v) => (v === null || v === undefined ? "" : formatQty(v, locale.value));

function toRow(item) {
  return {
    key: nextKey(),
    id: item.id ?? null,
    code: item.code ?? "",
    name: item.name ?? "",
    kind: item.kind || "qty",
    unit: item.unit ?? "",
    price: priceText2(item.price),
    children: (item.children || []).map(toRow),
  };
}

function toPayload(r) {
  const out = {
    code: r.code.trim() || null,
    name: r.name.trim(),
    kind: r.kind,
    unit: r.kind === "pct" ? null : r.unit.trim() || null,
    price: r.price.trim() === "" ? null : parseQty(r.price),
  };
  if (r.id) out.id = r.id;
  if (r.children) out.children = r.children.map(toPayload);
  return out;
}

const payload = computed(() => ({
  items: rows.value.map(toPayload),
  notes: notes.value,
  ...(list.value?.is_firm ? { show_prices: showPrices.value } : {}),
}));
const dirty = computed(() => !!list.value && JSON.stringify(payload.value) !== snapshot);
const itemCount = computed(() =>
  list.value?.can_edit
    ? rows.value.reduce((a, r) => a + 1 + r.children.length, 0)
    : (list.value?.items ?? []).reduce((a, r) => a + 1 + r.children.length, 0),
);

const copySources = computed(() =>
  projectsStore.projects.filter((p) => p.id !== projectId.value && p.can_manage && p.price_item_count > 0),
);

function applySaved(data) {
  list.value = data;
  if (data.lists) lists.value = data.lists;
  if (data.list) currentListId.value = data.list.id;
  rows.value = data.items.map(toRow);
  notes.value = data.notes ?? "";
  showPrices.value = !!data.show_prices;
  snapshot = JSON.stringify(payload.value);
}

function applyDraft(draft, source, name) {
  rows.value = draft.items.map(toRow);
  if (draft.notes) notes.value = draft.notes;
  const count = draft.items.reduce((a, r) => a + 1 + (r.children?.length ?? 0), 0);
  review.value = { source, name, count, unparsed: [...(draft.unparsed ?? [])] };
}

function priceText(item) {
  return priceLabel(item, locale.value, list.value?.hour_price) || (list.value?.prices_visible ? "–" : "");
}

// --- editing
function blank() {
  return { key: nextKey(), id: null, code: "", name: "", kind: "qty", unit: "", price: "", children: [] };
}
function addMain() {
  rows.value.push(blank());
}
function addSub(main) {
  const row = blank();
  delete row.children;
  row.unit = main.unit;
  main.children.push(row);
}
function move(arr, i, d) {
  const j = i + d;
  if (j < 0 || j >= arr.length) return;
  [arr[i], arr[j]] = [arr[j], arr[i]];
}
/** A main item becomes the last sub-part of the one above (its own sub-parts come along). */
function demote(mi) {
  if (mi === 0) return;
  const [row] = rows.value.splice(mi, 1);
  const kids = row.children;
  delete row.children;
  rows.value[mi - 1].children.push(row, ...kids);
}
/** A sub-part becomes a main item right after its group. */
function promote(mi, ci) {
  const [row] = rows.value[mi].children.splice(ci, 1);
  rows.value.splice(mi + 1, 0, { ...row, children: [] });
}
function fromUnparsed(i) {
  const [line] = review.value.unparsed.splice(i, 1);
  rows.value.push({ ...blank(), name: line.slice(0, 300) });
}

function problem() {
  const all = rows.value.flatMap((r) => [r, ...r.children]);
  if (all.some((r) => !r.name.trim())) return t("prices.errors.name");
  if (all.some((r) => r.price.trim() !== "" && parseQty(r.price) === null)) return t("prices.errors.price");
  return "";
}

async function save() {
  error.value = success.value = "";
  if ((error.value = problem())) return;
  saving.value = true;
  try {
    const { data } = await api.put(`/projects/${projectId.value}/price-items`, payload.value, {
      params: currentListId.value ? { list_id: currentListId.value } : {},
    });
    applySaved(data);
    review.value = null;
    // With several lists, say which one was saved
    success.value = lists.value.length > 1 && data.list ? t("prices.savedNamed", { name: data.list.name }) : t("prices.saved");
    projectsStore.fetchProjects(); // the item count on the project
  } catch {
    error.value = t("prices.errors.save");
  } finally {
    saving.value = false;
  }
}

function discard() {
  applySaved(list.value);
  review.value = null;
  error.value = success.value = "";
}

// --- import and copy (drafts: nothing is saved until "Tallenna")
const IMPORT_ERRORS = {
  "PDF has no text": "noText",
  "PDF is encrypted": "encrypted",
  "PDF has too many pages": "tooManyPages",
  "PDF too large": "tooLarge",
  "Not a PDF": "notPdf",
};

async function onFile(e) {
  const file = e.target.files?.[0];
  e.target.value = "";
  if (!file) return;
  error.value = success.value = "";
  if (file.size > 5 * 1024 * 1024) {
    error.value = t("prices.errors.tooLarge");
    return;
  }
  importing.value = true;
  try {
    const form = new FormData();
    form.append("file", file);
    const { data } = await api.post(`/projects/${projectId.value}/price-items/import`, form);
    if (!data.items.length && !data.unparsed.length) {
      error.value = t("prices.errors.nothingFound");
      return;
    }
    applyDraft(data, "pdf", file.name);
  } catch (err) {
    const key = IMPORT_ERRORS[err.response?.data?.detail] ?? "unreadable";
    error.value = t(`prices.errors.${key}`);
  } finally {
    importing.value = false;
  }
}

async function copy() {
  error.value = success.value = "";
  copying.value = true;
  try {
    const { data } = await api.post(`/projects/${projectId.value}/price-items/copy-from/${copyFrom.value}`);
    const src = projectsStore.projects.find((p) => p.id === copyFrom.value);
    applyDraft(data, "copy", src?.name ?? "");
    copyOpen.value = false;
  } catch {
    error.value = t("prices.errors.save");
  } finally {
    copying.value = false;
  }
}

// --- leaving with unsaved changes (another page, or another tab)
const leaveOpen = ref(false);
let pendingTo = null;
let pendingTab = null;
let leaving = false;
function unsaved() {
  if (!list.value?.can_edit) return false;
  if (tab.value === "workers") return !!workersRef.value?.dirty;
  return dirty.value || !!review.value;
}
onBeforeRouteLeave((to) => {
  if (leaving || !unsaved()) return true;
  pendingTo = to.fullPath;
  pendingTab = null;
  leaveOpen.value = true;
  return false;
});
function leave() {
  leaveOpen.value = false;
  if (pendingTab) {
    const target = pendingTab;
    pendingTab = null;
    switchTo(target);
    return;
  }
  leaving = true;
  router.push(pendingTo);
}

// --- tabs and lists
function go(target) {
  if (target.tab === tab.value && (target.tab === "workers" || target.listId === currentListId.value)) return;
  if (unsaved()) {
    pendingTab = target;
    leaveOpen.value = true;
    return;
  }
  switchTo(target);
}

async function loadList(listId) {
  const { data } = await api.get(`/projects/${projectId.value}/price-items`, {
    params: listId ? { list_id: listId } : {},
  });
  applySaved(data);
  review.value = null;
  copyOpen.value = false;
}

async function switchTo(target) {
  error.value = success.value = "";
  form.value = null;
  if (target.tab === "workers") {
    tab.value = "workers";
    return;
  }
  try {
    await loadList(target.listId);
    tab.value = "list";
  } catch {
    error.value = t("prices.lists.loadFailed");
  }
}

async function refreshLists() {
  try {
    lists.value = (await api.get(`/projects/${projectId.value}/price-lists`)).data;
  } catch {
    /* the counts stay as they were */
  }
}

const form = ref(null); // { kind: "new" | "rename", name, copyFrom }
const nameInput = ref(null);
const metaBusy = ref(false);
const deleteOpen = ref(false);

function openForm(kind) {
  if (form.value?.kind === kind) {
    form.value = null;
    return;
  }
  form.value =
    kind === "new"
      ? { kind, name: "", copyFrom: tab.value === "list" ? currentListId.value : null }
      : { kind, name: currentMeta.value?.name ?? "" };
  nextTick(() => nameInput.value?.focus());
}

async function submitForm() {
  const name = form.value.name.trim();
  if (!name) return;
  error.value = success.value = "";
  metaBusy.value = true;
  try {
    if (form.value.kind === "new") {
      const target = { tab: "list", listId: null };
      const { data } = await api.post(`/projects/${projectId.value}/price-lists`, {
        name,
        copy_from_list_id: form.value.copyFrom,
      });
      target.listId = data.id;
      form.value = null;
      await refreshLists();
      if (unsaved()) {
        // asks first: the new list opens after "Poistu"
        pendingTab = target;
        leaveOpen.value = true;
      } else {
        await switchTo(target);
        success.value = t("prices.lists.created", { name });
      }
    } else {
      await api.patch(`/projects/${projectId.value}/price-lists/${currentListId.value}`, { name });
      form.value = null;
      await refreshLists();
    }
  } catch (err) {
    error.value = err.response?.data?.detail === "Too many price lists" ? t("prices.lists.tooMany") : t("prices.errors.save");
  } finally {
    metaBusy.value = false;
  }
}

async function makeDefault() {
  error.value = success.value = "";
  metaBusy.value = true;
  try {
    await api.patch(`/projects/${projectId.value}/price-lists/${currentListId.value}`, { is_default: true });
    await refreshLists();
  } catch {
    error.value = t("prices.errors.save");
  } finally {
    metaBusy.value = false;
  }
}

async function deleteList() {
  error.value = success.value = "";
  metaBusy.value = true;
  try {
    await api.delete(`/projects/${projectId.value}/price-lists/${currentListId.value}`);
    deleteOpen.value = false;
    await loadList(null); // the default list
    projectsStore.fetchProjects();
  } catch {
    deleteOpen.value = false;
    error.value = t("prices.errors.save");
  } finally {
    metaBusy.value = false;
  }
}

onMounted(async () => {
  try {
    const [res] = await Promise.all([
      api.get(`/projects/${projectId.value}/price-items`),
      projectsStore.fetchProjects(),
    ]);
    applySaved(res.data);
  } catch {
    list.value = null;
  } finally {
    loading.value = false;
  }
});

// One editable row (main item or sub-part)
const PriceRow = {
  props: { row: Object, main: Boolean, first: Boolean, last: Boolean, hourLabel: String },
  emits: ["add-sub", "up", "down", "indent", "outdent", "remove"],
  setup(props, { emit }) {
    const invalidPrice = () => props.row.price.trim() !== "" && parseQty(props.row.price) === null;
    const field = (cls, label, control) =>
      h("label", { class: ["pf", cls] }, [h("span", { class: "pf__lbl" }, label), control]);
    const iconBtn = (icon, label, ev, disabled = false, extra = "") =>
      h(
        "button",
        { type: "button", class: ["icon-btn", extra], title: label, "aria-label": label, disabled, onClick: () => emit(ev) },
        [h(icon, { size: 15 })],
      );
    return () => {
      const r = props.row;
      const unitControl =
        r.kind === "pct"
          ? h("span", { class: "pf__static" }, "%")
          : r.kind === "hourly"
            ? h("span", { class: "pf__static" }, props.hourLabel)
            : h("input", {
                value: r.unit,
                maxlength: 20,
                list: "price-units",
                onInput: (e) => (r.unit = e.target.value),
              });
      return h("div", { class: ["prow", props.main ? "prow--main" : "prow--sub"] }, [
        field("pf--code", t("prices.col.code"), h("input", {
          value: r.code, maxlength: 30, onInput: (e) => (r.code = e.target.value),
        })),
        field("pf--name", t("prices.col.name"), h("input", {
          value: r.name,
          maxlength: 300,
          class: { "is-invalid": !r.name.trim() },
          onInput: (e) => (r.name = e.target.value),
        })),
        field("pf--kind", t("prices.col.kind"), h(
          "select",
          { value: r.kind, onChange: (e) => (r.kind = e.target.value) },
          ["qty", "hourly", "pct"].map((k) => h("option", { value: k, selected: r.kind === k }, t(`prices.kinds.${k}`))),
        )),
        field("pf--unit", t("prices.col.unit"), unitControl),
        field("pf--price", t("prices.col.price"), h("span", { class: "pf__price" }, [
          h("input", {
            value: r.price,
            inputmode: "decimal",
            class: { "is-invalid": invalidPrice() },
            placeholder: r.kind === "hourly" ? t("prices.hourlyDefault") : "",
            onInput: (e) => (r.price = e.target.value),
          }),
          h("span", { class: "pf__suffix" }, r.kind === "pct" ? "%" : "€"),
        ])),
        h("div", { class: "prow__actions" }, [
          props.main ? iconBtn(CornerDownRightIcon, t("prices.addSub"), "add-sub") : null,
          iconBtn(ArrowUpIcon, t("prices.moveUp"), "up", props.first),
          iconBtn(ArrowDownIcon, t("prices.moveDown"), "down", props.last),
          props.main
            ? iconBtn(IndentIncreaseIcon, t("prices.demote"), "indent", props.first)
            : iconBtn(IndentDecreaseIcon, t("prices.promote"), "outdent"),
          iconBtn(Trash2Icon, t("prices.remove"), "remove", false, "icon-btn--danger"),
        ]),
      ]);
    };
  },
};
</script>
