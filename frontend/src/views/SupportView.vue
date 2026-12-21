<template>
  <div class="support">
    <div class="page-head">
      <div>
        <span class="eyebrow">{{ t("support.eyebrow") }}</span>
        <h1>{{ t("support.title") }}</h1>
        <p class="page-head__sub">{{ t("support.subtitle") }}</p>
      </div>
      <RouterLink to="/support/new" class="btn btn--primary only-desktop">
        <PlusIcon :size="18" /> {{ t("support.newTicket") }}
      </RouterLink>
    </div>

    <RouterLink to="/support/new" class="btn btn--primary btn--lg btn--block only-mobile support__new">
      <PlusIcon :size="18" /> {{ t("support.newTicket") }}
    </RouterLink>

    <p v-if="error" class="auth-error">{{ error }}</p>
    <div v-else-if="tickets === null" class="skeleton" style="height: 220px" />
    <div v-else-if="!tickets.length" class="empty">
      <LifeBuoyIcon :size="32" />
      <p>{{ t("support.noTickets") }}</p>
    </div>
    <div v-else class="list-card">
      <RouterLink v-for="tk in tickets" :key="tk.id" :to="`/support/${tk.id}`" class="row">
        <span class="row__body">
          <span class="row__title">
            <span v-if="tk.unread" class="dot-unread" :aria-label="t('support.unread')" />
            {{ tk.subject }}
          </span>
          <span class="row__sub">
            {{ t(`support.categories.${tk.category}`) }} · {{ formatDateTime(tk.last_message_at, locale) }}
          </span>
        </span>
        <span class="tstatus" :class="`tstatus--${tk.status}`">{{ t(`support.statuses.${tk.status}`) }}</span>
        <ChevronRightIcon :size="18" />
      </RouterLink>
    </div>
  </div>
</template>

<script setup>
import { onMounted, ref } from "vue";
import { useI18n } from "vue-i18n";
import { ChevronRightIcon, LifeBuoyIcon, PlusIcon } from "lucide-vue-next";
import { useSupportStore } from "../stores/support";
import { formatDateTime } from "../utils/format";

const { t, locale } = useI18n();
const support = useSupportStore();
const tickets = ref(null);
const error = ref("");

onMounted(async () => {
  try {
    tickets.value = await support.tickets();
  } catch {
    error.value = t("admin.loadError");
  }
});
</script>
