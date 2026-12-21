<template>
  <p v-if="!items.length" class="admin-card__foot">{{ t("admin.audit.empty") }}</p>
  <ul v-else class="audit">
    <li v-for="row in items" :key="row.id" class="audit__row" :class="`audit__row--${tone(row.action)}`">
      <span class="audit__dot" aria-hidden="true" />
      <div class="audit__body">
        <strong>{{ actionLabel(row.action) }}</strong>
        <span class="audit__meta">
          {{ formatDateTime(row.at, locale) }}
          <template v-if="row.actor"> · {{ row.actor }}</template>
          <template v-if="row.target"> → {{ row.target }}</template>
          <template v-else-if="row.details?.name"> → {{ row.details.name }}</template>
          <template v-if="row.email"> · {{ row.email }}</template>
          <template v-if="row.ip"> · {{ row.ip }}</template>
        </span>
        <span v-if="row.action === 'settings_changed' && row.details" class="audit__meta">
          {{ Object.keys(row.details).map((k) => t(`admin.settings.names.${k}`)).join(", ") }}
        </span>
      </div>
    </li>
  </ul>
</template>

<script setup>
import { useI18n } from "vue-i18n";
import { formatDateTime } from "../utils/format";

defineProps({ items: { type: Array, default: () => [] } });

const { t, te, locale } = useI18n();

const SECURITY = ["login_failed", "login_throttled"];
const DANGER = ["user_deleted", "user_blocked", "admin_revoked"];

const tone = (action) =>
  SECURITY.includes(action) ? "security" : DANGER.includes(action) ? "danger" : "info";

const actionLabel = (action) =>
  te(`admin.audit.actions.${action}`) ? t(`admin.audit.actions.${action}`) : action;
</script>
