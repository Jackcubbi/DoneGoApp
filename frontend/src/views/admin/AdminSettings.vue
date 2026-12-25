<template>
  <p v-if="error" class="auth-error">{{ error }}</p>
  <div v-else-if="!form" class="skeleton" style="height: 280px" />
  <form v-else class="admin-card admin-settings" novalidate @submit.prevent="save">
    <label class="toggle">
      <input v-model="form.registration_open" type="checkbox" />
      <span class="toggle__track" aria-hidden="true" />
      <span class="toggle__text">
        <strong>{{ t("admin.settings.names.registration_open") }}</strong>
        <small>{{ t("admin.settings.registrationHint") }}</small>
      </span>
    </label>

    <label class="toggle">
      <input v-model="form.deepl_enabled" type="checkbox" />
      <span class="toggle__track" aria-hidden="true" />
      <span class="toggle__text">
        <strong>{{ t("admin.settings.names.deepl_enabled") }}</strong>
        <small>{{ t("admin.settings.deeplHint") }}</small>
      </span>
    </label>

    <label class="toggle">
      <input v-model="form.time_tracking_enabled" type="checkbox" data-admin-timer />
      <span class="toggle__track" aria-hidden="true" />
      <span class="toggle__text">
        <strong>{{ t("admin.settings.names.time_tracking_enabled") }}</strong>
        <small>{{ t("admin.settings.timerHint") }}</small>
      </span>
    </label>

    <fieldset class="admin-settings__announce">
      <legend>{{ t("admin.settings.names.announcement") }}</legend>
      <label class="toggle">
        <input v-model="form.announcement.active" type="checkbox" />
        <span class="toggle__track" aria-hidden="true" />
        <span class="toggle__text">
          <strong>{{ t("admin.settings.announceShow") }}</strong>
          <small>{{ t("admin.settings.announceHint") }}</small>
        </span>
      </label>
      <div class="field">
        <label for="as-text">{{ t("admin.settings.announceText") }}</label>
        <textarea id="as-text" v-model="form.announcement.text" rows="3" maxlength="500" />
      </div>
      <div class="seg" role="radiogroup" :aria-label="t('admin.settings.announceLevel')">
        <button
          v-for="level in ['info', 'warning']"
          :key="level"
          type="button"
          role="radio"
          :aria-checked="form.announcement.level === level"
          :class="{ 'is-active': form.announcement.level === level }"
          @click="form.announcement.level = level"
        >
          {{ t(`admin.settings.levels.${level}`) }}
        </button>
      </div>
      <div v-if="form.announcement.text" class="announce" :class="`announce--${form.announcement.level}`">
        <InfoIcon v-if="form.announcement.level === 'info'" :size="18" />
        <TriangleAlertIcon v-else :size="18" />
        <span>{{ form.announcement.text }}</span>
      </div>
    </fieldset>

    <div class="settings__save">
      <p v-if="msg" class="settings__msg" :class="msg.ok ? 'settings__msg--ok' : 'settings__msg--err'" role="status">
        {{ msg.text }}
      </p>
      <button type="submit" class="btn btn--primary" :disabled="saving">{{ t("settings.save") }}</button>
    </div>
  </form>
</template>

<script setup>
import { onMounted, ref } from "vue";
import { useI18n } from "vue-i18n";
import { InfoIcon, TriangleAlertIcon } from "lucide-vue-next";
import { useAdminStore } from "../../stores/admin";
import { useAppConfigStore } from "../../stores/appConfig";
import { useTimerStore } from "../../stores/timer";

const { t } = useI18n();
const admin = useAdminStore();
const appConfig = useAppConfigStore();
const timer = useTimerStore();
const form = ref(null);
const error = ref("");
const msg = ref(null);
const saving = ref(false);

onMounted(async () => {
  try {
    form.value = await admin.settings();
  } catch {
    error.value = t("admin.loadError");
  }
});

async function save() {
  saving.value = true;
  msg.value = null;
  try {
    form.value = await admin.saveSettings(form.value);
    await appConfig.load(true); // banner updates right away
    timer.load(); // the timer card follows the switch
    msg.value = { ok: true, text: t("settings.saved") };
  } catch {
    msg.value = { ok: false, text: t("settings.error") };
  } finally {
    saving.value = false;
  }
}
</script>
