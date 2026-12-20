<template>
  <div class="field__control password-field">
    <input
      :id="id"
      :value="modelValue"
      :type="visible ? 'text' : 'password'"
      :autocomplete="autocomplete"
      :placeholder="placeholder"
      :minlength="minlength"
      required
      @input="$emit('update:modelValue', $event.target.value)"
    />
    <button
      type="button"
      class="password-field__toggle"
      :aria-label="visible ? t('auth.hidePassword') : t('auth.showPassword')"
      :aria-pressed="visible"
      @click="visible = !visible"
    >
      <EyeOffIcon v-if="visible" :size="18" />
      <EyeIcon v-else :size="18" />
    </button>
  </div>
</template>

<script setup>
import { ref } from "vue";
import { useI18n } from "vue-i18n";
import { EyeIcon, EyeOffIcon } from "lucide-vue-next";

defineProps({
  modelValue: { type: String, default: "" },
  id: { type: String, required: true },
  autocomplete: { type: String, default: "current-password" },
  placeholder: { type: String, default: "" },
  minlength: { type: [Number, String], default: undefined },
});
defineEmits(["update:modelValue"]);

const { t } = useI18n();
const visible = ref(false);
</script>
