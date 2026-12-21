<template>
  <ProjectForm
    :title="t('firm.projects.new')"
    :submit-label="t('projectForm.create')"
    :back-to="`/firm/${route.params.id}/projects`"
    :back-label="t('firm.tabs.projects')"
    :required="['name']"
    :saving="saving"
    :error="error"
    @submit="save"
  />
</template>

<script setup>
import { ref } from "vue";
import { useI18n } from "vue-i18n";
import { useRoute, useRouter } from "vue-router";
import ProjectForm from "../../components/ProjectForm.vue";
import { useFirmsStore } from "../../stores/firms";
import { useProjectsStore } from "../../stores/projects";

const { t } = useI18n();
const route = useRoute();
const router = useRouter();
const firms = useFirmsStore();

const saving = ref(false);
const error = ref("");

async function save(payload) {
  saving.value = true;
  error.value = "";
  try {
    await firms.createProject(route.params.id, payload);
    useProjectsStore().fetchProjects();
    router.replace(`/firm/${route.params.id}/projects`);
  } catch (e) {
    error.value = e?.response?.data?.detail || t("settings.error");
  } finally {
    saving.value = false;
  }
}
</script>
