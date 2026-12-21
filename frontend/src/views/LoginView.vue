<template>
  <AuthLayout :title="t('auth.loginTitle')" :subtitle="t('login.subtitle')">
    <form class="auth-form" @submit.prevent="handleLogin">
      <div class="field">
        <label for="email">{{ t("login.email") }}</label>
        <input
          id="email"
          v-model="form.email"
          type="email"
          required
          autocomplete="email"
          :placeholder="t('login.emailPlaceholder')"
        />
      </div>

      <div class="field">
        <label for="password">{{ t("login.password") }}</label>
        <PasswordField
          id="password"
          v-model="form.password"
          autocomplete="current-password"
          placeholder="••••••••"
        />
      </div>

      <label class="check">
        <input v-model="rememberMe" type="checkbox" />
        <span>{{ t("login.rememberMe") }}</span>
      </label>

      <p v-if="error" class="auth-error" role="alert">
        <CircleAlertIcon :size="18" /> {{ error }}
      </p>

      <button
        type="submit"
        class="btn btn--primary btn--lg btn--block"
        :disabled="loading"
      >
        <LoaderCircleIcon v-if="loading" :size="18" class="spin" />
        {{ loading ? t("login.submitting") : t("login.submit") }}
      </button>
    </form>

    <p class="auth__switch">
      {{ t("login.noAccount") }}
      <RouterLink :to="{ path: '/register', query: redirectQuery }">{{ t("login.createAccount") }}</RouterLink>
    </p>
  </AuthLayout>
</template>

<script setup>
import { computed, ref } from "vue";
import { useI18n } from "vue-i18n";
import { useRouter } from "vue-router";
import { CircleAlertIcon, LoaderCircleIcon } from "lucide-vue-next";
import { useAuthStore } from "../stores/auth";
import AuthLayout from "../components/AuthLayout.vue";
import { safeRedirect } from "../utils/format";
import PasswordField from "../components/PasswordField.vue";

const { t } = useI18n();
const auth = useAuthStore();
const redirectQuery = computed(() =>
  router.currentRoute.value.query.redirect ? { redirect: router.currentRoute.value.query.redirect } : {},
);
const router = useRouter();

const form = ref({ email: "", password: "" });
const rememberMe = ref(false);
// Sent here after an admin blocked the account mid-session
const error = ref(router.currentRoute.value.query.blocked ? t("login.blocked") : "");
const loading = ref(false);

async function handleLogin() {
  error.value = "";
  loading.value = true;
  try {
    await auth.login(form.value.email, form.value.password, rememberMe.value);
    router.push(safeRedirect(router.currentRoute.value.query.redirect));
  } catch (e) {
    const status = e.response?.status;
    error.value =
      status === 429 ? t("login.throttled") : status === 403 ? t("login.blocked") : t("login.error");
  } finally {
    loading.value = false;
  }
}
</script>
