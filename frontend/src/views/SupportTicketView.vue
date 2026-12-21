<template>
  <div class="support support--chat">
    <div class="topbar">
      <RouterLink to="/support" class="back-pill">
        <ArrowLeftIcon :size="18" /> {{ t("support.title") }}
      </RouterLink>
      <span v-if="ticket" class="tstatus" :class="`tstatus--${ticket.status}`">
        {{ t(`support.statuses.${ticket.status}`) }}
      </span>
    </div>

    <p v-if="error" class="auth-error">{{ error }}</p>
    <div v-else-if="!ticket" class="skeleton" style="height: 300px" />
    <template v-else>
      <div class="support__head">
        <div>
          <h1>{{ ticket.subject }}</h1>
          <p class="page-head__sub">{{ t(`support.categories.${ticket.category}`) }} · #{{ ticket.id }}</p>
        </div>
        <button v-if="ticket.status !== 'closed'" type="button" class="btn btn--outline btn--sm" :disabled="busy" @click="close">
          <CircleCheckIcon :size="16" /> {{ t("support.close") }}
        </button>
      </div>

      <SupportThread :messages="ticket.messages" perspective="user" />
      <p v-if="ticket.status === 'closed'" class="support__closed">{{ t("support.closedHint") }}</p>

      <div class="support__composer">
        <p v-if="sendError" class="auth-error" role="alert">{{ sendError }}</p>
        <SupportComposer :busy="busy" @send="send" />
      </div>
    </template>
  </div>
</template>

<script setup>
import { computed, ref } from "vue";
import { useI18n } from "vue-i18n";
import { useRoute } from "vue-router";
import { ArrowLeftIcon, CircleCheckIcon } from "lucide-vue-next";
import { useSupportStore } from "../stores/support";
import SupportThread from "../components/SupportThread.vue";
import SupportComposer from "../components/SupportComposer.vue";
import { useThreadPolling } from "../utils/threadPolling";

const { t } = useI18n();
const route = useRoute();
const support = useSupportStore();
const id = computed(() => Number(route.params.id));

const ticket = ref(null);
const error = ref("");
const sendError = ref("");
const busy = ref(false);

async function load() {
  try {
    ticket.value = await support.ticket(id.value);
  } catch (e) {
    error.value = e?.response?.status === 404 ? t("support.notFound") : t("admin.loadError");
  }
}

const { scrollToEnd } = useThreadPolling(load, ticket);

async function send({ body, files, done }) {
  busy.value = true;
  sendError.value = "";
  try {
    ticket.value = await support.reply(id.value, { body, files });
    done();
    scrollToEnd();
  } catch (e) {
    const s = e?.response?.status;
    sendError.value = s === 429 ? t("support.tooMany") : s === 413 ? t("settings.photoTooLarge") : t("support.sendError");
  } finally {
    busy.value = false;
  }
}

async function close() {
  busy.value = true;
  try {
    ticket.value = await support.close(id.value);
  } finally {
    busy.value = false;
  }
}
</script>
