<template>
  <div class="stats-page">
    <div class="stats-page__header">
      <h1>{{ t("stats.title") }}</h1>
      <p class="text-muted">
        {{ t("stats.description") }}
      </p>
    </div>

    <div v-if="loading" class="loading">{{ t("stats.loading") }}</div>

    <template v-else>
      <!-- Summary cards -->
      <div class="dashboard__stats project-stats" style="margin-bottom: 2rem">
        <div class="stat-card">
          <span class="stat-card__label">{{ t("stats.totalHours") }}</span>
          <span class="stat-card__value">{{ summary.total_hours ?? 0 }}</span>
        </div>
        <div class="stat-card">
          <span class="stat-card__label">{{ t("stats.totalArea") }}</span>
          <span class="stat-card__value">{{ summary.total_area ?? 0 }}</span>
        </div>
        <div class="stat-card">
          <span class="stat-card__label">{{ t("stats.reports") }}</span>
          <span class="stat-card__value">{{ summary.report_count ?? 0 }}</span>
        </div>
        <div class="stat-card">
          <span class="stat-card__label">{{ t("stats.projects") }}</span>
          <span class="stat-card__value">{{ summary.project_count ?? 0 }}</span>
        </div>
        <div v-if="summary.total_earnings > 0" class="stat-card">
          <span class="stat-card__label">{{ t("stats.totalEarnings") }}</span>
          <span class="stat-card__value">{{ summary.total_earnings }} €</span>
        </div>
      </div>

      <!-- Hours by week -->
      <div class="stats-card">
        <div class="stats-card__header">
          <h2 class="stats-card__title">{{ t("stats.dailyChart") }}</h2>
          <div class="week-filters" v-if="byDay.length">
            <!-- Mode toggle -->
            <div class="btn-group">
              <button
                :class="['btn--xs', { active: filterMode === 'preset' }]"
                @click="filterMode = 'preset'"
              >
                {{ t("stats.preset") }}
              </button>
              <button
                :class="['btn--xs', { active: filterMode === 'range' }]"
                @click="filterMode = 'range'"
              >
                {{ t("stats.range") }}
              </button>
            </div>

            <!-- Preset controls -->
            <template v-if="filterMode === 'preset'">
              <select v-model="dayYear" class="filter-select">
                <option :value="null">{{ t("stats.allYears") }}</option>
                <option v-for="y in availableYears" :key="y" :value="y">
                  {{ y }}
                </option>
              </select>
              <div class="btn-group">
                <button
                  v-for="opt in LIMIT_OPTIONS"
                  :key="opt.value"
                  :class="['btn--xs', { active: dayLimit === opt.value }]"
                  @click="dayLimit = opt.value"
                >
                  {{ opt.label }}
                </button>
              </div>
            </template>

            <!-- Range controls -->
            <div v-else class="range-inputs">
              <input
                type="date"
                v-model="rangeFrom"
                class="filter-input-week"
              />
              <span class="range-sep">–</span>
              <input type="date" v-model="rangeTo" class="filter-input-week" />
            </div>

            <!-- Metric toggle (always visible) -->
            <div class="btn-group">
              <button
                :class="['btn--xs', { active: dayMetric === 'hours' }]"
                @click="dayMetric = 'hours'"
              >
                {{ t("stats.hours") }}
              </button>
              <button
                :class="['btn--xs', { active: dayMetric === 'area' }]"
                @click="dayMetric = 'area'"
              >
                {{ t("stats.area") }}
              </button>
            </div>
          </div>
        </div>
        <div v-if="processedDayData.length" class="stats-card__chart">
          <Line :data="dayChartData" :options="lineOptions" />
        </div>
        <p v-else class="text-muted">{{ t("stats.noReports") }}</p>
      </div>

      <div class="stats-charts-row">
        <!-- Hours by project -->
        <div class="stats-card" v-if="byProject.length">
          <h2 class="stats-card__title">{{ t("stats.byProject") }}</h2>
          <div class="stats-card__chart stats-card__chart--doughnut">
            <Doughnut :data="projectChartData" :options="doughnutOptions" />
          </div>
        </div>
        <div class="stats-card stats-card--empty" v-else>
          <h2 class="stats-card__title">{{ t("stats.byProject") }}</h2>
          <p class="text-muted">{{ t("stats.noProjectData") }}</p>
        </div>

        <!-- Hours by work code -->
        <div class="stats-card" v-if="byWorkcode.length">
          <h2 class="stats-card__title">{{ t("stats.byWorkCode") }}</h2>
          <div class="stats-card__chart stats-card__chart--doughnut">
            <Doughnut :data="workcodeChartData" :options="doughnutOptions" />
          </div>
        </div>
        <div class="stats-card stats-card--empty" v-else>
          <h2 class="stats-card__title">{{ t("stats.byWorkCode") }}</h2>
          <p class="text-muted">{{ t("stats.noWorkCodeData") }}</p>
        </div>
      </div>

      <!-- Status breakdown -->
      <div class="stats-card">
        <h2 class="stats-card__title">{{ t("stats.reportStatus") }}</h2>
        <div class="stats-status-row">
          <div class="stats-status-item">
            <span class="badge badge--draft">{{ t("status.draft") }}</span>
            <span class="stats-status-item__count">{{
              summary.status_counts?.draft ?? 0
            }}</span>
          </div>
          <div class="stats-status-item">
            <span class="badge badge--saved">{{ t("status.saved") }}</span>
            <span class="stats-status-item__count">{{
              summary.status_counts?.saved ?? 0
            }}</span>
          </div>
          <div class="stats-status-item">
            <span class="badge badge--sent">{{ t("status.sent") }}</span>
            <span class="stats-status-item__count">{{
              summary.status_counts?.sent ?? 0
            }}</span>
          </div>
        </div>
      </div>
    </template>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted } from "vue";
import { useI18n } from "vue-i18n";
import { Line, Doughnut } from "vue-chartjs";
import {
  Chart as ChartJS,
  Title,
  Tooltip,
  Legend,
  LineElement,
  PointElement,
  CategoryScale,
  LinearScale,
  ArcElement,
  Filler,
} from "chart.js";
import api from "../api";

ChartJS.register(
  Title,
  Tooltip,
  Legend,
  LineElement,
  PointElement,
  CategoryScale,
  LinearScale,
  ArcElement,
  Filler,
);

const { t } = useI18n();
const loading = ref(true);
const summary = ref({});
const byDay = ref([]);
const byProject = ref([]);
const byWorkcode = ref([]);

// --- Daily chart filters ---
const filterMode = ref("preset"); // 'preset' | 'range'
const dayYear = ref(null);
const dayLimit = ref(30); // default = 1 kk (30 days)
const dayMetric = ref("hours");
const rangeFrom = ref("");
const rangeTo = ref("");

// Seed range inputs with full data span when switching to Aikaväli
watch(filterMode, (mode) => {
  if (mode === "range" && byDay.value.length) {
    rangeFrom.value = byDay.value[0].label;
    rangeTo.value = byDay.value[byDay.value.length - 1].label;
  }
});

const LIMIT_OPTIONS = [
  { label: "2 vk", value: 14 },
  { label: "4 vk", value: 28 },
  { label: "1 kk", value: 30 },
  { label: "1 v", value: 365 },
  { label: "Kaikki", value: 0 },
];

const availableYears = computed(() =>
  [...new Set(byDay.value.map((d) => d.label.slice(0, 4)))].sort(
    (a, b) => b - a,
  ),
);

const filteredByDay = computed(() => {
  if (filterMode.value === "range") {
    const from = rangeFrom.value;
    const to = rangeTo.value;
    return byDay.value.filter(
      (d) => (!from || d.label >= from) && (!to || d.label <= to),
    );
  }
  let data = byDay.value;
  if (dayYear.value !== null) {
    data = data.filter((d) => d.label.startsWith(String(dayYear.value)));
  }
  return dayLimit.value > 0 ? data.slice(-dayLimit.value) : data;
});

// Convert "YYYY-MM-DD" -> ISO week label "YYYY-VNN"
function dateToIsoWeek(dateStr) {
  const d = new Date(dateStr + "T12:00:00");
  const tmp = new Date(d);
  tmp.setDate(tmp.getDate() + 3 - ((tmp.getDay() + 6) % 7));
  const week1 = new Date(tmp.getFullYear(), 0, 4);
  const weekNum =
    1 +
    Math.round(((tmp - week1) / 86400000 - 3 + ((week1.getDay() + 6) % 7)) / 7);
  return `${tmp.getFullYear()}-V${String(weekNum).padStart(2, "0")}`;
}

// "YYYY-MM-DD" -> short Finnish display label
function dayLabel(dateStr, limit) {
  const [, mm, dd] = dateStr.split("-");
  if (limit <= 14) {
    // 2 vk: "Ma 23.3", include weekday name
    const names = ["Su", "Ma", "Ti", "Ke", "To", "Pe", "La"];
    const name = names[new Date(dateStr + "T12:00:00").getDay()];
    return `${name} ${parseInt(dd)}.${parseInt(mm)}`;
  }
  return `${parseInt(dd)}.${parseInt(mm)}.`;
}

const processedDayData = computed(() => {
  const raw = filteredByDay.value;

  // Range mode -> raw days, short label
  if (filterMode.value === "range") {
    return raw.map((d) => ({ ...d, label: dayLabel(d.label, 0) }));
  }

  // Kaikki -> aggregate by year
  if (dayLimit.value === 0) {
    const map = {};
    raw.forEach((d) => {
      const year = d.label.slice(0, 4);
      if (!map[year]) map[year] = { label: year, hours: 0, area: 0 };
      map[year].hours += d.hours;
      map[year].area += d.area;
    });
    return Object.values(map).map((v) => ({
      ...v,
      hours: Math.round(v.hours * 100) / 100,
      area: Math.round(v.area * 100) / 100,
    }));
  }

  // 1 v -> aggregate by ISO week
  if (dayLimit.value === 365) {
    const map = {};
    raw.forEach((d) => {
      const wk = dateToIsoWeek(d.label);
      if (!map[wk])
        map[wk] = { label: wk.replace(/^\d{4}-/, ""), hours: 0, area: 0 };
      map[wk].hours += d.hours;
      map[wk].area += d.area;
    });
    return Object.values(map).map((v) => ({
      ...v,
      hours: Math.round(v.hours * 100) / 100,
      area: Math.round(v.area * 100) / 100,
    }));
  }

  // 2 vk / 4 vk / 1 kk -> raw days with short Finnish labels
  return raw.map((d) => ({ ...d, label: dayLabel(d.label, dayLimit.value) }));
});

// --- Chart configs ---
const PALETTE = [
  "#00c793",
  "#3b82f6",
  "#f59e0b",
  "#ef4444",
  "#a855f7",
  "#22c55e",
  "#0ea5e9",
  "#f97316",
  "#ec4899",
  "#14b8a6",
  "#8b5cf6",
  "#84cc16",
];

const METRIC_CONFIG = computed(() => ({
  hours: {
    label: `${t("stats.totalHours")} (h)`,
    color: "#00c793",
    bg: "rgba(0, 199, 147, 0.15)",
  },
  area: {
    label: `${t("stats.totalArea")} (m/m²)`,
    color: "#3b82f6",
    bg: "rgba(59, 130, 246, 0.15)",
  },
}));

const dayChartData = computed(() => {
  const cfg = METRIC_CONFIG.value[dayMetric.value];
  return {
    labels: processedDayData.value.map((d) => d.label),
    datasets: [
      {
        label: cfg.label,
        data: processedDayData.value.map((d) => d[dayMetric.value]),
        borderColor: cfg.color,
        backgroundColor: cfg.bg,
        borderWidth: 2.5,
        pointBackgroundColor: cfg.color,
        pointBorderColor: "#fff",
        pointBorderWidth: 2,
        pointRadius: 4,
        pointHoverRadius: 7,
        tension: 0.35,
        fill: true,
      },
    ],
  };
});

const projectChartData = computed(() => ({
  labels: byProject.value.map((d) => d.label),
  datasets: [
    {
      data: byProject.value.map((d) => d.hours),
      backgroundColor: PALETTE.slice(0, byProject.value.length),
      borderWidth: 0,
    },
  ],
}));

const workcodeChartData = computed(() => ({
  labels: byWorkcode.value.map((d) => d.label),
  datasets: [
    {
      data: byWorkcode.value.map((d) => d.hours),
      backgroundColor: PALETTE.slice(0, byWorkcode.value.length),
      borderWidth: 0,
    },
  ],
}));

const lineOptions = {
  responsive: true,
  maintainAspectRatio: false,
  interaction: { mode: "index", intersect: false },
  plugins: {
    legend: { display: false },
    tooltip: {
      callbacks: {
        label: (ctx) =>
          dayMetric.value === "hours"
            ? ` ${ctx.parsed.y} h`
            : ` ${ctx.parsed.y} m²`,
      },
    },
  },
  scales: {
    y: {
      beginAtZero: true,
      ticks: { color: "#495057" },
      grid: { color: "#dfe7ef" },
    },
    x: {
      ticks: {
        color: "#495057",
        maxRotation: 45,
        autoSkip: true,
        maxTicksLimit: 20,
      },
      grid: { display: false },
    },
  },
};

const doughnutOptions = {
  responsive: true,
  maintainAspectRatio: false,
  plugins: {
    legend: {
      position: "bottom",
      labels: { color: "#495057", font: { size: 12 }, padding: 12 },
    },
    tooltip: {
      callbacks: {
        label: (ctx) => ` ${ctx.label}: ${ctx.parsed} h`,
      },
    },
  },
};

onMounted(async () => {
  const [s, d, p, wc] = await Promise.all([
    api.get("/stats/summary"),
    api.get("/stats/by-day"),
    api.get("/stats/by-project"),
    api.get("/stats/by-workcode"),
  ]);
  summary.value = s.data;
  byDay.value = d.data;
  byProject.value = p.data;
  byWorkcode.value = wc.data;
  loading.value = false;
});
</script>
