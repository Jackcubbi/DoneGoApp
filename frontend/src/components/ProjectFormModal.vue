<template>
  <Teleport to="body">
    <Transition name="modal">
      <div
        v-if="modelValue"
        class="modal-overlay"
        @mousedown.self="$emit('cancel')"
      >
        <div class="modal-box modal-box--form" role="dialog" aria-modal="true">
          <h3 class="modal-title">
            {{
              isEdit ? t("projectForm.titleEdit") : t("projectForm.titleCreate")
            }}
          </h3>

          <div class="project-form">
            <div class="project-form__field">
              <label>{{ t("projectForm.idLabel") }}</label>
              <input
                v-model="draft.project_code"
                type="text"
                :placeholder="t('projectForm.idPlaceholder')"
              />
            </div>
            <div class="project-form__field project-form__field--full">
              <label
                >{{ t("projectForm.nameLabel") }}
                <span class="required">*</span></label
              >
              <input
                v-model="draft.name"
                type="text"
                :placeholder="t('projectForm.namePlaceholder')"
                :class="{ 'input--error': nameError }"
              />
            </div>
            <div class="project-form__field project-form__field--full">
              <label>{{ t("projectForm.addressLabel") }}</label>
              <input
                v-model="draft.address"
                type="text"
                :placeholder="t('projectForm.addressPlaceholder')"
              />
            </div>
            <div class="project-form__field">
              <label>{{ t("projectForm.generalCompanyLabel") }}</label>
              <input
                v-model="draft.general_company"
                type="text"
                :placeholder="t('projectForm.generalCompanyPlaceholder')"
              />
            </div>
            <div class="project-form__field">
              <label>{{ t("projectForm.employerLabel") }}</label>
              <input
                v-model="draft.employer"
                type="text"
                :placeholder="t('projectForm.employerPlaceholder')"
              />
            </div>
          </div>

          <p v-if="nameError" class="field-error">
            {{ t("projectForm.nameRequired") }}
          </p>

          <div class="modal-actions">
            <button class="btn btn--outline" @click="$emit('cancel')">
              {{ t("projectForm.cancel") }}
            </button>
            <button
              class="btn btn--primary"
              :disabled="loading"
              @click="handleSubmit"
            >
              <LoaderIcon v-if="loading" :size="14" class="spin" />
              {{
                loading
                  ? t("projectForm.saving")
                  : isEdit
                    ? t("projectForm.saveChanges")
                    : t("projectForm.create")
              }}
            </button>
          </div>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<script setup>
import { ref, watch, computed } from "vue";
import { useI18n } from "vue-i18n";
import { LoaderIcon } from "lucide-vue-next";

const { t } = useI18n();

const props = defineProps({
  modelValue: { type: Boolean, default: false },
  initial: { type: Object, default: null },
  loading: { type: Boolean, default: false },
});

const emit = defineEmits(["update:modelValue", "confirm", "cancel"]);

const isEdit = computed(() => !!props.initial?.id);
const nameError = ref(false);

const empty = () => ({
  project_code: "",
  name: "",
  address: "",
  general_company: "",
  employer: "",
});

const draft = ref(empty());

watch(
  () => props.modelValue,
  (open) => {
    if (open) {
      nameError.value = false;
      draft.value = props.initial ? { ...props.initial } : empty();
    }
  },
);

function handleSubmit() {
  if (!draft.value.name?.trim()) {
    nameError.value = true;
    return;
  }
  nameError.value = false;
  emit("confirm", { ...draft.value });
}
</script>
