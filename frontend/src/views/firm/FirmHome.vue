<template>
  <div class="skeleton" style="height: 120px" />
</template>

<script setup>
// /firm: open the first firm this user manages, or the Firms section of Settings
import { onMounted } from "vue";
import { useRouter } from "vue-router";
import { useFirmsStore } from "../../stores/firms";

const router = useRouter();
const firms = useFirmsStore();

onMounted(async () => {
  await firms.loadMine();
  const f = firms.managed[0];
  router.replace(f ? `/firm/${f.id}` : "/settings#firms");
});
</script>
