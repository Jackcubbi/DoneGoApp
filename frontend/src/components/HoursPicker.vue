<template>
  <!-- Work time as hours + minutes in 15-minute steps; the value is decimal hours ("7.5") -->
  <span class="hours-picker" role="group" :aria-label="label">
    <select :value="hSel" :aria-label="`${label}: ${t('units.h')}`" @change="onHours($event.target.value)">
      <option value="">–</option>
      <option v-for="h in HOURS" :key="h" :value="String(h)">{{ h }} {{ t("units.h") }}</option>
    </select>
    <select :value="mSel" :aria-label="`${label}: ${t('units.min')}`" :disabled="hSel === '24'" @change="onMinutes($event.target.value)">
      <option v-for="m in minuteOptions" :key="m" :value="String(m)">{{ String(m).padStart(2, "0") }} {{ t("units.min") }}</option>
    </select>
  </span>
</template>

<script setup>
import { computed } from "vue";
import { useI18n } from "vue-i18n";
import { hoursParts } from "../utils/format";

const props = defineProps({
  modelValue: { type: [String, Number], default: null },
  label: { type: String, default: "" },
});
const emit = defineEmits(["update:modelValue"]);
const { t } = useI18n();

const HOURS = Array.from({ length: 25 }, (_, i) => i); // 0–24
const STEPS = [0, 15, 30, 45];

const empty = computed(() => props.modelValue === null || props.modelValue === undefined || props.modelValue === "");
const parts = computed(() => hoursParts(props.modelValue));
const hSel = computed(() => (empty.value ? "" : String(parts.value.h)));
const mSel = computed(() => String(empty.value ? 0 : parts.value.m));
// An older value off the 15-minute grid (e.g. 20 min) stays selectable, so it isn't lost
const minuteOptions = computed(() =>
  STEPS.includes(parts.value.m) ? STEPS : [...STEPS, parts.value.m].sort((a, b) => a - b),
);

function emitValue(h, m) {
  if (h === null || (h === 0 && m === 0)) return emit("update:modelValue", null);
  const total = Math.min(h * 60 + m, 24 * 60);
  emit("update:modelValue", String(Math.round((total / 60) * 10000) / 10000));
}

function onHours(v) {
  if (v === "") return emitValue(null, 0);
  const h = Number(v);
  emitValue(h, h === 24 ? 0 : Number(mSel.value));
}

function onMinutes(v) {
  emitValue(hSel.value === "" ? 0 : Number(hSel.value), Number(v));
}
</script>
