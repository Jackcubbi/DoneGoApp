<template>
  <div class="stats">
    <div class="page-head">
      <div>
        <span class="eyebrow">{{ t("stats.eyebrow") }}</span>
        <h1>{{ t("stats.title") }}</h1>
        <p class="page-head__sub">{{ t("stats.descriptionShort") }}</p>
      </div>
    </div>

    <template v-if="loading">
      <div class="skeleton" style="height: 140px" />
      <div class="skeleton" style="height: 300px" />
    </template>

    <p v-else-if="loadError" class="card empty">{{ t("stats.loadError") }}</p>

    <template v-else>
      <!-- Totals -->
      <div class="overview" style="--tiles: 3; --hero: 2.4fr">
        <section class="hero">
          <!-- mobile: earnings is the headline -->
          <div class="only-mobile">
            <span class="hero__label">{{ t("stats.totalEarnings") }}</span>
            <div class="hero__value hero__value--money">
              {{ formatMoney(summary.total_earnings, locale) }}
            </div>
          </div>
          <!-- desktop: hours with earnings beside -->
          <div class="hero__head only-desktop">
            <div>
              <span class="hero__label">{{ t("stats.totalHours") }}</span>
              <div class="hero__value">
                <HoursValue :value="summary.total_hours" />
              </div>
            </div>
            <div class="hero__money">
              <span>{{ t("stats.totalEarnings") }}</span>
              <strong>{{ formatMoney(summary.total_earnings, locale) }}</strong>
            </div>
          </div>
        </section>
        <div class="tile">
          <span class="tile__label">{{ t("stats.totalArea") }}</span>
          <span class="tile__value">{{ formatNumber(summary.total_area) }}</span>
        </div>
        <div class="tile">
          <span class="tile__label">{{ t("stats.reports") }}</span>
          <span class="tile__value">{{ summary.report_count ?? 0 }}</span>
        </div>
        <div class="tile">
          <span class="tile__label">{{ t("stats.projects") }}</span>
          <span class="tile__value">{{ summary.project_count ?? 0 }}</span>
        </div>
      </div>

      <div class="mini-tiles only-mobile">
        <div class="mtile">
          <span>{{ t("stats.totalHours") }}</span>
          <strong><HoursValue :value="summary.total_hours" /></strong>
        </div>
        <div class="mtile">
          <span>{{ t("stats.totalArea") }}</span>
          <strong>{{ formatNumber(summary.total_area) }}</strong>
        </div>
        <div class="mtile">
          <span>{{ t("stats.reports") }}</span>
          <strong>{{ summary.report_count ?? 0 }}</strong>
        </div>
        <div class="mtile">
          <span>{{ t("stats.projects") }}</span>
          <strong>{{ summary.project_count ?? 0 }}</strong>
        </div>
      </div>

      <div class="stats-grid">
        <!-- Daily chart -->
        <section class="card chart-card">
          <div class="chart-card__head">
            <div>
              <h2>{{ metric === "hours" ? t("stats.dailyChart") : t("stats.dailyChartArea") }}</h2>
              <p class="chart-card__sub">{{ chartSubtitle }}</p>
            </div>
            <div class="chart-card__controls">
              <div class="presets only-desktop" role="tablist">
                <button
                  v-for="p in PRESETS"
                  :key="p"
                  type="button"
                  role="tab"
                  :class="{ 'is-active': preset === p }"
                  :aria-selected="preset === p"
                  @click="preset = p"
                >
                  {{ t("stats.presets." + p) }}
                </button>
              </div>
              <div class="seg chart-card__metric" role="tablist">
                <button
                  v-for="m in METRICS"
                  :key="m"
                  type="button"
                  role="tab"
                  :class="{ 'is-active': metric === m }"
                  :aria-selected="metric === m"
                  @click="metric = m"
                >
                  {{ m === "hours" ? t("units.h") : "m²" }}
                </button>
              </div>
            </div>
          </div>

          <div class="presets only-mobile" role="tablist">
            <button
              v-for="p in PRESETS"
              :key="p"
              type="button"
              role="tab"
              :class="{ 'is-active': preset === p }"
              :aria-selected="preset === p"
              @click="preset = p"
            >
              {{ t("stats.presets." + p) }}
            </button>
          </div>

          <div class="chart-card__chart">
            <Bar v-if="series.length" :data="chartData" :options="chartOptions" />
            <p v-else class="empty">{{ t("stats.noReports") }}</p>
          </div>
        </section>

        <div class="stats-side">
          <!-- Reports by project -->
          <section class="card">
            <h2 class="card-title">{{ t("stats.reportsByProject") }}</h2>
            <div v-if="projectBars.length" class="hbars">
              <div v-for="b in projectBars" :key="b.label" class="hbar">
                <div class="hbar__top">
                  <span>{{ b.label }}</span>
                  <strong>{{ b.value }}</strong>
                </div>
                <div class="hbar__track">
                  <div class="hbar__fill" :style="{ width: b.pct + '%' }" />
                </div>
              </div>
            </div>
            <p v-else class="text-muted">{{ t("stats.noProjectData") }}</p>
          </section>

          <!-- Hours by work code -->
          <section class="card">
            <h2 class="card-title">{{ t("stats.byWorkCode") }}</h2>
            <div v-if="workcodeBars.length" class="hbars">
              <div v-for="b in workcodeBars" :key="b.label" class="hbar">
                <div class="hbar__top">
                  <span>{{ b.label }}</span>
                  <strong>{{ formatHours(b.value) }}</strong>
                </div>
                <div class="hbar__track">
                  <div class="hbar__fill hbar__fill--ink" :style="{ width: b.pct + '%' }" />
                </div>
              </div>
            </div>
            <p v-else class="text-muted">{{ t("stats.noWorkCodeData") }}</p>
          </section>
        </div>
      </div>
    </template>
  </div>
</template>

<script setup>
import HoursValue from "../components/HoursValue.vue";
import { computed, onMounted, ref } from "vue";
import { useI18n } from "vue-i18n";
import { Bar } from "vue-chartjs";
import {
  Chart as ChartJS,
  BarElement,
  CategoryScale,
  LinearScale,
  Tooltip,
} from "chart.js";
import api from "../api";
import { useProjectsStore } from "../stores/projects";
import { useReportsStore } from "../stores/reports";
import { formatHours, formatMoney, formatNumber, isoWeek } from "../utils/format";

ChartJS.register(BarElement, CategoryScale, LinearScale, Tooltip);

const PRESETS = ["d14", "d28", "d30", "y1", "all"];
const METRICS = ["hours", "area"];
const DAYS = { d14: 14, d28: 28, d30: 30 };
const COLORS = { full: "#00c793", light: "#9be6cd", zero: "#e3e8ee" };

const { t, locale } = useI18n();
const projectsStore = useProjectsStore();
const reportsStore = useReportsStore();

const loading = ref(true);
const loadError = ref(false);
const summary = ref({});
const byDay = ref([]);
const byWorkcode = ref([]);
const preset = ref("d30");
const metric = ref("hours");

const unit = computed(() => (metric.value === "hours" ? t("units.h") : "m²"));

// ── Date helpers (local dates as YYYY-MM-DD) ─────────────────
const pad = (n) => String(n).padStart(2, "0");
const ymd = (d) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
const parse = (s) => new Date(s + "T12:00:00");

const dayMap = computed(() => {
  const m = new Map();
  for (const d of byDay.value) m.set(d.label, d);
  return m;
});

// Last day on the axis: today, or a later day already reported this week
const endDate = computed(() => {
  const last = byDay.value.at(-1)?.label;
  const today = new Date();
  return last && parse(last) > today ? parse(last) : today;
});

// Continuous series for the chosen preset (missing days/weeks/months = 0)
const series = computed(() => {
  if (!byDay.value.length) return [];
  const key = metric.value;
  const end = endDate.value;

  if (DAYS[preset.value]) {
    const out = [];
    for (let i = DAYS[preset.value] - 1; i >= 0; i--) {
      const d = new Date(end);
      d.setDate(d.getDate() - i);
      const row = dayMap.value.get(ymd(d));
      out.push({ label: `${d.getDate()}.${d.getMonth() + 1}.`, value: row?.[key] ?? 0 });
    }
    return out;
  }

  if (preset.value === "y1") {
    const weeks = new Map();
    for (let i = 51; i >= 0; i--) {
      const d = new Date(end);
      d.setDate(d.getDate() - i * 7);
      const { week, year } = isoWeek(d);
      weeks.set(`${year}-${week}`, { label: `${t("dashboard.weekShort").toLowerCase()} ${week}`, value: 0 });
    }
    for (const row of byDay.value) {
      const { week, year } = isoWeek(parse(row.label));
      const w = weeks.get(`${year}-${week}`);
      if (w) w.value += row[key];
    }
    return [...weeks.values()];
  }

  // all: by month from the first report
  const first = parse(byDay.value[0].label);
  const months = new Map();
  const cur = new Date(first.getFullYear(), first.getMonth(), 1);
  while (cur <= end) {
    months.set(`${cur.getFullYear()}-${cur.getMonth()}`, {
      label: `${pad(cur.getMonth() + 1)}/${String(cur.getFullYear()).slice(2)}`,
      value: 0,
    });
    cur.setMonth(cur.getMonth() + 1);
  }
  for (const row of byDay.value) {
    const d = parse(row.label);
    const m = months.get(`${d.getFullYear()}-${d.getMonth()}`);
    if (m) m.value += row[key];
  }
  return [...months.values()];
});

const round = (n) => Math.round(n * 100) / 100;
const total = computed(() => round(series.value.reduce((a, s) => a + s.value, 0)));
const peak = computed(() => round(Math.max(0, ...series.value.map((s) => s.value))));

const chartSubtitle = computed(() => {
  const n = series.value.length;
  const period =
    preset.value === "y1"
      ? t("stats.periodWeeks", n)
      : preset.value === "all"
        ? t("stats.periodMonths", n)
        : t("stats.periodDays", n);
  return t("stats.chartSubtitle", {
    total: formatNumber(total.value),
    unit: unit.value,
    period,
    peak: formatNumber(peak.value),
  });
});

const chartData = computed(() => ({
  labels: series.value.map((s) => s.label),
  datasets: [
    {
      data: series.value.map((s) => round(s.value)),
      backgroundColor: series.value.map((s) =>
        s.value === 0 ? COLORS.zero : s.value < peak.value / 2 ? COLORS.light : COLORS.full,
      ),
      borderRadius: 4,
      borderSkipped: false,
      minBarLength: 4,
      maxBarThickness: 14,
      categoryPercentage: 0.8,
      barPercentage: 0.9,
    },
  ],
}));

const chartOptions = computed(() => ({
  responsive: true,
  maintainAspectRatio: false,
  animation: { duration: 250 },
  plugins: {
    legend: { display: false },
    tooltip: {
      displayColors: false,
      callbacks: { label: (ctx) => ` ${ctx.parsed.y} ${unit.value}` },
    },
  },
  scales: {
    y: {
      beginAtZero: true,
      position: "right",
      border: { display: false },
      ticks: {
        color: "#6b7682",
        maxTicksLimit: 3,
        font: { size: 11 },
        callback: (v) => (v === 0 ? "" : `${v} ${unit.value}`),
      },
      grid: { color: "#e2e7ed", drawTicks: false },
    },
    x: {
      border: { display: false },
      grid: { display: false },
      ticks: {
        color: "#6b7682",
        font: { size: 11 },
        maxRotation: 0,
        autoSkip: true,
        maxTicksLimit: 6,
      },
    },
  },
}));

// ── Side cards ───────────────────────────────────────────────
function bars(items) {
  const max = Math.max(1, ...items.map((i) => i.value));
  return items.map((i) => ({ ...i, pct: Math.max(2, (i.value / max) * 100) }));
}

const projectBars = computed(() =>
  bars(
    projectsStore.projects
      .map((p) => ({
        label: p.name,
        value: reportsStore.reports.filter((r) => r.project_id === p.id).length,
      }))
      .filter((b) => b.value > 0)
      .sort((a, b) => b.value - a.value),
  ),
);

const workcodeBars = computed(() =>
  bars(
    byWorkcode.value
      .map((w) => ({ label: w.label, value: w.hours }))
      .filter((b) => b.value > 0)
      .sort((a, b) => b.value - a.value),
  ),
);

onMounted(async () => {
  try {
    const [s, d, wc] = await Promise.all([
      api.get("/stats/summary"),
      api.get("/stats/by-day"),
      api.get("/stats/by-workcode"),
      projectsStore.fetchProjects(),
      reportsStore.fetchReports(),
    ]);
    summary.value = s.data;
    byDay.value = d.data;
    byWorkcode.value = wc.data;
  } catch {
    loadError.value = true;
  } finally {
    loading.value = false;
  }
});
</script>
