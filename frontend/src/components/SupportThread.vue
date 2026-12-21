<template>
  <ol class="sthread" aria-live="polite">
    <li
      v-for="m in messages"
      :key="m.id"
      class="sthread__msg"
      :class="{ 'sthread__msg--mine': isMine(m) }"
    >
      <span class="sthread__who">{{ authorLabel(m) }} · {{ formatDateTime(m.created_at, locale) }}</span>
      <div class="sthread__bubble">
        <p v-if="m.body" class="sthread__text">{{ m.body }}</p>
        <div v-if="m.attachments.length" class="sthread__imgs">
          <SupportImage
            v-for="a in m.attachments"
            :id="a.id"
            :key="a.id"
            :width="a.width"
            :height="a.height"
            :alt="t('support.screenshot')"
          />
        </div>
      </div>
    </li>
  </ol>
</template>

<script setup>
import { useI18n } from "vue-i18n";
import { formatDateTime } from "../utils/format";
import SupportImage from "./SupportImage.vue";

// perspective: "user" (my ticket) or "admin" (answering someone else's)
const props = defineProps({
  messages: { type: Array, default: () => [] },
  perspective: { type: String, default: "user" },
  userName: { type: String, default: "" },
});

const { t, locale } = useI18n();

const isMine = (m) => (props.perspective === "admin" ? m.is_admin : !m.is_admin);

const authorLabel = (m) => {
  if (m.is_admin) return props.perspective === "admin" ? t("support.you") : t("support.team");
  return props.perspective === "admin" ? props.userName : t("support.you");
};
</script>
