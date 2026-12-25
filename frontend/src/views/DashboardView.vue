<template>
  <div class="dash">
    <!-- Mobile header -->
    <header class="dash-top only-mobile">
      <RouterLink to="/dashboard" class="brand" aria-label="DoneGo App">
        <AppLogo :height="44" />
      </RouterLink>
      <div class="dash-top__end">
        <LangSwitch />
        <button
          type="button"
          class="dash-top__me"
          :aria-label="t('nav.profile')"
          @click="ui.open('profile')"
        >
          <UserAvatar />
        </button>
      </div>
    </header>

    <div class="page-head">
      <div>
        <span class="eyebrow">{{ greeting }}</span>
        <h1>{{ t("dashboard.title") }}</h1>
      </div>
      <div class="page-head__actions only-desktop">
        <RouterLink to="/projects/new" class="btn btn--outline">
          <PlusIcon :size="16" /> {{ t("dashboard.newProject") }}
        </RouterLink>
        <button type="button" class="btn btn--primary" @click="newReport">
          <PlusIcon :size="16" /> {{ t("dashboard.newReport") }}
        </button>
      </div>
    </div>

    <div v-if="pendingFirm" class="announce announce--info firm-prompt">
      <ClockIcon :size="20" />
      <span class="firm-prompt__text">
        <strong>{{ t("firm.search.pendingTitle") }}</strong>
        {{ t("firm.search.pendingText", { firm: pendingFirm.name }) }}
      </span>
    </div>

    <div v-if="showFirmPrompt" class="announce announce--info firm-prompt">
      <BriefcaseIcon :size="20" />
      <span class="firm-prompt__text">
        <strong>{{ t("firm.prompt.title") }}</strong>
        {{ t("firm.prompt.text") }}
      </span>
      <span class="firm-prompt__actions">
        <RouterLink to="/settings#firms" class="btn btn--primary btn--sm">{{ t("firm.prompt.button") }}</RouterLink>
        <button type="button" class="btn btn--outline btn--sm" @click="dismissFirmPrompt">{{ t("firm.prompt.dismiss") }}</button>
      </span>
    </div>

    <template v-if="loading">
      <div class="skeleton" style="height: 220px" />
      <div class="skeleton" />
    </template>

    <div v-else-if="projects.length === 0" class="card empty">
      <ClipboardListIcon :size="44" :stroke-width="1.3" />
      <p><strong>{{ t("dashboard.noProjects") }}</strong></p>
      <p>{{ t("dashboard.noProjectsHint") }}</p>
      <RouterLink to="/projects/new" class="btn btn--primary">
        <PlusIcon :size="16" /> {{ t("dashboard.newProject") }}
      </RouterLink>
    </div>

    <template v-else>
      <!-- Totals -->
      <div class="overview" style="--tiles: 2">
        <section class="hero">
          <div>
            <span class="hero__label">{{ t("dashboard.totalHours") }}</span>
            <div class="hero__value">
              <HoursValue :value="sum.hours" />
            </div>
          </div>
          <div v-if="showEarnings" class="hero__money">
            <span>{{ t("dashboard.earnings") }}</span>
            <strong>{{ formatMoney(sum.earnings, locale) }}</strong>
          </div>
          <div class="hero__tiles">
            <div class="hero__tile">
              <span>{{ t("dashboard.totalArea") }}</span>
              <strong>{{ formatNumber(sum.area) }}</strong>
            </div>
            <div class="hero__tile">
              <span>{{ t("dashboard.reports") }}</span>
              <strong>{{ reports.length }}</strong>
            </div>
          </div>
        </section>
        <div class="tile">
          <span class="tile__label">{{ t("dashboard.totalArea") }}</span>
          <span class="tile__value">{{ formatNumber(sum.area) }}</span>
        </div>
        <div class="tile">
          <span class="tile__label">{{ t("dashboard.reports") }}</span>
          <span class="tile__value">{{ reports.length }}</span>
        </div>
      </div>

      <TimerCard />

      <div class="dash-actions only-mobile">
        <button type="button" class="btn btn--primary btn--lg" @click="newReport">
          <PlusIcon :size="18" /> {{ t("dashboard.newReport") }}
        </button>
        <RouterLink to="/projects/new" class="btn btn--outline btn--lg">
          <PlusIcon :size="18" /> {{ t("dashboard.newProject") }}
        </RouterLink>
      </div>

      <!-- Projects -->
      <div class="section-head">
        <h2>{{ t("dashboard.projects") }}</h2>
        <span class="section-head__meta">
          {{ t("dashboard.projectCount", projects.length) }}
        </span>
      </div>

      <!-- mobile: list -->
      <div class="list-card only-mobile">
        <RouterLink
          v-for="(p, i) in projects"
          :key="p.id"
          :to="`/projects/${p.id}`"
          class="row"
        >
          <span class="avatar" :class="{ 'avatar--grey': i % 2 }">
            {{ initials(p.name) }}
          </span>
          <span class="row__body">
            <span class="row__title">{{ p.name }}</span>
            <span v-if="p.org" class="firm-tag">{{ p.org.name }}</span>
            <span v-if="p.project_code" class="row__code">#{{ p.project_code }}</span>
            <span v-if="placeLine(p)" class="row__sub">{{ placeLine(p) }}</span>
          </span>
          <span class="row__end">
            <span class="count-chip">
              {{ t("dashboard.reportsShort", { n: reportCountFor(p.id) }) }}
            </span>
            <ChevronRightIcon :size="18" />
          </span>
        </RouterLink>
      </div>

      <!-- desktop: cards -->
      <div class="project-grid only-desktop">
        <RouterLink
          v-for="(p, i) in projects"
          :key="p.id"
          :to="`/projects/${p.id}`"
          class="project-tile"
        >
          <div class="project-tile__head">
            <span class="avatar avatar--sm" :class="{ 'avatar--grey': i % 2 }">
              {{ initials(p.name) }}
            </span>
            <span>
              <strong>{{ p.name }}</strong>
              <small v-if="p.project_code">#{{ p.project_code }}</small>
            </span>
          </div>
          <div class="project-tile__lines">
            <span v-if="p.org" class="firm-tag">{{ p.org.name }}</span>
            <span v-if="p.address">{{ p.address }}</span>
            <span v-if="p.general_company">{{ p.general_company }}</span>
          </div>
          <div class="project-tile__foot">
            <span class="count-chip">
              {{ t("dashboard.reportCount", reportCountFor(p.id)) }}
            </span>
            <ChevronRightIcon :size="18" />
          </div>
        </RouterLink>
      </div>

      <!-- Latest reports -->
      <template v-if="reports.length">
        <div class="section-head">
          <h2>{{ t("dashboard.recentReports") }}</h2>
          <button
            v-if="reports.length > RECENT"
            type="button"
            class="section-head__link"
            @click="showAll = !showAll"
          >
            {{
              showAll
                ? t("dashboard.showLess")
                : t("dashboard.showAll", { n: reports.length })
            }}
          </button>
        </div>

        <div class="only-mobile">
          <RouterLink
            v-for="r in visibleReports"
            :key="r.id"
            :to="`/reports/${r.id}/view`"
            class="float-card"
          >
            <span class="vk">
              <span>{{ t("dashboard.weekShort") }}</span>
              <strong>{{ r.week_number }}</strong>
            </span>
            <span class="row__body">
              <span class="row__title">{{ projectName(r.project_id) }}</span>
              <span class="row__sub">
                {{ t("dashboard.entries", r.entries.length) }}
              </span>
            </span>
            <span class="float-card__end">
              <span>{{ formatDate(r.created_at, locale) }}</span>
              <span v-if="r.review_status" class="rchip" :class="`rchip--${r.review_status}`">
                {{ t(`review.status.${r.review_status}`) }}
              </span>
              <span v-else class="status" :class="`status--${r.status}`">
                {{ statusLabel(r.status) }}
              </span>
            </span>
          </RouterLink>
        </div>

        <table class="dtable only-desktop">
          <thead>
            <tr>
              <th>{{ t("dashboard.colWeek") }}</th>
              <th>{{ t("dashboard.colProject") }}</th>
              <th>{{ t("dashboard.colEntries") }}</th>
              <th>{{ t("dashboard.colDate") }}</th>
              <th>{{ t("dashboard.colStatus") }}</th>
            </tr>
          </thead>
          <tbody>
            <tr
              v-for="r in visibleReports"
              :key="r.id"
              tabindex="0"
              @click="openReport(r.id)"
              @keydown.enter="openReport(r.id)"
            >
              <td class="strong">
                {{ t("dashboard.weekLong", { week: r.week_number, year: r.year }) }}
              </td>
              <td class="strong">{{ projectName(r.project_id) }}</td>
              <td>{{ r.entries.length }}</td>
              <td class="muted">{{ formatDate(r.created_at, locale) }}</td>
              <td>
                <span v-if="r.review_status" class="rchip" :class="`rchip--${r.review_status}`">
                  {{ t(`review.status.${r.review_status}`) }}
                </span>
                <span v-else class="status" :class="`status--${r.status}`">
                  {{ statusLabel(r.status) }}
                </span>
              </td>
            </tr>
          </tbody>
        </table>
      </template>
    </template>
  </div>
</template>

<script setup>
import HoursValue from "../components/HoursValue.vue";
import TimerCard from "../components/TimerCard.vue";
import { computed, onMounted, ref } from "vue";
import { useI18n } from "vue-i18n";
import { useRouter } from "vue-router";
import {
  PlusIcon,
  ClipboardListIcon,
  ChevronRightIcon,
} from "lucide-vue-next";
import { useReportsStore } from "../stores/reports";
import { useProjectsStore } from "../stores/projects";
import { useAuthStore } from "../stores/auth";
import { useUiStore } from "../stores/ui";
import { useFirmsStore } from "../stores/firms";
import { BriefcaseIcon, ClockIcon } from "lucide-vue-next";
import LangSwitch from "../components/LangSwitch.vue";
import AppLogo from "../components/AppLogo.vue";
import UserAvatar from "../components/UserAvatar.vue";
import {
  formatDate,
  formatMoney,
  formatNumber,
  initials,
  isoWeek,
  sortReports,
  totals,
} from "../utils/format";

const RECENT = 3;

const { t, locale } = useI18n();
const router = useRouter();
const reportsStore = useReportsStore();
const projectsStore = useProjectsStore();
const auth = useAuthStore();
const firms = useFirmsStore();

// Companies and sole traders without a firm yet: suggest creating one (once)
const firmPromptDismissed = ref(localStorage.getItem("firm_prompt_dismissed") === "1");
const showFirmPrompt = computed(
  () => !firmPromptDismissed.value && firms.mine?.can_create === true && !firms.firms.length,
);
// A join request (e.g. sent with the sign-up) still waiting for the firm
const pendingFirm = computed(() => firms.firms.find((f) => f.my_status === "pending") ?? null);
function dismissFirmPrompt() {
  localStorage.setItem("firm_prompt_dismissed", "1");
  firmPromptDismissed.value = true;
}
const ui = useUiStore();

const loading = ref(true);
const showAll = ref(false);

const projects = computed(() => projectsStore.projects);
const reports = computed(() => sortReports(reportsStore.reports));
const visibleReports = computed(() =>
  showAll.value ? reports.value : reports.value.slice(0, RECENT),
);
const sum = computed(() => totals(reports.value));

const greeting = computed(() => {
  const { week, year } = isoWeek();
  return auth.user?.name
    ? t("dashboard.greeting", { name: auth.user.name, week, year })
    : t("dashboard.weekLong", { week, year });
});

function reportCountFor(projectId) {
  return reportsStore.reports.filter((r) => r.project_id === projectId).length;
}

// Firm workers see prices only where the owner shows them: hide earnings when no project's prices are visible.
const showEarnings = computed(
  () => !projects.value.length || projects.value.some((p) => !p.org || p.can_manage || p.show_prices),
);

function projectName(projectId) {
  return projects.value.find((p) => p.id === projectId)?.name ?? "—";
}

function placeLine(p) {
  return [p.address, p.general_company].filter(Boolean).join(" · ");
}

function statusLabel(status) {
  const s = t("status." + status);
  return s.charAt(0).toUpperCase() + s.slice(1);
}

function openReport(id) {
  router.push(`/reports/${id}/view`);
}

// One project: go straight to it. Several: let the user pick.
function newReport() {
  if (projects.value.length === 1) {
    router.push(`/reports/new?project_id=${projects.value[0].id}`);
  } else {
    ui.open("create");
  }
}

onMounted(async () => {
  try {
    await Promise.all([
      reportsStore.fetchReports(),
      projectsStore.fetchProjects(),
    ]);
  } finally {
    loading.value = false;
  }
});
</script>
