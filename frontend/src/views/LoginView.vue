<template>
  <div class="auth-page">
    <select
      class="auth-lang-switcher"
      :value="locale"
      @change="changeLocale($event.target.value)"
    >
      <option value="fi">🇫🇮 FI</option>
      <option value="en">🇬🇧 EN</option>
      <option value="lv">🇱🇻 LV</option>
      <option value="et">🇪🇪 ET</option>
      <option value="ru">🇷🇺 RU</option>
    </select>
    <div class="auth-card">
      <div class="auth-card__logo">
        <img src="/logo.svg" alt="DoneGo" class="auth-logo" />
      </div>
      <p class="auth-card__subtitle">{{ t("login.subtitle") }}</p>

      <form class="auth-form" @submit.prevent="handleLogin">
        <div class="form-group">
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

        <div class="form-group">
          <label for="password">{{ t("login.password") }}</label>
          <input
            id="password"
            v-model="form.password"
            type="password"
            required
            autocomplete="current-password"
            placeholder="••••••••"
          />
        </div>

        <p v-if="error" class="error-msg">{{ error }}</p>

        <button
          type="submit"
          class="btn btn--primary btn--full"
          :disabled="loading"
        >
          {{ loading ? t("login.submitting") : t("login.submit") }}
        </button>
      </form>

      <p class="auth-card__footer">
        {{ t("login.noAccount") }}
        <RouterLink to="/register">{{ t("login.createAccount") }}</RouterLink>
      </p>
    </div>
  </div>
</template>

<script setup>
import { ref } from "vue";
import { useI18n } from "vue-i18n";
import { useAuthStore } from "../stores/auth";
import { useRouter } from "vue-router";

const { t, locale } = useI18n();

function changeLocale(lang) {
  locale.value = lang;
  localStorage.setItem("locale", lang);
}
const auth = useAuthStore();
const router = useRouter();

const form = ref({ email: "", password: "" });
const error = ref("");
const loading = ref(false);

async function handleLogin() {
  error.value = "";
  loading.value = true;
  try {
    await auth.login(form.value.email, form.value.password);
    router.push("/dashboard");
  } catch (e) {
    error.value = e.response?.data?.detail || t("login.error");
  } finally {
    loading.value = false;
  }
}
</script>
