<template>
  <fieldset class="fieldset timer-settings" data-timer-settings>
    <legend class="fieldset__legend"><TimerIcon :size="16" /> {{ t("timer.settings.title") }}</legend>
    <p class="note">{{ t("timer.settings.hint") }}</p>
    <div class="fields fields--2">
      <div class="field">
        <label for="ts-round">{{ t("timer.settings.round") }}</label>
        <select id="ts-round" v-model.number="model.timer_round" data-timer-round>
          <option :value="0">{{ t("timer.settings.roundNone") }}</option>
          <option v-for="n in [5, 15, 30]" :key="n" :value="n">{{ t("timer.settings.roundMin", { n }) }}</option>
        </select>
      </div>
      <div class="field">
        <label for="ts-mode">{{ t("timer.settings.mode") }}</label>
        <select id="ts-mode" v-model="model.timer_round_mode" :disabled="!model.timer_round">
          <option value="nearest">{{ t("timer.settings.nearest") }}</option>
          <option value="up">{{ t("timer.settings.up") }}</option>
        </select>
      </div>
      <div class="field">
        <label for="ts-start">{{ t("timer.settings.remindStart") }}</label>
        <input id="ts-start" v-model="model.remind_start" type="time" data-timer-remind-start />
        <small class="field__hint">{{ t("timer.settings.remindStartHint") }}</small>
      </div>
      <div class="field">
        <label for="ts-stop">{{ t("timer.settings.remindStop") }}</label>
        <input id="ts-stop" v-model="model.remind_stop" type="time" />
        <small class="field__hint">{{ t("timer.settings.remindStopHint") }}</small>
      </div>
    </div>
    <div class="field">
      <span class="timer-settings__label">{{ t("timer.settings.days") }}</span>
      <div class="timer-settings__days" role="group" :aria-label="t('timer.settings.days')">
        <button
          v-for="(d, i) in DAYS"
          :key="d"
          type="button"
          class="colsw"
          :class="{ 'is-on': model.remind_days.includes(i + 1) }"
          :aria-pressed="model.remind_days.includes(i + 1)"
          @click="toggleDay(i + 1)"
        >
          {{ t("report.days." + d) }}
        </button>
      </div>
    </div>
    <label class="toggle">
      <input v-model="model.timer_gps" type="checkbox" data-timer-gps />
      <span class="toggle__track" aria-hidden="true" />
      <span class="toggle__text">
        <strong>{{ t("timer.settings.gps") }}</strong>
        <small>{{ t("timer.settings.gpsHint") }}</small>
      </span>
    </label>
  </fieldset>
</template>

<script setup>
import { useI18n } from "vue-i18n";
import { TimerIcon } from "lucide-vue-next";

// The project's timer settings (Ajastin), saved with the project form
const model = defineModel({ type: Object, required: true });
const { t } = useI18n();
const DAYS = ["Ma", "Ti", "Ke", "To", "Pe", "La", "Su"];

function toggleDay(n) {
  const days = model.value.remind_days;
  model.value.remind_days = days.includes(n) ? days.filter((d) => d !== n) : [...days, n].sort();
}
</script>
