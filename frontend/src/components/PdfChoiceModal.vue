<template>
  <ConfirmModal
    :model-value="modelValue"
    :title="t('report.pdfTitle')"
    :message="t('report.pdfQuestion')"
    :confirm-label="t('report.pdfWithPrices')"
    :cancel-label="t('report.pdfNoPrices')"
    variant="info"
    icon="pdf"
    closable
    @confirm="choose(true)"
    @cancel="choose(false)"
    @close="close"
  />
</template>

<script setup>
import { useI18n } from "vue-i18n";
import ConfirmModal from "./ConfirmModal.vue";

// "Lataa PDF": with prices or without (offered only to someone who may see prices)
defineProps({ modelValue: { type: Boolean, default: false } });
const emit = defineEmits(["update:modelValue", "choose"]);
const { t } = useI18n();

const close = () => emit("update:modelValue", false);
function choose(withPrices) {
  close();
  emit("choose", withPrices);
}
</script>
