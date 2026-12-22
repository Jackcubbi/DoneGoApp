<template>
  <!-- Big totals: 7<small>h</small> 30<small>min</small> -->
  <span class="hours-value">
    <template v-if="parts.h || !parts.m">{{ parts.h }}<small>{{ t("units.h") }}</small></template>
    <template v-if="parts.m">{{ parts.h ? " " : "" }}{{ parts.m }}<small>{{ t("units.min") }}</small></template>
  </span>
</template>

<script setup>
import { computed } from "vue";
import { useI18n } from "vue-i18n";
import { hoursParts } from "../utils/format";

const props = defineProps({ value: { type: [String, Number], default: 0 } });
const { t } = useI18n();
const parts = computed(() => hoursParts(props.value));
</script>
