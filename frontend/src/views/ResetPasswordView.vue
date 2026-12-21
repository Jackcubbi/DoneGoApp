<template>
  <AuthLayout :title="t('resetPassword.title')" :subtitle="t('resetPassword.subtitle')">
    <div v-if="done" class="auth-form">
      <p class="settings__msg settings__msg--ok" role="status">
        <CircleCheckIcon :size="18" /> {{ t("resetPassword.done") }}
      </p>
      <RouterLink to="/login" class="btn btn--primary btn--lg btn--block">{{ t("login.submit") }}</RouterLink>
    </div>
    <p v-else-if="!token" class="auth-error" role="alert">
      <CircleAlertIcon :size="18" /> {{ t("resetPassword.invalid") }}
    </p>
    <form v-else class="auth-form" novalidate @submit.prevent="submit">
      <div class="field">
        <label for="rp-new">{{ t("settings.newPassword") }}</label>
        <PasswordField id="rp-new" v-model="password" autocomplete="new-password" :placeholder="t('register.passwordHint')" />
      </div>
      <div class="field">
        <label for="rp-repeat">{{ t("settings.repeatPassword") }}</label>
        <PasswordField id="rp-repeat" v-model="repeat" autocomplete="new-password" />
      </div>
      <p v-if="error" class="auth-error" role="alert"><CircleAlertIcon :size="18" /> {{ error }}</p>
      <button type="submit" class="btn btn--primary btn--lg btn--block" :disabled="loading || !password || !repeat">
        <LoaderCircleIcon v-if="loading" :size="18" class="spin" />
        {{ t("resetPassword.submit") }}
      </button>
    </form>
  </AuthLayout>
</template>

<script setup>
import { ref } from "vue";
import { useI18n } from "vue-i18n";
import { useRoute } from "vue-router";
import { CircleAlertIcon, CircleCheckIcon, LoaderCircleIcon } from "lucide-vue-next";
import api from "../api";
import { useAuthStore } from "../stores/auth";
import AuthLayout from "../components/AuthLayout.vue";
import PasswordField from "../components/PasswordField.vue";

const { t } = useI18n();
const route = useRoute();
const auth = useAuthStore();

const token = String(route.query.token ?? "");
const password = ref("");
const repeat = ref("");
const error = ref("");
const loading = ref(false);
const done = ref(false);

async function submit() {
  error.value = "";
  if (password.value.length < 6) return (error.value = t("settings.passwordShort"));
  if (password.value !== repeat.value) return (error.value = t("settings.passwordMismatch"));
  loading.value = true;
  try {
    await api.post("/password-reset", { token, new_password: password.value });
    auth.logout(); // whoever was signed in on this device signs in again
    done.value = true;
  } catch {
    error.value = t("resetPassword.invalid");
  } finally {
    loading.value = false;
  }
}
</script>
