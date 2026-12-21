<template>
  <div class="support--chat">
    <RouterLink to="/admin/support" class="back-link-sm">
      <ArrowLeftIcon :size="15" /> {{ t("support.inbox") }}
    </RouterLink>

    <p v-if="error" class="auth-error">{{ error }}</p>
    <div v-else-if="!ticket" class="skeleton" style="height: 300px" />
    <template v-else>
      <div class="support__head">
        <div>
          <h2>{{ ticket.subject }}</h2>
          <p class="page-head__sub">
            <RouterLink :to="`/admin/users/${ticket.user.id}`">{{ ticket.user.name }}</RouterLink>
            · {{ ticket.user.email }}
            <template v-if="ticket.user.role"> · {{ t(`roles.${ticket.user.role}.label`) }}</template>
            · {{ t(`support.categories.${ticket.category}`) }} · #{{ ticket.id }}
          </p>
        </div>
        <div class="seg" role="radiogroup" :aria-label="t('support.status')">
          <button
            v-for="s in ['open', 'answered', 'closed']"
            :key="s"
            type="button"
            role="radio"
            :aria-checked="ticket.status === s"
            :class="{ 'is-active': ticket.status === s }"
            :disabled="busy"
            @click="changeStatus(s)"
          >
            {{ t(`support.statuses.${s}`) }}
          </button>
        </div>
      </div>

      <SupportThread :messages="ticket.messages" perspective="admin" :user-name="ticket.user.name" />

      <div class="support__composer">
        <p v-if="sendError" class="auth-error" role="alert">{{ sendError }}</p>
        <SupportComposer ref="composer" :busy="busy" @send="send">
          <template #tools>
            <div v-if="canned.length" class="canned-menu">
              <button
                type="button"
                class="scomposer__attach"
                :title="t('support.canned')"
                :aria-expanded="showCanned"
                @click="showCanned = !showCanned"
              >
                <MessageSquareTextIcon :size="20" />
                <span class="visually-hidden">{{ t("support.canned") }}</span>
              </button>
              <ul v-if="showCanned" class="canned-menu__list">
                <li v-for="c in canned" :key="c.id">
                  <button type="button" @click="useCanned(c)">
                    <strong>{{ c.title }}</strong>
                    <span>{{ c.body }}</span>
                  </button>
                </li>
              </ul>
            </div>
          </template>
        </SupportComposer>
      </div>
    </template>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from "vue";
import { useI18n } from "vue-i18n";
import { useRoute } from "vue-router";
import { ArrowLeftIcon, MessageSquareTextIcon } from "lucide-vue-next";
import { useSupportStore } from "../../stores/support";
import SupportThread from "../../components/SupportThread.vue";
import SupportComposer from "../../components/SupportComposer.vue";
import { useThreadPolling } from "../../utils/threadPolling";

const { t } = useI18n();
const route = useRoute();
const support = useSupportStore();
const id = computed(() => Number(route.params.id));

const ticket = ref(null);
const error = ref("");
const sendError = ref("");
const busy = ref(false);
const canned = ref([]);
const showCanned = ref(false);
const composer = ref(null);

async function load() {
  try {
    ticket.value = await support.adminTicket(id.value);
  } catch (e) {
    error.value = e?.response?.status === 404 ? t("support.notFound") : t("admin.loadError");
  }
}

const { scrollToEnd } = useThreadPolling(load, ticket);

onMounted(async () => {
  try {
    canned.value = await support.canned();
  } catch {
    canned.value = [];
  }
});

function useCanned(c) {
  composer.value?.insert(c.body);
  showCanned.value = false;
}

async function send({ body, files, done }) {
  busy.value = true;
  sendError.value = "";
  try {
    ticket.value = await support.adminReply(id.value, { body, files });
    done();
    scrollToEnd();
  } catch (e) {
    sendError.value = e?.response?.status === 413 ? t("settings.photoTooLarge") : t("support.sendError");
  } finally {
    busy.value = false;
  }
}

async function changeStatus(s) {
  if (s === ticket.value.status) return;
  busy.value = true;
  try {
    ticket.value = await support.setStatus(id.value, s);
  } catch {
    sendError.value = t("admin.actionError");
  } finally {
    busy.value = false;
  }
}
</script>
