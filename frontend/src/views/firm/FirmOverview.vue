<template>
  <div>
    <div v-if="!data" class="skeleton" style="height: 200px" />
    <template v-else>
      <div class="admin-stats">
        <RouterLink :to="`${base}/reports?status=submitted`" class="admin-stat admin-stat--hero firm-stat">
          <span class="admin-stat__label">{{ t("firm.overview.waiting") }}</span>
          <strong class="admin-stat__value">{{ data.waiting }}</strong>
        </RouterLink>
        <RouterLink :to="`${base}/members`" class="admin-stat firm-stat">
          <span class="admin-stat__label">{{ t("firm.overview.joinRequests") }}</span>
          <strong class="admin-stat__value">{{ data.join_requests }}</strong>
        </RouterLink>
        <RouterLink :to="`${base}/partners`" class="admin-stat firm-stat">
          <span class="admin-stat__label">{{ t("firm.overview.incoming") }}</span>
          <strong class="admin-stat__value">{{ data.incoming }}</strong>
        </RouterLink>
        <RouterLink :to="`${base}/partners`" class="admin-stat firm-stat">
          <span class="admin-stat__label">{{ t("firm.overview.siteInvites") }}</span>
          <strong class="admin-stat__value">{{ data.site_invites }}</strong>
        </RouterLink>
      </div>

      <!-- Who is working now: the open timer runs on the firm's projects -->
      <section v-if="firm.timer_enabled !== false" class="admin-card firm-live" data-firm-live>
        <h2 class="admin-card__title">
          <span class="firm-live__dot" aria-hidden="true" /> {{ t("timer.live.title") }}
          <span v-if="live.length" class="seg-count seg-count--green">{{ live.length }}</span>
        </h2>
        <p v-if="!live.length" class="empty">{{ t("timer.live.empty") }}</p>
        <ul v-else class="firm-live__list">
          <li v-for="r in live" :key="r.id" class="firm-live__row">
            <span class="firm-live__who">
              <strong>{{ r.worker }}</strong>
              <small>{{ r.project }} · {{ t("timer.since", { time: time(r.started_at) }) }}</small>
            </span>
            <span v-if="r.on_break" class="rchip rchip--returned">{{ t("timer.onBreakShort") }}</span>
            <span class="firm-live__clock">{{ clock(r.worked_seconds + elapsed(r)) }}</span>
            <a
              v-if="r.location"
              class="icon-btn"
              :href="`https://www.openstreetmap.org/?mlat=${r.location.lat}&mlon=${r.location.lng}#map=17/${r.location.lat}/${r.location.lng}`"
              target="_blank"
              rel="noopener noreferrer"
              :aria-label="t('timer.live.map')"
              :title="t('timer.live.map')"
            >
              <MapPinIcon :size="16" />
            </a>
          </li>
        </ul>
      </section>

      <section class="admin-card">
        <div class="firm-week">
          <h2 class="admin-card__title">{{ t("firm.overview.week", { week, year }) }}</h2>
          <div class="firm-week__nav">
            <button type="button" class="btn btn--outline btn--sm" :aria-label="t('firm.overview.prevWeek')" @click="shift(-1)">
              <ChevronLeftIcon :size="16" />
            </button>
            <button type="button" class="btn btn--outline btn--sm" :aria-label="t('firm.overview.nextWeek')" @click="shift(1)">
              <ChevronRightIcon :size="16" />
            </button>
            <button
              type="button"
              class="btn btn--outline btn--sm"
              :disabled="!summary?.rows.length"
              @click="firms.summaryCsv(firm.id, year, week)"
            >
              <FileDownIcon :size="15" /> CSV
            </button>
          </div>
        </div>
        <p class="admin-card__foot">{{ t("firm.overview.weekHint") }}</p>
        <div v-if="!summary" class="skeleton" style="height: 80px" />
        <p v-else-if="!summary.rows.length" class="empty">{{ t("firm.overview.weekEmpty") }}</p>
        <table v-else class="dtable firm-sum">
          <thead>
            <tr>
              <th>{{ t("firm.project") }}</th>
              <th>{{ t("firm.worker") }}</th>
              <th class="num">{{ t("units.h") }}</th>
              <th class="num">m²</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="(r, i) in summary.rows" :key="i">
              <td>{{ r.project }}</td>
              <td>{{ r.worker }}</td>
              <td class="num">{{ formatHours(r.hours) }}</td>
              <td class="num">{{ n(r.area) }}</td>
            </tr>
          </tbody>
          <tfoot>
            <tr>
              <td colspan="2"><strong>{{ t("report.total") }}</strong></td>
              <td class="num"><strong>{{ formatHours(summary.hours) }}</strong></td>
              <td class="num"><strong>{{ n(summary.area) }}</strong></td>
            </tr>
          </tfoot>
        </table>
      </section>
    </template>
  </div>
</template>

<script setup>
import { formatHours } from "../../utils/format";
import { computed, onBeforeUnmount, onMounted, ref } from "vue";
import { useI18n } from "vue-i18n";
import { ChevronLeftIcon, ChevronRightIcon, FileDownIcon, MapPinIcon } from "lucide-vue-next";
import { clock } from "../../stores/timer";
import { useFirmsStore } from "../../stores/firms";
import { isoWeek, shiftWeek } from "../../utils/weeks";

const props = defineProps({ firm: { type: Object, required: true } });
const { t, locale } = useI18n();
const firms = useFirmsStore();
const base = computed(() => `/firm/${props.firm.id}`);

const data = ref(null);
const summary = ref(null);
const now = isoWeek(new Date());
const week = ref(now.week);
const year = ref(now.year);
const n = (v) => (Math.round(v * 100) / 100).toLocaleString("fi-FI");

// Live timers, refreshed every minute; the clocks tick between refreshes
const live = ref([]);
const loadedAt = ref(Date.now());
const tick = ref(Date.now());
let timers = [];
async function loadLive() {
  if (props.firm.timer_enabled === false) return;
  try {
    live.value = await firms.liveTimers(props.firm.id);
    loadedAt.value = Date.now();
  } catch {
    // keep the last list
  }
}
const elapsed = (r) => (r.on_break ? 0 : Math.max(0, (tick.value - loadedAt.value) / 1000));
const time = (iso) => new Date(iso).toLocaleTimeString(locale.value, { hour: "2-digit", minute: "2-digit" });
onBeforeUnmount(() => timers.forEach(clearInterval));

async function loadSummary() {
  summary.value = null;
  summary.value = await firms.summary(props.firm.id, year.value, week.value);
}

function shift(by) {
  ({ week: week.value, year: year.value } = shiftWeek(year.value, week.value, by));
  loadSummary();
}

onMounted(async () => {
  data.value = await firms.overview(props.firm.id);
  loadSummary();
  loadLive();
  timers = [setInterval(loadLive, 60000), setInterval(() => (tick.value = Date.now()), 1000)];
});
</script>
