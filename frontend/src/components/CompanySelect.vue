<template>
  <div class="company-select">
    <div class="field__control field__control--select">
      <select
        :id="id"
        :value="choice"
        :class="{ 'is-invalid': invalid, 'is-empty': !choice }"
        @change="pick($event.target.value)"
      >
        <option value="">{{ t("projectForm.companyPick") }}</option>
        <optgroup v-if="ownList.length" :label="t('projectForm.myFirms')">
          <option v-for="name in ownList" :key="'own-' + name" :value="name">{{ name }}</option>
        </optgroup>
        <optgroup v-if="mainName" :label="t('projectForm.generalCompanyLabel')">
          <option :value="mainName">{{ mainName }}</option>
        </optgroup>
        <optgroup v-for="g in shownGroups" :key="g.key" :label="t(`projectForm.${g.key}`)">
          <option v-for="name in g.names" :key="name" :value="name">{{ name }}</option>
        </optgroup>
        <option v-if="registered" :value="APP">{{ t("projectForm.searchApp") }}</option>
        <option :value="OTHER">{{ t("projectForm.otherCompany") }}</option>
      </select>
      <ChevronDownIcon :size="18" class="field__chevron" aria-hidden="true" />
    </div>

    <!-- A company registered in DoneGo, found by name or Y-tunnus -->
    <FirmPicker v-if="choice === APP" v-model="appFirm" :input-id="`${id}-app`" />

    <input
      v-if="choice === OTHER"
      ref="otherInput"
      :value="modelValue"
      type="text"
      :aria-label="t('projectForm.otherCompany')"
      :placeholder="t('projectForm.otherCompanyPlaceholder')"
      :class="{ 'is-invalid': invalid }"
      @input="$emit('update:modelValue', $event.target.value)"
    />
  </div>
</template>

<script setup>
import { computed, nextTick, ref, watch } from "vue";
import { useI18n } from "vue-i18n";
import { ChevronDownIcon } from "lucide-vue-next";
import { CONTRACTORS, CONTRACTOR_GROUPS } from "../constants/contractors";
import FirmPicker from "./FirmPicker.vue";

const OTHER = "__other__";
const APP = "__app__";

const props = defineProps({
  id: { type: String, required: true },
  modelValue: { type: String, default: "" },
  // Firms of the user's own, listed first (e.g. as employer)
  own: { type: Array, default: () => [] },
  // Also offer a search of the companies registered in the app
  registered: { type: Boolean, default: false },
  // Show the list of big contractors (off for the employer field)
  contractors: { type: Boolean, default: true },
  // The project's main contractor, offered as one choice (employer field)
  main: { type: String, default: "" },
  invalid: { type: Boolean, default: false },
});
const emit = defineEmits(["update:modelValue"]);
const { t } = useI18n();

const otherInput = ref(null);
const appFirm = ref(null);
const shownGroups = computed(() => (props.contractors ? CONTRACTOR_GROUPS : []));
const mainName = computed(() => (props.main || "").trim());
const ownList = computed(() =>
  [...new Set(props.own.filter(Boolean))].filter(
    (n) => n !== mainName.value && !(props.contractors && CONTRACTORS.includes(n)),
  ),
);
// The list entry for a saved name, ignoring letter case (main contractors are saved as "PEAB")
const canonical = (v) => {
  if (!v) return null;
  const key = v.trim().toLocaleUpperCase("fi");
  const names = [...(props.contractors ? CONTRACTORS : []), ...ownList.value, ...(mainName.value ? [mainName.value] : [])];
  return names.find((n) => n.toLocaleUpperCase("fi") === key) ?? null;
};
const known = (v) => canonical(v) !== null;

// A saved name that is not in the lists opens in "Other company" mode
const choice = ref("");
// Re-checked when the lists arrive too (the user's firms load after the page)
watch(
  [() => props.modelValue, ownList, mainName],
  ([v]) => {
    if (choice.value === APP && v && v === appFirm.value?.name) return;
    if (v && known(v)) choice.value = canonical(v);
    else if (v && choice.value === OTHER) return; // typing a custom name
    else if (v) choice.value = OTHER;
    else if (choice.value !== OTHER && choice.value !== APP) choice.value = "";
  },
  { immediate: true },
);

// Picking (or clearing) a registered company sets the name
watch(appFirm, (f) => emit("update:modelValue", f?.name ?? ""));

async function pick(value) {
  choice.value = value;
  if (value === OTHER || value === APP) {
    appFirm.value = null;
    emit("update:modelValue", "");
    await nextTick();
    if (value === OTHER) otherInput.value?.focus();
    else document.getElementById(`${props.id}-app`)?.focus();
  } else {
    emit("update:modelValue", value);
  }
}
</script>
