<template>
  <section class="settings__section" data-push-settings>
    <div class="fieldset">
      <h2 class="fieldset__legend">{{ t("timer.push.title") }}</h2>
      <label class="toggle">
        <input :checked="on" type="checkbox" :disabled="busy || !supported" data-push-toggle @change="toggle($event.target.checked)" />
        <span class="toggle__track" aria-hidden="true" />
        <span class="toggle__text">
          <strong>{{ t("timer.push.toggle") }}</strong>
          <small>{{ t("timer.push.hint") }}</small>
        </span>
      </label>
      <p v-if="note" class="settings__hint" role="status">{{ note }}</p>
    </div>
  </section>
</template>

<script setup>
import { onMounted, ref } from "vue";
import { useI18n } from "vue-i18n";
import { currentSubscription, disablePush, enablePush, pushSupported } from "../utils/push";

const { t, locale } = useI18n();
const supported = pushSupported();
const on = ref(false);
const busy = ref(false);
const note = ref(supported ? "" : t("timer.push.unsupported"));

async function toggle(want) {
  busy.value = true;
  note.value = "";
  try {
    if (want) {
      const result = await enablePush(locale.value);
      on.value = result === "on";
      if (result !== "on") note.value = t(`timer.push.${result}`);
    } else {
      await disablePush();
      on.value = false;
    }
  } catch {
    on.value = false;
    note.value = t("timer.push.error");
  } finally {
    busy.value = false;
  }
}

onMounted(async () => {
  on.value = !!(await currentSubscription().catch(() => null));
});
</script>
