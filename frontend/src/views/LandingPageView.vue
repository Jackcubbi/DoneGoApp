<template>
  <div class="landing">
    <!--

    <LangFab />

    -->

    <!-- ── HERO ─────────────────────────────────────── -->
    <header class="landing__hero">
      <div class="landing__hero-inner">
        <img src="/logo.svg" alt="DoneGo" class="landing__logo" />
        <h1 class="landing__title">
          Track work.<br />Generate reports.<br />
          <span class="landing__title-accent">Stay organized.</span>
        </h1>
        <p class="landing__subtitle">
          DoneGo helps construction and field workers log daily hours, track
          projects, and send professional weekly reports.
        </p>

        <div class="landing__cta-group">
          <!-- Already installed -->
          <RouterLink
            v-if="isInstalled"
            to="/login"
            class="btn btn--primary btn--lg"
          >
            Open App
          </RouterLink>

          <!-- PWA prompt ready (Android/Chrome) -->
          <button
            v-else-if="installReady"
            class="btn btn--outline btn--lg"
            @click="handleInstall"
          >
            <DownloadIcon :size="18" />
            Install App
          </button>

          <!-- Fallback: prompt not triggered yet or iOS -->
          <button
            v-else
            class="btn btn--outline btn--lg"
            @click="handleInstall"
          >
            <DownloadIcon :size="18" />
            Install App
          </button>

          <RouterLink to="/login" class="btn btn--ghost btn--lg"
            >Sign In</RouterLink
          >
        </div>

        <!-- iOS tip -->
        <p v-if="showIosTip" class="landing__ios-tip">
          On iPhone: tap <strong>Share</strong> →
          <strong>Add to Home Screen</strong>
        </p>
      </div>
    </header>

    <!-- ── FEATURES ──────────────────────────────────── -->
    <section class="landing__features">
      <div class="landing__section-inner">
        <h2 class="landing__section-title">Everything you need on site</h2>
        <div class="landing__feature-grid">
          <div
            v-for="f in features"
            :key="f.title"
            class="landing__feature-card"
          >
            <span class="landing__feature-icon">
              <component :is="f.icon" :size="32" :stroke-width="1.5" />
            </span>
            <h3 class="landing__feature-title">{{ f.title }}</h3>
            <p class="landing__feature-desc">{{ f.desc }}</p>
          </div>
        </div>
      </div>
    </section>

    <!-- ── SECOND CTA ─────────────────────────────────── -->
    <section class="landing__bottom-cta">
      <div class="landing__section-inner">
        <h2>Ready to get started?</h2>
        <p>Create your free account in under a minute.</p>
        <RouterLink to="/register" class="btn btn--primary btn--lg">
          Create Account
        </RouterLink>
      </div>
    </section>

    <!-- ── FOOTER ─────────────────────────────────────── -->
    <footer class="landing__footer">
      <p>
        &copy; {{ year }} DoneGo · Rostsin Dev ·
        <RouterLink to="/guide">User Guide</RouterLink> &middot;
        <RouterLink to="/privacy">Privacy Policy</RouterLink>
      </p>
    </footer>
  </div>
</template>

<script setup>
import { ref, onMounted, computed } from "vue";
import {
  ClockIcon,
  FileTextIcon,
  FolderKanbanIcon,
  RulerIcon,
  BadgeEuroIcon,
  GlobeIcon,
  DownloadIcon,
} from "lucide-vue-next";
import LangFab from "../components/LangFab.vue";

const year = computed(() => new Date().getFullYear());

// ── PWA install prompt ─────────────────────────────
let deferredPrompt = null;
const installReady = ref(false);
const showIosTip = ref(false);
const isInstalled = ref(
  window.matchMedia("(display-mode: standalone)").matches,
);

onMounted(() => {
  // Capture Chrome / Android install prompt
  window.addEventListener("beforeinstallprompt", (e) => {
    e.preventDefault();
    deferredPrompt = e;
    installReady.value = true;
  });

  // Hide install button once app is installed
  window.addEventListener("appinstalled", () => {
    installReady.value = false;
    isInstalled.value = true;
    deferredPrompt = null;
  });

  // Detect iOS Safari (no beforeinstallprompt support)
  const isIos =
    /iphone|ipad|ipod/i.test(navigator.userAgent) &&
    !window.matchMedia("(display-mode: standalone)").matches;
  if (isIos) showIosTip.value = true;
});

async function handleInstall() {
  if (deferredPrompt) {
    deferredPrompt.prompt();
    await deferredPrompt.userChoice;
    deferredPrompt = null;
    installReady.value = false;
  }
}

// ── Feature list ──────────────────────────────────
const features = [
  {
    icon: ClockIcon,
    title: "Daily Time Logging",
    desc: "Log hours per work code every day. The app keeps weekly totals automatically.",
  },
  {
    icon: FileTextIcon,
    title: "Weekly PDF Reports",
    desc: "Generate professional PDF reports in Finnish, ready to send to your employer.",
  },
  {
    icon: FolderKanbanIcon,
    title: "Multi-Project Support",
    desc: "Manage multiple projects simultaneously and switch between them instantly.",
  },
  {
    icon: RulerIcon,
    title: "Area & Hour Tracking",
    desc: "Track both hours worked and square metres completed per report period.",
  },
  {
    icon: BadgeEuroIcon,
    title: "Earnings Estimation",
    desc: "Set hourly and m² rates per project and see your estimated earnings at a glance.",
  },
  {
    icon: GlobeIcon,
    title: "Multiple Languages",
    desc: "Full support for Finnish, English, Latvian, Estonian, and Russian. Other languages coming soon!",
  },
];
</script>
