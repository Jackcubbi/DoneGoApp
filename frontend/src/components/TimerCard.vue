<template>
  <section v-if="timer.enabled && (timer.running || timer.projects.length)" class="timer-card" :class="{ 'is-on': timer.running, 'is-paused': timer.paused }">
    <!-- Stopped: project, task, Start -->
    <template v-if="!timer.running">
      <div class="timer-card__head">
        <span class="timer-card__icon"><TimerIcon :size="20" /></span>
        <span class="timer-card__title">
          <strong>{{ t("timer.title") }}</strong>
          <small>{{ t("timer.hint") }}</small>
        </span>
      </div>
      <div class="timer-card__form">
        <label class="timer-card__field">
          <span>{{ t("timer.project") }}</span>
          <select v-model.number="projectId" class="timer-card__select" data-timer-project>
            <option v-for="p in timer.projects" :key="p.id" :value="p.id">{{ p.name }}</option>
          </select>
        </label>
        <div class="timer-card__field">
          <span>{{ t("timer.task") }} <em>{{ t("timer.optional") }}</em></span>
          <TimerTask v-model="task" :project-id="projectId" />
        </div>
        <button type="button" class="btn btn--primary btn--lg timer-card__start" :disabled="busy || !projectId" data-timer-start @click="start">
          <PlayIcon :size="18" /> {{ t("timer.start") }}
        </button>
      </div>
      <p v-if="selected?.timer_gps" class="timer-card__note"><MapPinIcon :size="14" /> {{ t("timer.gpsNote") }}</p>
    </template>

    <!-- Running -->
    <template v-else>
      <div class="timer-card__run">
        <span class="timer-card__pulse" aria-hidden="true" />
        <span class="timer-card__title">
          <strong>{{ timer.entry.project_name }}</strong>
          <small>{{ taskLabel }} · {{ t("timer.since", { time: formatTime(timer.entry.started_at) }) }}</small>
        </span>
        <span class="timer-card__clock" data-timer-clock>{{ clock(timer.workedSeconds) }}</span>
      </div>
      <p v-if="timer.paused" class="timer-card__state">{{ t("timer.onBreak") }}</p>
      <div class="timer-card__actions">
        <button v-if="!timer.paused" type="button" class="btn btn--outline" :disabled="busy" data-timer-pause @click="act('pause')">
          <PauseIcon :size="16" /> {{ t("timer.pause") }}
        </button>
        <button v-else type="button" class="btn btn--outline" :disabled="busy" data-timer-resume @click="act('resume')">
          <PlayIcon :size="16" /> {{ t("timer.resume") }}
        </button>
        <button type="button" class="btn btn--danger" :disabled="busy" data-timer-stop @click="openStop">
          <SquareIcon :size="16" /> {{ t("timer.stop") }}
        </button>
      </div>
    </template>
    <p v-if="error" class="timer-card__error" role="alert">{{ error }}</p>
  </section>

  <!-- Stop: confirm the time and the task -->
  <Teleport to="body">
    <div v-if="stopOpen" class="dialog" @mousedown.self="stopOpen = false" @keydown.esc="stopOpen = false">
      <div class="dialog__box timer-stop" role="dialog" aria-modal="true" aria-labelledby="timer-stop-title">
        <h2 id="timer-stop-title" class="dialog__title">{{ t("timer.stopTitle") }}</h2>
        <p class="dialog__text">{{ timer.entry?.project_name }}</p>
        <div class="timer-stop__grid">
          <span>{{ t("timer.started") }}</span>
          <strong>{{ formatTime(timer.entry?.started_at) }}</strong>
          <label for="timer-stop-at">{{ t("timer.stopped") }}</label>
          <input id="timer-stop-at" v-model="stopTime" type="time" class="timer-stop__time" data-timer-stop-at />
          <span>{{ t("timer.breaks") }}</span>
          <strong>{{ minutesText(breakMinutes) }}</strong>
          <span>{{ t("timer.toReport") }}</span>
          <strong class="timer-stop__hours" data-timer-hours>{{ minutesText(bookMinutes) }}</strong>
        </div>
        <p v-if="roundStep" class="timer-stop__hint">{{ t("timer.rounded", { n: roundStep }) }}</p>
        <div class="timer-stop__task">
          <span class="timer-stop__label">{{ t("timer.task") }}</span>
          <TimerTask v-model="stopTask" :project-id="timer.entry?.project_id" />
        </div>
        <p v-if="stopError" class="timer-card__error" role="alert">{{ stopError }}</p>
        <div class="dialog__actions">
          <button type="button" class="btn btn--outline" @click="stopOpen = false">{{ t("timer.keepRunning") }}</button>
          <button type="button" class="btn btn--primary" :disabled="busy || bookMinutes <= 0" data-timer-confirm @click="confirmStop">
            <CheckIcon :size="16" /> {{ t("timer.save") }}
          </button>
        </div>
        <button type="button" class="timer-stop__discard" data-timer-discard @click="(stopOpen = false), (askDiscard = true)">
          {{ t("timer.discard") }}
        </button>
      </div>
    </div>
  </Teleport>

  <ConfirmModal
    v-model="askDiscard"
    variant="danger"
    :title="t('timer.discardTitle')"
    :message="t('timer.discardText')"
    :confirm-label="t('timer.discard')"
    :cancel-label="t('confirm.cancel')"
    @cancel="askDiscard = false"
    @confirm="discard"
  />
</template>

<script setup>
import { computed, onMounted, ref, watch } from "vue";
import { useI18n } from "vue-i18n";
import { useRouter } from "vue-router";
import { CheckIcon, MapPinIcon, PauseIcon, PlayIcon, SquareIcon, TimerIcon } from "lucide-vue-next";
import ConfirmModal from "./ConfirmModal.vue";
import TimerTask from "./TimerTask.vue";
import { clock, roundedMinutes, useTimerStore, workedAt } from "../stores/timer";

const { t, locale } = useI18n();
const router = useRouter();
const timer = useTimerStore();

const NONE = { task_kind: "none", price_item_id: null, work_code: null, description: null };
const projectId = ref(null);
const task = ref({ ...NONE });
const busy = ref(false);
const error = ref("");

const selected = computed(() => timer.projects.find((p) => p.id === projectId.value) ?? null);

function pickProject() {
  const ids = timer.projects.map((p) => p.id);
  if (!ids.includes(projectId.value)) projectId.value = ids.includes(timer.lastProjectId) ? timer.lastProjectId : ids[0] ?? null;
}
watch(() => timer.projects, pickProject);
watch(projectId, () => (task.value = { ...NONE }));

const formatTime = (iso) =>
  iso ? new Date(iso).toLocaleTimeString(locale.value, { hour: "2-digit", minute: "2-digit" }) : "";

function minutesText(min) {
  const h = Math.floor(min / 60);
  const m = Math.round(min % 60);
  if (h && m) return `${h} ${t("units.h")} ${m} ${t("units.min")}`;
  return m ? `${m} ${t("units.min")}` : `${h} ${t("units.h")}`;
}

const taskLabel = computed(() => {
  const e = timer.entry;
  if (!e) return "";
  if (e.task_kind === "own") return e.description || t("timer.own");
  if (e.task_kind === "code") return `${t("timer.code")} ${e.work_code}`;
  if (e.task_kind === "item") return e.item_name || t("timer.item");
  return t("timer.noTask");
});

// The server's reasons, in the app's language
const ERRORS = {
  "A timer is already running": "running",
  "No timer running": "notRunning",
  "No time to book": "noTime",
  "Over 24 hours: set the stop time": "tooLong",
  "The stop time is in the future": "stopTime",
  "The stop time is before the start": "stopTime",
  "The timer is switched off": "off",
  "Choose an hourly item of the project": "task",
  "Unknown work code": "task",
};
function errorText(e) {
  const key = ERRORS[e.response?.data?.detail];
  return t(key ? `timer.errors.${key}` : "timer.error");
}

async function start() {
  busy.value = true;
  error.value = "";
  try {
    await timer.start(projectId.value, task.value);
  } catch (e) {
    error.value = errorText(e);
    await timer.load();
  } finally {
    busy.value = false;
  }
}

async function act(name) {
  busy.value = true;
  error.value = "";
  try {
    await timer[name]();
  } catch (e) {
    error.value = errorText(e);
    await timer.load();
  } finally {
    busy.value = false;
  }
}

// ── Stop ──
const stopOpen = ref(false);
const stopTime = ref("");
const stopTask = ref({ ...NONE });
const stopError = ref("");
const askDiscard = ref(false);

const hhmm = (d) => `${String(d.getHours()).padStart(2, "0")}:${String(d.getMinutes()).padStart(2, "0")}`;

// The chosen stop time as a moment: today's (or the start day's) clock time, never before the start
const stopMs = computed(() => {
  const start = timer.entry ? new Date(timer.entry.started_at) : new Date();
  const [h, m] = (stopTime.value || hhmm(new Date(timer.now))).split(":").map(Number);
  const now = new Date(timer.now);
  const at = new Date(now);
  at.setHours(h, m, 0, 0);
  // A time later than now, or before the start: nothing to cut (the start shows 0)
  return Math.max(Math.min(at.getTime(), now.getTime()), start.getTime() - timer.offset);
});
const roundStep = computed(() => timer.project?.timer_round || 0);
const workedSec = computed(() => workedAt(timer, stopMs.value));
const bookMinutes = computed(() => roundedMinutes(workedSec.value, roundStep.value, timer.project?.timer_round_mode));
const breakMinutes = computed(() => {
  const e = timer.entry;
  if (!e) return 0;
  const total = (stopMs.value + timer.offset - Date.parse(e.started_at)) / 1000;
  return Math.max(0, Math.round((total - workedSec.value) / 60));
});

function openStop() {
  stopTime.value = hhmm(new Date(timer.now));
  const e = timer.entry;
  stopTask.value = { task_kind: e.task_kind, price_item_id: e.price_item_id, work_code: e.work_code, description: e.description };
  stopError.value = "";
  stopOpen.value = true;
}

async function confirmStop() {
  busy.value = true;
  stopError.value = "";
  try {
    const nowMinute = hhmm(new Date(timer.now));
    const moved = stopTime.value && stopTime.value !== nowMinute;
    const out = await timer.stop({
      stoppedAt: moved ? new Date(stopMs.value + timer.offset).toISOString() : null,
      task: stopTask.value,
    });
    stopOpen.value = false;
    router.push(`/reports/${out.report_id}/view`);
  } catch (e) {
    stopError.value = errorText(e);
  } finally {
    busy.value = false;
  }
}

async function discard() {
  askDiscard.value = false;
  stopOpen.value = false;
  await act("discard");
}

onMounted(async () => {
  await timer.load();
  pickProject();
});
</script>
