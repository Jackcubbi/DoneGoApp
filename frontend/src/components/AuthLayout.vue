<template>
  <div class="auth">
    <!-- Desktop: dark side panel -->
    <aside class="auth__panel">
      <RouterLink to="/" class="auth__panel-logo" :aria-label="t('auth.backHome')">
        <AppLogo light :height="62" />
      </RouterLink>

      <div class="auth__panel-body">
        <h2 class="auth__panel-title">{{ t("auth.panelTitle") }}</h2>
        <p class="auth__panel-text">{{ t("auth.panelText") }}</p>
        <ul class="auth__points">
          <li v-for="key in points" :key="key">
            <span class="auth__check"><CheckIcon :size="14" :stroke-width="3" /></span>
            {{ t(key) }}
          </li>
        </ul>
      </div>

      <div class="auth__preview" aria-hidden="true">
        <span class="auth__preview-label">{{ t("auth.previewLabel") }}</span>
        <strong class="auth__preview-value"><HoursValue :value="38.5" /></strong>
        <span class="auth__preview-money">{{ formatMoney(1155, locale) }}</span>
      </div>
    </aside>

    <!-- Form side -->
    <section class="auth__main">
      <header class="auth__top">
        <RouterLink to="/" class="back-link-sm">
          <ArrowLeftIcon :size="16" /> {{ t("auth.backHome") }}
        </RouterLink>
        <LangSwitch />
      </header>

      <div class="auth__body">
        <RouterLink to="/" class="auth__logo only-mobile" aria-label="DoneGo App">
          <AppLogo :height="76" />
        </RouterLink>
        <h1 class="auth__title">{{ title }}</h1>
        <p class="auth__subtitle">{{ subtitle }}</p>
        <slot />
      </div>
    </section>
  </div>
</template>

<script setup>
import HoursValue from "./HoursValue.vue";
import { useI18n } from "vue-i18n";
import { ArrowLeftIcon, CheckIcon } from "lucide-vue-next";
import AppLogo from "./AppLogo.vue";
import LangSwitch from "./LangSwitch.vue";
import { formatMoney } from "../utils/format";

defineProps({
  title: { type: String, required: true },
  subtitle: { type: String, default: "" },
});

const { t, locale } = useI18n();
const points = ["auth.point1", "auth.point2", "auth.point3"];
</script>
