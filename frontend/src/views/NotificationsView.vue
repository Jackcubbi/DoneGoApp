<template>
  <div class="support notifications">
    <div class="topbar only-mobile">
      <RouterLink to="/dashboard" class="back-pill">
        <ArrowLeftIcon :size="18" /> {{ t("nav.dashboard") }}
      </RouterLink>
    </div>
    <div class="page-head">
      <div>
        <h1>{{ t("notifications.title") }}</h1>
      </div>
      <button v-if="store.items.some((n) => !n.read)" type="button" class="btn btn--outline btn--sm" @click="store.markRead()">
        <CheckCheckIcon :size="16" /> {{ t("notifications.markAll") }}
      </button>
    </div>

    <div v-if="loading" class="skeleton" style="height: 200px" />
    <div v-else-if="!store.items.length" class="empty">
      <BellIcon :size="32" />
      <p>{{ t("notifications.empty") }}</p>
    </div>
    <div v-else class="list-card">
      <RouterLink
        v-for="n in store.items"
        :key="n.id"
        :to="notificationLink(n)"
        class="row notif"
        :class="{ 'notif--unread': !n.read }"
        @click="!n.read && store.markRead([n.id])"
      >
        <span class="notif__icon"><component :is="iconFor(n.type)" :size="18" /></span>
        <span class="row__body">
          <span class="row__title">
            <span v-if="!n.read" class="dot-unread" :aria-label="t('support.unread')" />
            {{ text(n) }}
          </span>
          <span class="row__sub">{{ formatDateTime(n.created_at, locale) }}</span>
        </span>
        <ChevronRightIcon :size="18" />
      </RouterLink>
    </div>
  </div>
</template>

<script setup>
import { onMounted, ref } from "vue";
import { useI18n } from "vue-i18n";
import {
  ArrowLeftIcon,
  BellIcon,
  BriefcaseIcon,
  CheckCheckIcon,
  ChevronRightIcon,
  CircleCheckIcon,
  ClipboardCheckIcon,
  HandshakeIcon,
  MailIcon,
  UndoIcon,
  UserPlusIcon,
  TimerIcon,
} from "lucide-vue-next";
import { notificationLink, useNotificationsStore } from "../stores/notifications";
import { formatDateTime } from "../utils/format";

const { t, te, locale } = useI18n();
const store = useNotificationsStore();
const loading = ref(true);

const ICONS = {
  firm_invite: MailIcon,
  join_request: UserPlusIcon,
  invite_accepted: UserPlusIcon,
  join_approved: CircleCheckIcon,
  report_submitted: ClipboardCheckIcon,
  report_approved: CircleCheckIcon,
  report_returned: UndoIcon,
  contractor_accepted: CircleCheckIcon,
  contractor_returned: UndoIcon,
  report_forwarded: ClipboardCheckIcon,
  site_invite: HandshakeIcon,
  site_accepted: HandshakeIcon,
  timer_start: TimerIcon,
  timer_stop: TimerIcon,
};
const iconFor = (type) => ICONS[type] ?? BriefcaseIcon;

function text(n) {
  const key = `notifications.types.${n.type}`;
  return te(key) ? t(key, n.data || {}) : n.type;
}

onMounted(async () => {
  try {
    await store.load();
  } finally {
    loading.value = false;
  }
});
</script>
