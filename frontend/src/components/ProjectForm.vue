<template>
  <div class="pform">
    <!-- Mobile top bar -->
    <div class="topbar only-mobile">
      <RouterLink :to="backTo" class="back-pill">
        <ArrowLeftIcon :size="18" /> {{ backLabel }}
      </RouterLink>
      <span class="eyebrow">{{ t("project.eyebrow") }}</span>
    </div>
    <RouterLink :to="backTo" class="back-link-sm only-desktop">
      <ArrowLeftIcon :size="15" /> {{ backLabel }}
    </RouterLink>

    <div class="page-head">
      <div>
        <h1>{{ title }}</h1>
        <p class="page-head__sub">{{ t("projectForm.requiredHint") }}</p>
      </div>
    </div>

    <div class="pform__layout">
      <form class="form-card" novalidate @submit.prevent="submit">
        <fieldset class="fieldset">
          <legend class="fieldset__legend">{{ t("projectForm.sectionBasic") }}</legend>
          <div class="fields fields--2">
            <div class="field">
              <label for="pf-name">
                {{ t("projectForm.nameLabel") }} <span class="req">*</span>
              </label>
              <input
                id="pf-name"
                v-model="form.name"
                type="text"
                :placeholder="t('projectForm.namePlaceholder')"
                :class="{ 'is-invalid': errors.name }"
                @input="errors.name = false"
              />
              <span v-if="errors.name" class="field__error">
                {{ t("projectForm.nameRequired") }}
              </span>
            </div>
            <div class="field">
              <label for="pf-code">{{ t("projectForm.idLabel") }}</label>
              <input
                id="pf-code"
                v-model="form.project_code"
                type="text"
                :placeholder="t('projectForm.idPlaceholder')"
              />
            </div>
          </div>
        </fieldset>

        <fieldset class="fieldset">
          <legend class="fieldset__legend">{{ t("projectForm.sectionParties") }}</legend>
          <div class="fields">
            <div class="field">
              <label for="pf-address">
                {{ t("projectForm.addressLabel") }}
                <span v-if="isRequired('address')" class="req">*</span>
              </label>
              <input
                id="pf-address"
                v-model="form.address"
                type="text"
                :placeholder="t('projectForm.addressPlaceholder')"
                :class="{ 'is-invalid': errors.address }"
                @input="errors.address = false"
              />
              <span v-if="errors.address" class="field__error">
                {{ t("projectForm.addressRequired") }}
              </span>
            </div>
          </div>
          <div class="fields fields--2">
            <div class="field">
              <label for="pf-gc">
                {{ t("projectForm.generalCompanyLabel") }}
                <span v-if="isRequired('general_company')" class="req">*</span>
              </label>
              <CompanySelect
                id="pf-gc"
                v-model="form.general_company"
                :own="myFirms"
                registered
                :invalid="errors.general_company"
                @update:model-value="errors.general_company = false"
              />
              <span v-if="errors.general_company" class="field__error">
                {{ t("projectForm.generalCompanyRequired") }}
              </span>
            </div>
            <div class="field">
              <label for="pf-employer">
                {{ t("projectForm.employerLabel") }}
                <span v-if="isRequired('employer')" class="req">*</span>
              </label>
              <CompanySelect
                id="pf-employer"
                v-model="form.employer"
                :own="ownFirms"
                :main="form.general_company"
                :contractors="false"
                registered
                :invalid="errors.employer"
                @update:model-value="errors.employer = false"
              />
              <span v-if="errors.employer" class="field__error">
                {{ t("projectForm.employerRequired") }}
              </span>
            </div>
          </div>
        </fieldset>

        <fieldset class="fieldset">
          <legend class="fieldset__legend">{{ t("projectForm.sectionPricing") }}</legend>
          <div class="fields fields--2-always">
            <div class="field field--unit">
              <label for="pf-hour">{{ t("projectForm.hourPrice") }}</label>
              <div class="field__control">
                <input
                  id="pf-hour"
                  v-model="form.hour_price"
                  type="number"
                  inputmode="decimal"
                  min="0"
                  step="0.01"
                  placeholder="0,00"
                />
                <span class="field__unit">€/{{ t("units.h") }}</span>
              </div>
            </div>
            <div class="field field--unit">
              <label for="pf-m2">{{ t("projectForm.m2Price") }}</label>
              <div class="field__control">
                <input
                  id="pf-m2"
                  v-model="form.m2_price"
                  type="number"
                  inputmode="decimal"
                  min="0"
                  step="0.01"
                  placeholder="0,00"
                />
                <span class="field__unit">€/m²</span>
              </div>
            </div>
          </div>
          <p class="note only-mobile">{{ t("projectForm.priceNote") }}</p>
          <p class="note pform__prices">
            <ReceiptTextIcon :size="15" />
            <RouterLink v-if="pricesLink" :to="pricesLink">{{ t("prices.formLink") }}</RouterLink>
            <span v-else>{{ t("prices.formNewNote") }}</span>
          </p>
        </fieldset>

        <!-- Extra sections of the edit page (the timer settings) -->
        <slot name="extra" />

        <p v-if="error" class="error-msg pform__error">{{ error }}</p>

        <div class="action-bar">
          <RouterLink :to="backTo" class="btn btn--outline btn--lg">
            {{ t("projectForm.cancel") }}
          </RouterLink>
          <button type="submit" class="btn btn--primary btn--lg" :disabled="saving">
            <LoaderIcon v-if="saving" :size="16" class="spin" />
            <CheckIcon v-else :size="18" />
            {{ saving ? t("projectForm.saving") : submitLabel }}
          </button>
        </div>
      </form>

      <!-- Desktop preview -->
      <aside class="pform__aside only-desktop">
        <div class="preview">
          <span class="hero__label">{{ t("projectForm.preview") }}</span>
          <strong class="preview__name">{{ form.name || "—" }}</strong>
          <span v-if="form.address">{{ form.address }}</span>
          <span v-if="parties">{{ parties }}</span>
          <div v-if="hourPrice > 0" class="preview__calc">
            <span>
              {{ formatHours(hours) }} × {{ formatMoney(hourPrice, locale) }}
            </span>
            <strong>{{ formatMoney(hours * hourPrice, locale) }}</strong>
          </div>
        </div>
        <p class="note note--mint">{{ t("projectForm.priceNote") }}</p>
      </aside>
    </div>
  </div>
</template>

<script setup>
import { computed, reactive, watch } from "vue";
import { useI18n } from "vue-i18n";
import { ArrowLeftIcon, CheckIcon, LoaderIcon, ReceiptTextIcon } from "lucide-vue-next";
import { formatHours, formatMoney } from "../utils/format";
import { useFirmsStore } from "../stores/firms";
import CompanySelect from "./CompanySelect.vue";

const props = defineProps({
  title: { type: String, required: true },
  submitLabel: { type: String, required: true },
  backTo: { type: String, required: true },
  backLabel: { type: String, required: true },
  initial: { type: Object, default: () => ({}) },
  required: { type: Array, default: () => ["name"] },
  hours: { type: Number, default: 0 },
  saving: { type: Boolean, default: false },
  error: { type: String, default: "" },
  pricesLink: { type: String, default: "" }, // the project's price list (edit only)
});

const emit = defineEmits(["submit"]);
const { t, locale } = useI18n();

const EMPTY = {
  project_code: "",
  name: "",
  address: "",
  general_company: "",
  employer: "",
  hour_price: null,
  m2_price: null,
};

const form = reactive({ ...EMPTY });
const errors = reactive({
  name: false,
  address: false,
  general_company: false,
  employer: false,
});

watch(
  () => props.initial,
  (v) => Object.assign(form, EMPTY, v ?? {}),
  { immediate: true },
);

// Firms the user works for come first in the employer list (a firm they own is not their employer)
const firms = useFirmsStore();
const ownFirms = computed(() =>
  firms.firms.filter((f) => f.my_status === "active" && f.my_role !== "owner").map((f) => f.name),
);
// The main contractor may well be the user's own firm (or one they work for)
const myFirms = computed(() => firms.firms.filter((f) => f.my_status === "active").map((f) => f.name));

// The employer follows the main contractor until the user picks another one
watch(
  () => form.general_company,
  (now, before) => {
    if (!form.employer || form.employer === before) {
      form.employer = now;
      if (now) errors.employer = false;
    }
  },
);

const hourPrice = computed(() => parseFloat(form.hour_price) || 0);
const parties = computed(() =>
  // The main contractor is saved in capitals; the preview shows it that way
  [...new Set([form.general_company?.toLocaleUpperCase("fi"), form.employer].filter(Boolean))].join(" · "),
);

function isRequired(field) {
  return props.required.includes(field);
}

function toPrice(v) {
  return v === "" || v === null || v === undefined || isNaN(Number(v))
    ? null
    : Number(v);
}

function submit() {
  let ok = true;
  for (const field of props.required) {
    errors[field] = !String(form[field] ?? "").trim();
    if (errors[field]) ok = false;
  }
  if (!ok) return;
  emit("submit", {
    ...form,
    hour_price: toPrice(form.hour_price),
    m2_price: toPrice(form.m2_price),
  });
}
</script>
