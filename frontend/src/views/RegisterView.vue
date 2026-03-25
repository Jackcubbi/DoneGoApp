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
      <p class="auth-card__subtitle">{{ t("register.subtitle") }}</p>

      <form class="auth-form" @submit.prevent="handleRegister">
        <div class="form-row">
          <div class="form-group">
            <label for="name">{{ t("register.firstName") }}</label>
            <input
              id="name"
              v-model="form.name"
              type="text"
              required
              :placeholder="t('register.firstNamePlaceholder')"
            />
          </div>
          <div class="form-group">
            <label for="surname">{{ t("register.lastName") }}</label>
            <input
              id="surname"
              v-model="form.surname"
              type="text"
              required
              :placeholder="t('register.lastNamePlaceholder')"
            />
          </div>
        </div>

        <div class="form-group">
          <label for="email">{{ t("register.email") }}</label>
          <input
            id="email"
            v-model="form.email"
            type="email"
            required
            autocomplete="email"
            :placeholder="t('register.emailPlaceholder')"
          />
        </div>

        <div class="form-group">
          <label for="phone">
            {{ t("register.phone") }}
            <span class="optional">{{ t("register.phoneOptional") }}</span>
          </label>
          <input
            id="phone"
            v-model="form.phone"
            type="tel"
            :placeholder="t('register.phonePlaceholder')"
          />
        </div>

        <div class="form-group">
          <label for="password">{{ t("register.password") }}</label>
          <input
            id="password"
            v-model="form.password"
            type="password"
            required
            minlength="6"
            autocomplete="new-password"
            :placeholder="t('register.passwordHint')"
          />
        </div>

        <p v-if="error" class="error-msg">{{ error }}</p>

        <button
          type="submit"
          class="btn btn--primary btn--full"
          :disabled="loading"
        >
          {{ loading ? t("register.submitting") : t("register.submit") }}
        </button>
      </form>

      <p class="auth-card__footer">
        {{ t("register.haveAccount") }}
        <RouterLink to="/login">{{ t("register.signIn") }}</RouterLink>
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

const form = ref({ name: "", surname: "", email: "", phone: "", password: "" });
const error = ref("");
const loading = ref(false);

async function handleRegister() {
  error.value = "";
  loading.value = true;
  try {
    await auth.register(form.value);
    await auth.login(form.value.email, form.value.password);
    router.push("/dashboard");
  } catch (e) {
    error.value = e.response?.data?.detail || t("register.error");
  } finally {
    loading.value = false;
  }
}
</script>
