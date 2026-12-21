<template>
  <span class="avatar avatar--round" :class="{ 'avatar--photo': url }">
    <img v-if="url" :src="url" alt="" />
    <template v-else>{{ letters }}</template>
  </span>
</template>

<script setup>
import { computed } from "vue";
import { useAuthStore } from "../stores/auth";
import { initials } from "../utils/format";

// The signed-in user's photo, or their initials when there is none
const auth = useAuthStore();
const url = computed(() => auth.user?.avatar_url ?? null);
const letters = computed(() =>
  initials(`${auth.user?.name ?? ""} ${auth.user?.surname ?? ""}`),
);
</script>
