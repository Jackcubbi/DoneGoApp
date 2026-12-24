<template>
  <div class="rtable">
    <!-- With or without prices: offered only when the reader may see them -->
    <label v-if="canPrice && toggle" class="toggle rtable__toggle">
      <input v-model="prices" type="checkbox" />
      <span class="toggle__track" aria-hidden="true" />
      <span class="toggle__text"><strong>{{ t("report.showPrices") }}</strong></span>
    </label>

    <!-- Mobile: days with work -->
    <div class="rdays only-mobile">
      <section v-for="d in table.days" :key="d.day" class="rday rday--open">
        <header class="rday__head">
          <div class="rday__name">
            <strong>{{ t("report.days." + d.day) }}</strong>
            <span>{{ weekDates[d.day] }}</span>
          </div>
          <span v-if="dayHours(d)" class="rday__total">{{ formatHours(dayHours(d)) }}</span>
        </header>
        <div v-for="(r, i) in d.rows" :key="r.entry.id ?? i" class="rline">
          <div class="rline__nums">
            <strong>{{ r.hours || "–" }}</strong>
            <span v-if="r.qty">{{ r.qty }}</span>
          </div>
          <div class="rline__text">
            <span class="rline__item">{{ r.phase || "–" }}</span>
            <span v-if="r.objects">{{ r.objects }}</span>
            <span v-if="showMoney && r.unitPrice" class="rline__price">{{ r.unitPrice }}</span>
          </div>
          <span v-if="showMoney" class="rline__money">{{ r.amount !== null ? formatMoney(r.amount, locale) : "–" }}</span>
        </div>
      </section>
      <p v-if="!table.days.length" class="empty">{{ t("report.emptyWeek") }}</p>
    </div>

    <!-- Desktop: one table, the same columns for every report -->
    <div class="table-scroll only-desktop">
      <table class="report-table" :class="{ 'report-table--priced': showMoney }">
        <colgroup>
          <col style="width: 100px" />
          <col style="width: 120px" />
          <col v-if="table.hasQty" style="width: 110px" />
          <col />
          <col />
          <template v-if="showMoney">
            <col style="width: 170px" />
            <col style="width: 120px" />
          </template>
        </colgroup>
        <thead>
          <tr>
            <th>{{ t("report.dayCol") }}</th>
            <th>{{ t("report.hoursCol") }}</th>
            <th v-if="table.hasQty">{{ t("report.qtyCol") }}</th>
            <th>{{ t("report.areaLabel") }}</th>
            <th>{{ t("report.phaseCol") }}</th>
            <template v-if="showMoney">
              <th class="num">{{ t("report.unitPriceCol") }}</th>
              <th class="num">{{ t("report.sumCol") }}</th>
            </template>
          </tr>
        </thead>
        <tbody>
          <template v-for="d in table.days" :key="d.day">
            <tr v-for="(r, i) in d.rows" :key="r.entry.id ?? i" :class="i === 0 ? 'row-day-alt' : ''">
              <td v-if="i === 0" :rowspan="d.rows.length" class="day-label">
                <span class="day-label__name">{{ t("report.days." + d.day) }}</span>
                <span class="day-label__date">{{ weekDates[d.day] }}</span>
              </td>
              <td>{{ r.hours || "–" }}</td>
              <td v-if="table.hasQty">{{ r.qty || "–" }}</td>
              <td>{{ r.objects || "–" }}</td>
              <td>{{ r.phase || "–" }}</td>
              <template v-if="showMoney">
                <td class="num muted-cell">{{ r.unitPrice || "–" }}</td>
                <td class="num">{{ r.amount !== null ? formatMoney(r.amount, locale) : "–" }}</td>
              </template>
            </tr>
          </template>
          <tr v-if="!table.days.length">
            <td :colspan="(showMoney ? 7 : 5) - (table.hasQty ? 0 : 1)" class="empty">{{ t("report.emptyWeek") }}</td>
          </tr>
        </tbody>
        <tfoot>
          <tr class="report-table__summary">
            <td class="day-label"><strong>{{ t("report.total") }}</strong></td>
            <td><strong>{{ table.hours ? formatHours(table.hours) : "–" }}</strong></td>
            <td v-if="table.hasQty">
              <strong v-if="table.m2">{{ formatQty(table.m2, locale) }} m²</strong>
            </td>
            <td></td>
            <td></td>
            <template v-if="showMoney">
              <td></td>
              <td class="num"><strong>{{ formatMoney(table.amount, locale) }}</strong></td>
            </template>
          </tr>
        </tfoot>
      </table>
    </div>
  </div>
</template>

<script setup>
import { computed } from "vue";
import { useI18n } from "vue-i18n";
import { formatHours, formatMoney, parseHours } from "../utils/format";
import { formatQty } from "../utils/pricing";
import { buildTable, reportHasPrices, DAYS } from "../utils/reportTable";

// The report's universal table (report view, firm review): the same columns for every
// report; à-hinta and Summa are added when the report is shown with prices.
const props = defineProps({
  report: { type: Object, required: true },
  // code -> "12 – Siivous"
  codeLabel: { type: Function, default: (c) => String(c) },
  // show the "Näytä hinnat" switch
  toggle: { type: Boolean, default: true },
});
const prices = defineModel("prices", { type: Boolean, default: true });
const { t, locale } = useI18n();

const table = computed(() => buildTable(props.report, { codeLabel: props.codeLabel, locale: locale.value }));
const canPrice = computed(() => reportHasPrices(props.report));
const showMoney = computed(() => prices.value && canPrice.value);
const dayHours = (d) => d.rows.reduce((a, r) => a + parseHours(r.entry.hours), 0);

const weekDates = computed(() => {
  const { week_number: week, year } = props.report;
  const jan4 = new Date(year, 0, 4);
  const monday = new Date(jan4);
  monday.setDate(jan4.getDate() - ((jan4.getDay() + 6) % 7) + (week - 1) * 7);
  const pad = (n) => String(n).padStart(2, "0");
  return Object.fromEntries(
    DAYS.map((d, i) => {
      const x = new Date(monday);
      x.setDate(monday.getDate() + i);
      return [d, `${pad(x.getDate())}.${pad(x.getMonth() + 1)}`];
    }),
  );
});

defineExpose({ table, showMoney, canPrice });
</script>
