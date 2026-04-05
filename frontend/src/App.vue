<template>
  <div id="app">
    <NavBar v-if="auth.isLoggedIn && !route.meta.public" />
    <main
      :class="[
        'main-content',
        { 'main-content--full': !auth.isLoggedIn || route.meta.public },
      ]"
    >
      <RouterView />
    </main>
    <LangFab v-if="!route.meta.public" />
  </div>
</template>

<script setup>
import { onMounted } from "vue";
import { useRoute } from "vue-router";
import { useAuthStore } from "./stores/auth";
import NavBar from "./components/NavBar.vue";
import LangFab from "./components/LangFab.vue";

const auth = useAuthStore();
const route = useRoute();

onMounted(async () => {
  if (auth.isLoggedIn && !auth.user) {
    try {
      await auth.fetchMe();
    } catch {
      auth.logout();
    }
  }
});
</script>
