<template>
  <div>
    <RouterLink :to="backTo" class="back-link-sm">
      <ArrowLeftIcon :size="15" /> {{ incoming ? t("firm.partners.incoming") : t("firm.tabs.reports") }}
    </RouterLink>

    <p v-if="error" class="auth-error">{{ error }}</p>
    <div v-else-if="!report" class="skeleton" style="height: 300px" />
    <template v-else>
      <div class="support__head">
        <div>
          <h2>{{ report.worker.name }} · {{ t("dashboard.weekLong", { week: report.week_number, year: report.year }) }}</h2>
          <p class="page-head__sub">
            <template v-if="report.sub">{{ report.sub.name }} · </template>
            {{ report.project?.name }}<template v-if="report.project?.address"> · {{ report.project.address }}</template>
          </p>
        </div>
        <span class="rchip" :class="`rchip--${chip.cls}`">{{ chip.label }}</span>
      </div>

      <div v-if="report.review_comment && !incoming" class="announce announce--warning review-banner">
        <UndoIcon :size="18" />
        <span><strong>{{ t("firm.report.yourComment") }}</strong> “{{ report.review_comment }}”</span>
      </div>
      <div v-if="report.contractor_comment" class="announce announce--warning review-banner">
        <UndoIcon :size="18" />
        <span><strong>{{ t("firm.report.contractorComment") }}</strong> “{{ report.contractor_comment }}”</span>
      </div>

      <ReportSheet :report="report" />
      <PdfChoiceModal v-model="pdfChoiceOpen" @choose="pdf" />

      <p v-if="actionError" class="auth-error" role="alert">{{ actionError }}</p>

      <div class="firm-review">
        <template v-if="canReview">
          <div class="field firm-review__comment">
            <label for="rv-comment">{{ t("firm.report.comment") }}</label>
            <textarea id="rv-comment" v-model="comment" rows="2" maxlength="1000" :placeholder="t('firm.report.commentHint')" />
          </div>
          <div class="firm-review__buttons">
            <button type="button" class="btn btn--outline btn--lg" :disabled="busy || !comment.trim()" @click="act('return')">
              <UndoIcon :size="17" /> {{ t("firm.report.return") }}
            </button>
            <button type="button" class="btn btn--primary btn--lg" :disabled="busy" @click="act('approve')">
              <CircleCheckIcon :size="17" /> {{ incoming ? t("firm.report.accept") : t("firm.report.approve") }}
            </button>
          </div>
        </template>
        <div class="firm-review__buttons">
          <button v-if="canForward" type="button" class="btn btn--primary btn--lg" :disabled="busy" @click="act('forward')">
            <SendIcon :size="17" /> {{ t("firm.report.forward") }}
          </button>
          <button v-if="canReturnApproved" type="button" class="btn btn--outline btn--lg" :disabled="busy" @click="reopen = !reopen">
            <UndoIcon :size="17" /> {{ t("firm.report.returnToWorker") }}
          </button>
          <button type="button" class="btn btn--outline btn--lg" @click="askPdf">
            <FileDownIcon :size="17" /> {{ t("report.downloadPdf") }}
          </button>
        </div>
        <div v-if="reopen" class="firm-review__reopen">
          <div class="field firm-review__comment">
            <label for="rv-comment2">{{ t("firm.report.comment") }}</label>
            <textarea id="rv-comment2" v-model="comment" rows="2" maxlength="1000" :placeholder="t('firm.report.commentHint')" />
          </div>
          <button type="button" class="btn btn--outline" :disabled="busy || !comment.trim()" @click="act('return')">
            {{ t("firm.report.return") }}
          </button>
        </div>
        <p v-if="report.forwarded_at && !incoming" class="admin-card__foot">
          {{ t("firm.report.forwardedAt", { date: formatDateTime(report.forwarded_at, locale) }) }}
        </p>
      </div>
    </template>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from "vue";
import { useI18n } from "vue-i18n";
import { useRoute } from "vue-router";
import { ArrowLeftIcon, CircleCheckIcon, FileDownIcon, SendIcon, UndoIcon } from "lucide-vue-next";
import { useFirmsStore } from "../../stores/firms";
import { formatDateTime } from "../../utils/format";
import ReportSheet from "../../components/ReportSheet.vue";
import PdfChoiceModal from "../../components/PdfChoiceModal.vue";
import { reportHasPrices } from "../../utils/reportTable";

// incoming: a subcontractor's forwarded report seen by the main contractor
const props = defineProps({
  firm: { type: Object, required: true },
  incoming: { type: Boolean, default: false },
});
const emit = defineEmits(["changed"]);
const { t, locale } = useI18n();
const route = useRoute();
const firms = useFirmsStore();

const report = ref(null);
const error = ref("");
const actionError = ref("");
const busy = ref(false);
const comment = ref("");
const reopen = ref(false);
const rid = computed(() => Number(route.params.rid));
const backTo = computed(() => `/firm/${props.firm.id}/${props.incoming ? "partners" : "reports"}`);

const chip = computed(() => {
  const r = report.value;
  if (props.incoming || r.contractor_status) {
    return { cls: `c-${r.contractor_status}`, label: t(`review.contractor.${r.contractor_status}`) };
  }
  return { cls: r.review_status, label: t(`review.status.${r.review_status}`) };
});
const canReview = computed(() =>
  props.incoming ? report.value?.contractor_status === "forwarded" : report.value?.review_status === "submitted",
);
const isSite = computed(() => !props.incoming && !!report.value?.project && sitesChild.value);
const sitesChild = ref(false);
const canForward = computed(
  () =>
    isSite.value &&
    report.value.review_status === "approved" &&
    !["forwarded", "accepted"].includes(report.value.contractor_status),
);
const canReturnApproved = computed(
  () =>
    !props.incoming &&
    report.value?.review_status === "approved" &&
    report.value?.worker?.id &&
    !["forwarded", "accepted"].includes(report.value.contractor_status),
);

async function load() {
  try {
    report.value = props.incoming
      ? await firms.incomingReport(props.firm.id, rid.value)
      : await firms.report(props.firm.id, rid.value);
    if (!props.incoming) {
      const sites = await firms.sites(props.firm.id);
      sitesChild.value = sites.as_sub.some(
        (s) => s.status === "active" && s.child_project_id === report.value.project?.id,
      );
    }
  } catch (e) {
    error.value = e?.response?.status === 404 ? t("firm.report.notFound") : t("admin.loadError");
  }
}

async function act(kind) {
  busy.value = true;
  actionError.value = "";
  const id = props.firm.id;
  try {
    if (props.incoming) {
      report.value = {
        ...report.value,
        ...(kind === "approve"
          ? await firms.acceptIncoming(id, rid.value)
          : await firms.returnIncoming(id, rid.value, comment.value)),
      };
    } else if (kind === "approve") {
      report.value = await firms.approveReport(id, rid.value);
    } else if (kind === "return") {
      report.value = await firms.returnReport(id, rid.value, comment.value);
    } else {
      report.value = await firms.forward(id, rid.value);
    }
    comment.value = "";
    reopen.value = false;
    emit("changed");
  } catch (e) {
    actionError.value = e?.response?.data?.detail || t("admin.actionError");
  } finally {
    busy.value = false;
  }
}

// With or without prices; a main contractor (incoming) never gets prices
const pdfChoiceOpen = ref(false);
function askPdf() {
  if (!props.incoming && reportHasPrices(report.value)) pdfChoiceOpen.value = true;
  else pdf(false);
}
function pdf(withPrices) {
  return props.incoming
    ? firms.incomingPdf(props.firm.id, rid.value)
    : firms.reportPdf(props.firm.id, rid.value, withPrices);
}

onMounted(load);
</script>
