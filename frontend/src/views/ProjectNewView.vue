<template>
  <div class="project-edit">
    <div class="project-edit__header">
      <RouterLink to="/dashboard" class="back-link">
        <ArrowLeftIcon />
        <p>{{ t("projectForm.backToDashboard") }}</p>
      </RouterLink>
      <h1>{{ t("projectForm.titleCreate") }}</h1>
    </div>

    <div class="project-edit__card">
      <div class="form-row">
        <div class="form-group">
          <label>{{ t("projectForm.idLabel") }}</label>
          <input
            v-model="form.project_code"
            type="text"
            :placeholder="t('projectForm.idPlaceholder')"
          />
        </div>
        <div class="form-group">
          <label
            >{{ t("projectForm.nameLabel") }}
            <span class="required">*</span></label
          >
          <input
            v-model="form.name"
            type="text"
            :placeholder="t('projectForm.namePlaceholder')"
            :class="{ 'input--error': nameError }"
            @input="nameError = false"
          />
          <span v-if="nameError" class="field-error">{{
            t("projectForm.nameRequired")
          }}</span>
        </div>
      </div>

      <div class="form-group">
        <label
          >{{ t("projectForm.addressLabel") }}
          <span class="required">*</span>
        </label>
        <input
          v-model="form.address"
          type="text"
          :class="{ 'input--error': addressError }"
          @input="addressError = false"
        />
        <span v-if="addressError" class="field-error">{{
          t("projectForm.addressRequired")
        }}</span>

        <div class="form-row">
          <div class="form-group">
            <label
              >{{ t("projectForm.generalCompanyLabel") }}
              <span class="required">*</span>
            </label>
            <input
              v-model="form.general_company"
              type="text"
              :placeholder="t('projectForm.generalCompanyPlaceholder')"
              :class="{ 'input--error': generalCompanyError }"
              @input="generalCompanyError = false"
            />
            <span v-if="generalCompanyError" class="field-error">{{
              t("projectForm.generalCompanyRequired")
            }}</span>
            <label
              >{{ t("projectForm.employerLabel") }}
              <span class="required">*</span>
            </label>
            <input
              v-model="form.employer"
              type="text"
              :placeholder="t('projectForm.employerPlaceholder')"
              :class="{ 'input--error': employerError }"
              @input="employerError = false"
            />
            <span v-if="employerError" class="field-error">{{
              t("projectForm.employerRequired")
            }}</span>
          </div>
        </div>

        <div class="form-row">
          <div class="form-group">
            <label>{{ t("projectForm.hourPrice") }}</label>
            <input
              v-model.number="form.hour_price"
              type="number"
              min="0"
              step="0.01"
              :placeholder="t('projectForm.hourPricePlaceholder')"
            />
          </div>
          <div class="form-group">
            <label>{{ t("projectForm.m2Price") }}</label>
            <input
              v-model.number="form.m2_price"
              type="number"
              min="0"
              step="0.01"
              :placeholder="t('projectForm.m2PricePlaceholder')"
            />
          </div>
        </div>

        <p v-if="error" class="error-msg">{{ error }}</p>

        <div class="project-edit__actions">
          <RouterLink to="/dashboard" class="btn btn--outline">
            {{ t("projectForm.cancel") }}
          </RouterLink>
          <button
            class="btn btn--primary"
            :disabled="saving"
            @click="handleSave"
          >
            <LoaderIcon v-if="saving" :size="14" class="spin" />
            {{ saving ? t("projectForm.saving") : t("projectForm.create") }}
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref } from "vue";
import { useI18n } from "vue-i18n";
import { ArrowLeftIcon, LoaderIcon } from "lucide-vue-next";
import { useRouter } from "vue-router";
import { useProjectsStore } from "../stores/projects";

const { t } = useI18n();
const router = useRouter();
const store = useProjectsStore();

const saving = ref(false);
const nameError = ref(false);
const addressError = ref(false);
const generalCompanyError = ref(false);
const employerError = ref(false);
const error = ref("");

const form = ref({
  project_code: "",
  name: "",
  address: "",
  general_company: "",
  employer: "",
  hour_price: null,
  m2_price: null,
});

async function handleSave() {
  nameError.value = !form.value.name?.trim();
  addressError.value = !form.value.address?.trim();
  generalCompanyError.value = !form.value.general_company?.trim();
  employerError.value = !form.value.employer?.trim();
  if (
    nameError.value ||
    addressError.value ||
    generalCompanyError.value ||
    employerError.value
  )
    return;
  saving.value = true;
  error.value = "";
  try {
    const payload = {
      ...form.value,
      hour_price:
        form.value.hour_price === "" || form.value.hour_price === null
          ? null
          : Number(form.value.hour_price),
      m2_price:
        form.value.m2_price === "" || form.value.m2_price === null
          ? null
          : Number(form.value.m2_price),
    };
    const project = await store.createProject(payload);
    router.replace(`/projects/${project.id}`);
  } catch (e) {
    error.value = e.response?.data?.detail || t("projectForm.errorCreate");
  } finally {
    saving.value = false;
  }
}
</script>
