<template>
  <div class="ipick" :class="{ 'ipick--sm': small }">
    <button
      ref="trigger"
      type="button"
      class="ipick__trigger"
      :class="{ 'is-empty': !selected && !fallback && !custom && !codeSel }"
      :aria-label="label"
      aria-haspopup="listbox"
      :aria-expanded="open"
      @click="toggle"
    >
      <span class="ipick__value">
        <template v-if="custom">
          <PencilLineIcon :size="small ? 13 : 15" class="ipick__custom-icon" />
          {{ t("prices.report.customShort") }}
        </template>
        <template v-else-if="codeSel">
          <HashIcon :size="small ? 13 : 15" class="ipick__custom-icon" />
          <span class="ipick__code">{{ codeSel.code }}</span>
          {{ codeSel.description }}
        </template>
        <template v-else-if="selected">
          <span v-if="selected.code" class="ipick__code">{{ selected.code }}</span>
          {{ selected.name }}
        </template>
        <template v-else-if="fallback">{{ fallback }}</template>
        <template v-else>{{ t("prices.report.pick") }}</template>
      </span>
      <ChevronDownIcon :size="small ? 14 : 16" class="ipick__chevron" />
    </button>

    <Teleport to="body">
      <div v-if="open" ref="panel" class="ipick__panel" :style="panelStyle" @keydown="onKey">
        <div class="ipick__search">
          <SearchIcon :size="15" />
          <input
            ref="search"
            v-model="query"
            type="search"
            :placeholder="t('prices.report.search')"
            :aria-label="t('prices.report.search')"
            autocomplete="off"
          />
        </div>
        <ul class="ipick__list" role="listbox" :aria-label="label">
          <template v-for="(opt, i) in options" :key="opt.key">
            <li v-if="opt.head" class="ipick__head" role="presentation">{{ opt.head }}</li>
            <li
              v-if="opt.type === 'none'"
              :ref="(el) => (optionEls[i] = el)"
              role="option"
              class="ipick__opt ipick__opt--none"
              :class="{ 'is-active': active === i }"
              :aria-selected="modelValue === null && !custom && !codeSel"
              @mousedown.prevent="choose(null)"
              @mousemove="active = i"
            >
              {{ t("prices.report.noItem") }}
            </li>
            <li
              v-else-if="opt.type === 'custom'"
              :ref="(el) => (optionEls[i] = el)"
              role="option"
              class="ipick__opt ipick__opt--custom"
              :class="{ 'is-active': active === i, 'is-selected': custom }"
              :aria-selected="custom"
              @mousedown.prevent="chooseCustom"
              @mousemove="active = i"
            >
              <span class="ipick__name">
                <PencilLineIcon :size="14" />
                {{ query.trim() ? t("prices.report.customWith", { name: query.trim() }) : t("prices.report.custom") }}
              </span>
            </li>
            <li
              v-else-if="opt.type === 'code'"
              :ref="(el) => (optionEls[i] = el)"
              role="option"
              class="ipick__opt ipick__opt--code"
              :class="{ 'is-active': active === i, 'is-selected': codeSel?.code === opt.code.code }"
              :aria-selected="codeSel?.code === opt.code.code"
              @mousedown.prevent="chooseCode(opt.code.code)"
              @mousemove="active = i"
            >
              <span class="ipick__name">
                <span class="ipick__code">{{ opt.code.code }}</span>
                {{ opt.code.description }}
              </span>
            </li>
            <li
              v-else
              :ref="(el) => (optionEls[i] = el)"
              role="option"
              class="ipick__opt"
              :class="{
                'ipick__opt--main': opt.depth === 0 && hasChildren(opt.item),
                'ipick__opt--sub': opt.depth === 1,
                'is-active': active === i,
                'is-selected': !custom && !codeSel && opt.item.id === modelValue,
              }"
              :aria-selected="!custom && !codeSel && opt.item.id === modelValue"
              @mousedown.prevent="choose(opt.item.id)"
              @mousemove="active = i"
            >
              <span class="ipick__name">
                <span v-if="opt.item.code" class="ipick__code">{{ opt.item.code }}</span>
                {{ opt.item.name }}
                <small v-if="opt.depth === 0 && hasChildren(opt.item)" class="ipick__whole">
                  {{ t("prices.report.whole") }}
                </small>
              </span>
              <span class="ipick__price">{{ meta(opt.item) }}</span>
            </li>
          </template>
          <li v-if="!filtered.length && !filteredCodes.length && query" class="ipick__empty">{{ t("prices.report.noResults") }}</li>
        </ul>
      </div>
    </Teleport>
  </div>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, ref, watch } from "vue";
import { useI18n } from "vue-i18n";
import { ChevronDownIcon, HashIcon, PencilLineIcon, SearchIcon } from "lucide-vue-next";
import { flatItems, priceLabel } from "../utils/pricing";

// Searchable item picker for a report row: lists can have 100+ items, so a
// native <select> isn't enough. The panel is teleported to <body> so the
// report table's scroll box doesn't clip it.
const props = defineProps({
  modelValue: { type: Number, default: null },
  items: { type: Array, default: () => [] }, // the price list tree
  hourPrice: { type: Number, default: null },
  label: { type: String, default: "" },
  fallback: { type: String, default: "" }, // saved name of an item no longer in the list
  small: { type: Boolean, default: false },
  custom: { type: Boolean, default: false }, // the row has the worker's own description
  codes: { type: Array, default: () => [] }, // the worker's work codes [{ code, description }]
  workCode: { type: Number, default: null }, // the row's work code (rows without an item)
  listName: { type: String, default: "" }, // the price list's name, heads its items
});
// "custom": "Oma kuvaus" was chosen (payload: the search text, to start the description)
// "code": a work code was chosen (payload: the code number)
const emit = defineEmits(["update:modelValue", "custom", "code"]);
const { t, locale } = useI18n();

const open = ref(false);
const query = ref("");
const active = ref(-1);
const trigger = ref(null);
const panel = ref(null);
const search = ref(null);
const panelStyle = ref({});
const optionEls = [];

const rows = computed(() => flatItems(props.items));
const selected = computed(() => rows.value.find((r) => r.item.id === props.modelValue)?.item ?? null);
const codeSel = computed(() =>
  props.modelValue || props.custom || props.workCode === null || props.workCode === undefined
    ? null
    : props.codes.find((c) => c.code === props.workCode) ?? { code: props.workCode, description: "" },
);
const hasChildren = (item) => (item.children || []).length > 0;

const norm = (s) => String(s ?? "").toLocaleLowerCase();
const filtered = computed(() => {
  const q = norm(query.value).trim();
  if (!q) return rows.value;
  const words = q.split(/\s+/);
  const hit = (item) => words.every((w) => norm(`${item.code ?? ""} ${item.name}`).includes(w));
  // A matching sub-part brings its main item along, so the group stays readable
  return rows.value.filter(
    (r) => hit(r.item) || (r.depth === 0 && (r.item.children || []).some(hit)),
  );
});

const filteredCodes = computed(() => {
  const q = norm(query.value).trim();
  if (!q) return props.codes;
  const words = q.split(/\s+/);
  return props.codes.filter((c) => words.every((w) => norm(`${c.code} ${c.description}`).includes(w)));
});

// What the list shows, in order: no item, the price list, own description, then work codes
const options = computed(() => [
  ...(query.value ? [] : [{ type: "none", key: "none" }]),
  ...filtered.value.map((r, i) => ({
    type: "item", key: r.item.id, ...r,
    head: i === 0 ? props.listName || (filteredCodes.value.length ? t("prices.title") : "") : "",
  })),
  { type: "custom", key: "custom" },
  ...filteredCodes.value.map((c, i) => ({
    type: "code", key: `code-${c.code}`, code: c, head: i === 0 ? t("prices.report.codesHead") : "",
  })),
]);

function meta(item) {
  const price = priceLabel(item, locale.value, props.hourPrice);
  if (price) return price;
  if (item.kind === "hourly") return t("prices.kinds.hourly");
  return item.kind === "pct" ? "%" : item.unit || "";
}

function place() {
  const r = trigger.value?.getBoundingClientRect();
  if (!r) return;
  const width = Math.min(Math.max(r.width, 320), window.innerWidth - 16);
  const left = Math.min(Math.max(8, r.left), window.innerWidth - width - 8);
  const below = window.innerHeight - r.bottom - 12;
  const above = r.top - 12;
  const up = below < 260 && above > below;
  const maxHeight = Math.min(420, Math.max(180, up ? above : below));
  panelStyle.value = {
    left: `${left}px`,
    width: `${width}px`,
    maxHeight: `${maxHeight}px`,
    ...(up ? { bottom: `${window.innerHeight - r.top + 4}px` } : { top: `${r.bottom + 4}px` }),
  };
}

async function toggle() {
  if (open.value) return close();
  query.value = "";
  const at = options.value.findIndex((o) =>
    props.custom
      ? o.type === "custom"
      : codeSel.value
        ? o.type === "code" && o.code.code === codeSel.value.code
        : o.type === "item"
          ? o.item.id === props.modelValue
          : o.type === "none" && props.modelValue === null,
  );
  active.value = Math.max(0, at);
  place();
  open.value = true;
  await nextTick();
  search.value?.focus({ preventScroll: true });
  optionEls[active.value]?.scrollIntoView?.({ block: "nearest" });
}

function close(focus = false) {
  open.value = false;
  if (focus) trigger.value?.focus();
}

function choose(id) {
  emit("update:modelValue", id);
  close(true);
}

function chooseCode(code) {
  emit("code", code);
  close(true);
}

function chooseCustom() {
  emit("custom", query.value.trim());
  close();
}

function onKey(e) {
  const n = options.value.length;
  if (e.key === "Escape") {
    e.preventDefault();
    close(true);
  } else if (e.key === "ArrowDown") {
    e.preventDefault();
    active.value = Math.min(n - 1, active.value + 1);
  } else if (e.key === "ArrowUp") {
    e.preventDefault();
    active.value = Math.max(0, active.value - 1);
  } else if (e.key === "Enter") {
    e.preventDefault();
    const opt = options.value[active.value];
    if (opt?.type === "none") choose(null);
    else if (opt?.type === "custom") chooseCustom();
    else if (opt?.type === "code") chooseCode(opt.code.code);
    else if (opt) choose(opt.item.id);
  } else if (e.key === "Tab") {
    close();
  } else return;
  nextTick(() => optionEls[active.value]?.scrollIntoView?.({ block: "nearest" }));
}

// Typing: the first match is active (Enter picks it); no match leaves "Oma kuvaus"
watch(query, () => (active.value = filtered.value.length ? 0 : filteredCodes.value.length ? 1 : 0));

// Close on a tap outside. A scroll or resize (also a phone keyboard opening)
// moves the panel with its field, and closes it only once the field is gone.
function onDocDown(e) {
  if (!panel.value?.contains(e.target) && !trigger.value?.contains(e.target)) close();
}
function follow(e) {
  if (e?.type === "scroll" && panel.value?.contains(e.target)) return;
  const r = trigger.value?.getBoundingClientRect();
  if (!r || r.bottom < 0 || r.top > window.innerHeight) close();
  else place();
}
watch(open, (v) => {
  const fn = v ? "addEventListener" : "removeEventListener";
  document[fn]("pointerdown", onDocDown, true);
  window[fn]("scroll", follow, true);
  window[fn]("resize", follow);
});
onBeforeUnmount(() => {
  document.removeEventListener("pointerdown", onDocDown, true);
  window.removeEventListener("scroll", follow, true);
  window.removeEventListener("resize", follow);
});
</script>
