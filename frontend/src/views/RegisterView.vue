<template>
  <AuthLayout :title="t('auth.registerTitle')" :subtitle="t('auth.registerText')">
    <div v-if="!appConfig.registrationOpen" class="auth-form">
      <p class="auth-error" role="alert">
        <CircleAlertIcon :size="18" /> {{ t("register.closed") }}
      </p>
    </div>
    <form v-else class="auth-form" @submit.prevent="handleRegister">
      <fieldset class="field role-field">
        <legend>{{ t("register.role") }} <span class="req">*</span></legend>
        <RolePicker v-model="form.role" :label="t('register.role')" required />
      </fieldset>

      <div v-if="canJoin" class="field">
        <label for="join-firm">
          {{ t("register.joinFirm") }}
          <span class="optional">{{ t("register.phoneOptional") }}</span>
        </label>
        <FirmPicker v-model="joinFirm" input-id="join-firm" />
        <p class="field__hint">{{ t("register.joinFirmHint") }}</p>
      </div>

      <div class="fields fields--2-always">
        <div class="field">
          <label for="name">{{ t("register.firstName") }} <span class="req">*</span></label>
          <input
            id="name"
            v-model="form.name"
            type="text"
            required
            autocomplete="given-name"
            :placeholder="t('register.firstNamePlaceholder')"
          />
        </div>
        <div class="field">
          <label for="surname">{{ t("register.lastName") }} <span class="req">*</span></label>
          <input
            id="surname"
            v-model="form.surname"
            type="text"
            required
            autocomplete="family-name"
            :placeholder="t('register.lastNamePlaceholder')"
          />
        </div>
      </div>

      <div class="field">
        <label for="email">{{ t("register.email") }} <span class="req">*</span></label>
        <input
          id="email"
          v-model="form.email"
          type="email"
          required
          autocomplete="email"
          :placeholder="t('register.emailPlaceholder')"
        />
      </div>

      <div class="field">
        <label for="phone">
          {{ t("register.phone") }}
          <span class="optional">{{ t("register.phoneOptional") }}</span>
        </label>
        <input
          id="phone"
          v-model="form.phone"
          type="tel"
          autocomplete="tel"
          :placeholder="t('register.phonePlaceholder')"
        />
      </div>

      <div class="field">
        <label for="password">{{ t("register.password") }} <span class="req">*</span></label>
        <PasswordField
          id="password"
          v-model="form.password"
          autocomplete="new-password"
          minlength="6"
          :placeholder="t('register.passwordHint')"
        />
      </div>

      <p v-if="error" class="auth-error" role="alert">
        <CircleAlertIcon :size="18" /> {{ error }}
      </p>

      <button
        type="submit"
        class="btn btn--primary btn--lg btn--block"
        :disabled="loading || !form.role"
      >
        <LoaderCircleIcon v-if="loading" :size="18" class="spin" />
        {{ loading ? t("register.submitting") : t("register.submit") }}
      </button>
    </form>

    <p class="auth__privacy">
      {{ t("auth.privacyNote") }}
      <RouterLink to="/privacy">{{ t("auth.privacyLink") }}</RouterLink>.
    </p>

    <p class="auth__switch">
      {{ t("register.haveAccount") }}
      <RouterLink to="/login">{{ t("register.signIn") }}</RouterLink>
    </p>
  </AuthLayout>
</template>

<script setup>
import { computed, onMounted, ref, watch } from "vue";
import { useI18n } from "vue-i18n";
import { useRouter } from "vue-router";
import { CircleAlertIcon, LoaderCircleIcon } from "lucide-vue-next";
import { useAuthStore } from "../stores/auth";
import AuthLayout from "../components/AuthLayout.vue";
import { safeRedirect } from "../utils/format";
import PasswordField from "../components/PasswordField.vue";
import RolePicker from "../components/RolePicker.vue";
import FirmPicker from "../components/FirmPicker.vue";
import { JOINER_ROLES } from "../constants/roles";
import { useAppConfigStore } from "../stores/appConfig";

const { t } = useI18n();
const auth = useAuthStore();
const router = useRouter();
const appConfig = useAppConfigStore();
onMounted(() => appConfig.load(true));

const form = ref({ role: "", name: "", surname: "", email: "", phone: "", password: "" });
const error = ref("");
const loading = ref(false);

// Worker roles may send a join request to a firm together with the sign-up
const joinFirm = ref(null);
const canJoin = computed(() => JOINER_ROLES.includes(form.value.role));
watch(canJoin, (ok) => {
  if (!ok) joinFirm.value = null;
});

async function handleRegister() {
  error.value = "";
  if (!form.value.role) {
    error.value = t("register.roleRequired");
    return;
  }
  loading.value = true;
  try {
    await auth.register({ ...form.value, join_org_id: canJoin.value ? joinFirm.value?.id ?? null : null });
    await auth.login(form.value.email, form.value.password);
    router.push(safeRedirect(router.currentRoute.value.query.redirect));
  } catch (e) {
    // 422 validation errors come back as an array, not a message
    const detail = e.response?.data?.detail;
    error.value = typeof detail === "string" ? detail : t("register.error");
  } finally {
    loading.value = false;
  }
}
</script>
