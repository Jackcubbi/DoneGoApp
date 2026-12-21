<template>
  <div class="role-picker" role="radiogroup" :aria-label="label">
    <label
      v-for="role in ROLES"
      :key="role.value"
      class="role-card"
      :class="{ 'role-card--on': modelValue === role.value }"
    >
      <input
        type="radio"
        class="role-card__input"
        :name="name"
        :value="role.value"
        :checked="modelValue === role.value"
        :required="required"
        @change="$emit('update:modelValue', role.value)"
      />
      <span class="role-card__icon"><component :is="role.icon" :size="20" /></span>
      <span class="role-card__text">
        <strong>{{ t(`roles.${role.value}.label`) }}</strong>
        <span>{{ t(`roles.${role.value}.hint`) }}</span>
      </span>
      <CircleCheckIcon v-if="modelValue === role.value" :size="20" class="role-card__check" />
    </label>
  </div>
</template>

<script setup>
import { useI18n } from "vue-i18n";
import { CircleCheckIcon } from "lucide-vue-next";
import { ROLES } from "../constants/roles";

defineProps({
  modelValue: { type: String, default: "" },
  name: { type: String, default: "role" },
  label: { type: String, default: "" },
  required: { type: Boolean, default: false },
});
defineEmits(["update:modelValue"]);

const { t } = useI18n();
</script>
