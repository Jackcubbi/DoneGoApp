<template>
  <div v-if="state" class="announce review-banner" :class="`announce--${state.level}`" role="status">
    <component :is="state.icon" :size="18" />
    <span>
      <strong>{{ state.title }}</strong>
      <template v-if="state.text"> · {{ state.text }}</template>
      <span v-if="state.comment" class="review-banner__comment">“{{ state.comment }}”</span>
    </span>
  </div>
</template>

<script setup>
import { computed } from "vue";
import { useI18n } from "vue-i18n";
import { Building2Icon, CircleCheckIcon, ClockIcon, UndoIcon } from "lucide-vue-next";

// Where a firm-project report stands: not sent, waiting, approved or returned.
const props = defineProps({
  report: { type: Object, default: null },
  project: { type: Object, default: null },
});
const { t } = useI18n();

const state = computed(() => {
  const firm = props.project?.org?.name;
  if (!firm) return null;
  const r = props.report;
  switch (r?.review_status) {
    case "submitted":
      return { level: "info", icon: ClockIcon, title: t("review.status.submitted"), text: t("review.waitingFor", { firm }) };
    case "approved":
      return { level: "info", icon: CircleCheckIcon, title: t("review.status.approved"), text: firm };
    case "returned":
      return { level: "warning", icon: UndoIcon, title: t("review.status.returned"), text: t("review.fixAndResend"), comment: r.review_comment };
    default:
      return { level: "info", icon: Building2Icon, title: firm, text: t("review.firmProjectHint") };
  }
});
</script>
