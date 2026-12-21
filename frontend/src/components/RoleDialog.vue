<template>
  <Teleport to="body">
    <div
      v-if="modelValue"
      class="role-dialog"
      @mousedown.self="!required && close()"
      @keydown.esc="!required && close()"
    >
      <form
        class="role-dialog__box"
        role="dialog"
        aria-modal="true"
        aria-labelledby="role-dialog-title"
        @submit.prevent="save"
      >
        <h2 id="role-dialog-title" class="role-dialog__title">{{ t("roleDialog.title") }}</h2>
        <p class="role-dialog__text">{{ t("roleDialog.text") }}</p>

        <RolePicker v-model="role" name="role-dialog" :label="t('roleDialog.title')" />

        <p v-if="error" class="auth-error" role="alert">{{ error }}</p>

        <div class="role-dialog__actions">
          <button v-if="!required" type="button" class="btn btn--outline" @click="close">
            {{ t("confirm.cancel") }}
          </button>
          <button type="submit" class="btn btn--primary" :disabled="!role || saving">
            <LoaderCircleIcon v-if="saving" :size="16" class="spin" />
            {{ t("roleDialog.save") }}
          </button>
        </div>
      </form>
    </div>
  </Teleport>
</template>

<script setup>
import { ref, watch } from "vue";
import { useI18n } from "vue-i18n";
import { LoaderCircleIcon } from "lucide-vue-next";
import { useAuthStore } from "../stores/auth";
import RolePicker from "./RolePicker.vue";

const props = defineProps({
  modelValue: { type: Boolean, default: false },
  // First-time prompt for accounts without a role: cannot be dismissed
  required: { type: Boolean, default: false },
});
const emit = defineEmits(["update:modelValue"]);

const { t } = useI18n();
const auth = useAuthStore();
const role = ref("");
const saving = ref(false);
const error = ref("");

watch(
  () => props.modelValue,
  (open) => {
    if (open) {
      role.value = auth.user?.role ?? "";
      error.value = "";
    }
  },
  { immediate: true },
);

function close() {
  emit("update:modelValue", false);
}

async function save() {
  if (!role.value) return;
  saving.value = true;
  error.value = "";
  try {
    await auth.updateMe({ role: role.value });
    close();
  } catch {
    error.value = t("roleDialog.error");
  } finally {
    saving.value = false;
  }
}
</script>
