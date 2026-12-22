<template>
  <ProjectForm
    :title="t('projectForm.titleCreate')"
    :submit-label="t('projectForm.create')"
    back-to="/dashboard"
    :back-label="t('projectForm.backToDashboard')"
    :required="['name', 'address', 'general_company', 'employer']"
    :initial="initial"
    :saving="saving"
    :error="error"
    @submit="save"
  />
</template>

<script setup>
import { computed, ref } from "vue";
import { useI18n } from "vue-i18n";
import { useRouter } from "vue-router";
import { useAuthStore } from "../stores/auth";
import { useProjectsStore } from "../stores/projects";
import ProjectForm from "../components/ProjectForm.vue";

const { t } = useI18n();
const router = useRouter();
const store = useProjectsStore();
// The employer from the profile is the default for a new project
// (computed: the user may still be loading when the page opens)
const auth = useAuthStore();
const initial = computed(() => ({ employer: auth.user?.employer || "" }));

const saving = ref(false);
const error = ref("");

async function save(payload) {
  saving.value = true;
  error.value = "";
  try {
    const project = await store.createProject(payload);
    router.replace(`/projects/${project.id}`);
  } catch (e) {
    error.value = e.response?.data?.detail || t("projectForm.errorCreate");
  } finally {
    saving.value = false;
  }
}
</script>
