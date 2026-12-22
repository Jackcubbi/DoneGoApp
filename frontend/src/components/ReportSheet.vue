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

    <!-- Mobile: days with work -->
    <div class="rdays only-mobile">
      <section v-for="day in filledDays" :key="day" class="rday rday--open">
        <header class="rday__head">
          <div class="rday__name">
            <strong>{{ t("report.days." + day) }}</strong>
            <span>{{ weekDates[day] }}</span>
          </div>
          <span v-if="dayHours(day)" class="rday__total">{{ dayHours(day) }}</span>
        </header>
        <div v-for="(entry, i) in grouped[day].filter((e) => !isBlank(e))" :key="entry.id ?? i" class="rline">
          <div class="rline__nums">
            <strong>{{ entry.hours ? formatHours(entry.hours) : "–" }}</strong>
            <span v-if="entry.item_name">{{ entryQtyLabel(entry, locale) }}</span>
            <span v-else-if="entry.area">{{ fmt(num(entry.area)) }} m²</span>
          </div>
          <div class="rline__text">
            <span v-if="entry.item_name" class="rline__item">{{ entryItemLabel(entry, locale) }}</span>
            <span v-else-if="entry.work_code" class="rline__code">{{ codeLabel(entry.work_code) }}</span>
            <span v-if="!entry.item_name && entry.description" class="rline__item">{{ entry.description }}</span>
            <span v-if="entry.objects">{{ entry.objects }}</span>
          </div>
          <span v-if="showMoney && entry.amount !== null" class="rline__money">
            {{ formatMoney(entry.amount, locale) }}
          </span>
        </div>
      </section>
      <p v-if="!filledDays.length" class="empty">{{ t("report.emptyWeek") }}</p>
    </div>

    <!-- Desktop: table -->
    <div class="table-scroll only-desktop">
      <table class="report-table">
        <thead>
          <tr>
            <th>{{ t("report.dayCol") }}</th>
            <th>{{ t("report.hoursCol") }}</th>
            <th>{{ hasItems ? t("prices.report.qty") : t("report.areaCol") }}</th>
            <th>{{ t("report.areaLabel") }}</th>
            <th>{{ hasItems ? t("prices.report.itemOrPhase") : t("report.workPhase") }}</th>
            <th v-if="showMoney" class="num">€</th>
          </tr>
        </thead>
        <tbody>
          <template v-for="day in filledDays" :key="day">
            <tr v-for="(entry, i) in grouped[day].filter((e) => !isBlank(e))" :key="entry.id ?? i">
              <td v-if="i === 0" :rowspan="grouped[day].filter((e) => !isBlank(e)).length" class="day-label">
                <span class="day-label__name">{{ t("report.days." + day) }}</span>
                <span class="day-label__date">{{ weekDates[day] }}</span>
              </td>
              <td>{{ entry.hours ? formatHours(entry.hours) : "–" }}</td>
              <td>
                {{ entry.item_name ? entryQtyLabel(entry, locale) || "–" : entry.area ? fmt(num(entry.area)) + (hasItems ? " m²" : "") : "–" }}
              </td>
              <td>{{ entry.objects || "–" }}</td>
              <td>{{ entry.item_name ? entryItemLabel(entry, locale) : entry.work_code ? codeLabel(entry.work_code) : entry.description || "–" }}</td>
              <td v-if="showMoney" class="num">
                {{ entry.amount !== null ? formatMoney(entry.amount, locale) : "–" }}
              </td>
            </tr>
          </template>
        </tbody>
      </table>
    </div>
  </div>
</template>

<script setup>
import { computed } from "vue";
import HoursValue from "./HoursValue.vue";
import { formatHours, formatMoney, parseHours } from "../utils/format";
import { entryItemLabel, entryQtyLabel } from "../utils/pricing";
import { useI18n } from "vue-i18n";

// Read-only week for firm review: entries plus the author's work-code names.
const props = defineProps({ report: { type: Object, required: true } });
const { t, locale } = useI18n();
const DAYS = ["Ma", "Ti", "Ke", "To", "Pe", "La", "Su"];

const num = (v) => {
  const n = parseFloat(String(v ?? "").replace(",", "."));
  return isNaN(n) ? 0 : n;
};
const fmt = (n) => (Math.round((n || 0) * 100) / 100).toLocaleString("fi-FI");
const isBlank = (e) => !e.hours && !e.area && !e.objects && !e.description && !e.work_code && !e.item_name;
// Price-list rows; a main contractor gets no amounts (report.amount is null)
const hasItems = computed(() => (props.report.entries || []).some((e) => e.item_name));
const showMoney = computed(() => props.report.amount !== null && props.report.amount !== undefined && hasItems.value);

const grouped = computed(() => {
  const map = Object.fromEntries(DAYS.map((d) => [d, []]));
  (props.report.entries || []).forEach((e) => map[e.day]?.push(e));
  return map;
});
const filledDays = computed(() => DAYS.filter((d) => grouped.value[d].some((e) => !isBlank(e))));
const dayHours = (day) => {
  const sum = grouped.value[day].reduce((a, e) => a + parseHours(e.hours), 0);
  return sum ? formatHours(sum) : "";
};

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

const codeLabel = (code) => {
  if (!code) return "–";
  const name = props.report.work_codes?.[String(code)];
  return name ? `${code} – ${name}` : String(code);
};
</script>
