<template>
  <div class="support support--narrow join">
    <div class="topbar">
      <RouterLink to="/dashboard" class="back-pill">
        <ArrowLeftIcon :size="18" /> {{ t("nav.dashboard") }}
      </RouterLink>
    </div>

    <div class="admin-card join__card">
      <BriefcaseIcon :size="32" class="join__icon" />
      <p v-if="error" class="auth-error">{{ error }}</p>
      <div v-else-if="!firm" class="skeleton" style="height: 80px" />
      <template v-else>
        <h1>{{ firm.name }}</h1>
        <p v-if="state === 'active'" class="page-head__sub">{{ t("firm.join.already") }}</p>
        <p v-else-if="state === 'pending'" class="page-head__sub">{{ t("firm.join.pending") }}</p>
        <p v-else-if="!firm.join_open" class="page-head__sub">{{ t("firm.join.closed") }}</p>
        <template v-else>
          <p class="page-head__sub">{{ t("firm.join.text") }}</p>
          <button type="button" class="btn btn--primary btn--lg btn--block" :disabled="busy" @click="confirming = true">
            {{ t("firm.join.button") }}
          </button>
        </template>
        <RouterLink v-if="state" to="/settings#firms" class="btn btn--outline btn--block">{{ t("firm.mine.title") }}</RouterLink>
      </template>
    </div>

    <ConfirmModal
      :model-value="confirming && !!firm"
      :title="t('firm.join.confirmTitle', { firm: firm?.name })"
      :message="t('firm.join.confirmText', { firm: firm?.name })"
      :confirm-label="t('firm.join.button')"
      :cancel-label="t('confirm.cancel')"
      variant="info"
      icon="send"
      :loading="busy"
      @confirm="join"
      @cancel="confirming = false"
    />
  </div>
</template>

<script setup>
import { onMounted, ref } from "vue";
import { useI18n } from "vue-i18n";
import { useRoute } from "vue-router";
import { ArrowLeftIcon, BriefcaseIcon } from "lucide-vue-next";
import { useFirmsStore } from "../stores/firms";
import ConfirmModal from "../components/ConfirmModal.vue";

const { t } = useI18n();
const route = useRoute();
const firms = useFirmsStore();

const firm = ref(null);
const state = ref(null);
const error = ref("");
const busy = ref(false);
const confirming = ref(false);

function errorText(e) {
  const s = e?.response?.status;
  if (s === 404) return t("firm.join.invalid");
  if (s === 429) return t("support.tooMany");
  if (s === 403) return t("firm.join.closed");
  return t("admin.loadError");
}

async function join() {
  busy.value = true;
  try {
    state.value = (await firms.join(route.params.code)).status;
  } catch (e) {
    error.value = errorText(e);
  } finally {
    busy.value = false;
    confirming.value = false;
  }
}

onMounted(async () => {
  try {
    firm.value = await firms.joinPreview(route.params.code);
    state.value = firm.value.my_status;
  } catch (e) {
    error.value = errorText(e);
  }
});
</script>
