<template>
  <div class="timer-task">
    <PriceItemPicker
      :model-value="modelValue.task_kind === 'item' ? modelValue.price_item_id : null"
      :custom="modelValue.task_kind === 'own'"
      :items="hourly"
      :list-name="listName"
      :codes="codes"
      :work-code="modelValue.task_kind === 'code' ? modelValue.work_code : null"
      :label="t('timer.task')"
      @update:model-value="setItem"
      @custom="setOwn"
      @code="setCode"
    />
    <input
      v-if="modelValue.task_kind === 'own'"
      ref="ownInput"
      :value="modelValue.description || ''"
      class="timer-task__own"
      maxlength="300"
      :placeholder="t('timer.ownPlaceholder')"
      data-timer-own
      @input="emit('update:modelValue', { ...modelValue, description: $event.target.value })"
    />
  </div>
</template>

<script setup>
import { computed, nextTick, ref, watch } from "vue";
import { useI18n } from "vue-i18n";
import api from "../api";
import PriceItemPicker from "./PriceItemPicker.vue";
import { useReportsStore } from "../stores/reports";

const props = defineProps({
  modelValue: { type: Object, required: true }, // { task_kind, price_item_id, work_code, description }
  projectId: { type: Number, default: null },
});
const emit = defineEmits(["update:modelValue"]);
const { t } = useI18n();
const reports = useReportsStore();

// The worker's price list of each project, fetched once
const lists = ref({});
const ownInput = ref(null);

async function loadList(id) {
  if (!id || lists.value[id]) return;
  try {
    lists.value = { ...lists.value, [id]: (await api.get(`/projects/${id}/price-items`)).data };
  } catch {
    lists.value = { ...lists.value, [id]: { items: [] } };
  }
}
watch(() => props.projectId, loadList, { immediate: true });
if (!reports.workCodes.length) reports.fetchWorkCodes().catch(() => {});

// Only hourly items count time: sub-parts of other items come up as items of their own
const hourly = computed(() => {
  const out = [];
  for (const i of lists.value[props.projectId]?.items ?? []) {
    if (i.kind === "hourly") out.push({ ...i, children: (i.children || []).filter((c) => c.kind === "hourly") });
    else out.push(...(i.children || []).filter((c) => c.kind === "hourly").map((c) => ({ ...c, children: [] })));
  }
  return out;
});
const listName = computed(() => lists.value[props.projectId]?.list?.name || "");
const codes = computed(() => reports.workCodes);

const NONE = { task_kind: "none", price_item_id: null, work_code: null, description: null };

function setItem(id) {
  emit("update:modelValue", id ? { ...NONE, task_kind: "item", price_item_id: id } : { ...NONE });
}
async function setOwn(name) {
  emit("update:modelValue", { ...NONE, task_kind: "own", description: name || "" });
  await nextTick();
  ownInput.value?.focus();
}
function setCode(code) {
  emit("update:modelValue", code === null || code === undefined ? { ...NONE } : { ...NONE, task_kind: "code", work_code: code });
}
</script>
