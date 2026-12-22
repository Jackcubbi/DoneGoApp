<template>
  <Teleport to="body">
    <div v-if="modelValue" class="dialog" @mousedown.self="cancel" @keydown.esc="cancel">
      <form
        class="dialog__box role-change"
        role="dialog"
        aria-modal="true"
        aria-labelledby="role-change-title"
        @submit.prevent="confirm"
      >
        <h2 id="role-change-title" class="dialog__title">
          {{ t("settings.roleChange.title", { from: roleName(from), to: roleName(to) }) }}
        </h2>

        <!-- What the new role changes -->
        <ul class="role-change__list">
          <template v-if="toFirm">
            <li><Building2Icon :size="16" /> {{ t("settings.roleChange.toFirm") }}</li>
            <li><SearchIcon :size="16" /> {{ t("settings.roleChange.firmSearch") }}</li>
          </template>
          <template v-else>
            <li><UsersIcon :size="16" /> {{ t("settings.roleChange.toJoiner") }}</li>
            <li v-if="ownsFirm"><BriefcaseIcon :size="16" /> {{ t("settings.roleChange.keepsFirm", { firm: ownsFirm }) }}</li>
          </template>
          <li><FileTextIcon :size="16" /> {{ t("settings.roleChange.fields") }}</li>
        </ul>

        <!-- Yritys/Toiminimi: the user accepts acting with a business's responsibility -->
        <div v-if="toFirm" class="liability" role="note" aria-labelledby="liability-title">
          <h3 id="liability-title" class="liability__title">
            <TriangleAlertIcon :size="18" aria-hidden="true" /> {{ t("settings.roleChange.liability.title") }}
          </h3>
          <ul class="liability__list">
            <li v-for="(line, i) in liabilityLines" :key="i">{{ line }}</li>
          </ul>
          <p class="liability__note">{{ t("settings.roleChange.liability.note") }}</p>
          <label class="liability__accept">
            <input v-model="accepted" type="checkbox" />
            <span>{{ t("settings.roleChange.liability.accept") }} <span class="req">*</span></span>
          </label>
        </div>

        <div class="field">
          <label for="role-change-pw">{{ t("settings.roleChange.password") }}</label>
          <PasswordField id="role-change-pw" v-model="password" autocomplete="current-password" />
        </div>
        <p v-if="error" class="auth-error" role="alert">{{ error }}</p>

        <div class="dialog__actions">
          <button type="button" class="btn btn--outline" @click="cancel">{{ t("confirm.cancel") }}</button>
          <button type="submit" class="btn btn--primary" :disabled="!password || (toFirm && !accepted) || saving">
            <LoaderCircleIcon v-if="saving" :size="16" class="spin" />
            {{ t("settings.roleChange.confirm") }}
          </button>
        </div>
      </form>
    </div>
  </Teleport>
</template>

<script setup>
import { computed, ref, watch } from "vue";
import { useI18n } from "vue-i18n";
import {
  BriefcaseIcon,
  Building2Icon,
  FileTextIcon,
  LoaderCircleIcon,
  SearchIcon,
  TriangleAlertIcon,
  UsersIcon,
} from "lucide-vue-next";
import { JOINER_ROLES } from "../constants/roles";
import { useAuthStore } from "../stores/auth";
import PasswordField from "./PasswordField.vue";

const props = defineProps({
  modelValue: { type: Boolean, default: false },
  from: { type: String, default: "" },
  to: { type: String, default: "" },
  // Name of the firm the user owns, if any: it stays theirs after the change
  ownsFirm: { type: String, default: "" },
});
const emit = defineEmits(["update:modelValue", "done", "cancel"]);

const { t, tm, rt } = useI18n();
const auth = useAuthStore();
const password = ref("");
const accepted = ref(false);
const saving = ref(false);
const error = ref("");

const toFirm = computed(() => !JOINER_ROLES.includes(props.to));
const roleName = (r) => (r ? t(`roles.${r}.label`) : "");
// The responsibility points for the new role (company or self_employed)
const liabilityLines = computed(() =>
  toFirm.value ? tm(`settings.roleChange.liability.${props.to}`).map((m) => rt(m)) : [],
);

watch(
  () => props.modelValue,
  (open) => {
    if (open) {
      password.value = "";
      accepted.value = false;
      error.value = "";
    }
  },
);

function cancel() {
  if (saving.value) return;
  emit("update:modelValue", false);
  emit("cancel");
}

async function confirm() {
  if (!password.value || (toFirm.value && !accepted.value)) return;
  saving.value = true;
  error.value = "";
  try {
    await auth.changeRole(props.to, password.value, toFirm.value && accepted.value);
    emit("update:modelValue", false);
    emit("done");
  } catch (e) {
    error.value = e?.response?.data?.detail === "Invalid password" ? t("settings.wrongPassword") : t("settings.error");
  } finally {
    saving.value = false;
  }
}
</script>
