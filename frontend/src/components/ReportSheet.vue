<template>
  <div class="report-sheet">
    <div class="rsum">
      <div>
        <span class="hero__label">{{ t("report.hoursTotal") }}</span>
        <strong><HoursValue :value="report.hours" /></strong>
      </div>
      <div>
        <span class="hero__label">{{ t("report.areaTotal") }}</span>
        <strong>{{ fmt(report.area) }}<small>m²</small></strong>
      </div>
      <div v-if="showMoney" class="rsum__money">
        <span class="hero__label">{{ t("prices.report.earnings") }}</span>
        <strong>{{ formatMoney(report.amount, locale) }}</strong>
      </div>
    </div>

    <ReportTable v-model:prices="priceView.show" :report="report" :code-label="codeLabel" />
  </div>
</template>

<script setup>
import { computed } from "vue";
import HoursValue from "./HoursValue.vue";
import ReportTable from "./ReportTable.vue";
import { formatMoney } from "../utils/format";
import { reportHasPrices } from "../utils/reportTable";
import { priceView } from "../utils/showPrices";
import { useI18n } from "vue-i18n";

// Read-only week for firm review: summary tiles and the universal table.
// A main contractor gets no prices (report.amount is null), so no € and no switch.
const props = defineProps({ report: { type: Object, required: true } });
const { t, locale } = useI18n();

const fmt = (n) => (Math.round((n || 0) * 100) / 100).toLocaleString("fi-FI");
const showMoney = computed(
  () => props.report.amount !== null && props.report.amount !== undefined && reportHasPrices(props.report) && priceView.show,
);

const codeLabel = (code) => {
  if (!code) return "–";
  // The name explains the work to the client; the number is the author's own shortcut
  return props.report.work_codes?.[String(code)] || String(code);
};
</script>
