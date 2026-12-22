<template>
  <div class="lp">
    <!-- ── Top bar ─────────────────────────────────────── -->
    <header class="lp-nav">
      <div class="lp-wrap lp-nav__inner">
        <RouterLink to="/" class="lp-nav__logo" aria-label="DoneGo App">
          <AppLogo :height="46" />
        </RouterLink>
        <nav class="lp-nav__links only-desktop" :aria-label="t('nav.main')">
          <a href="#features">{{ t("landing.navFeatures") }}</a>
          <a href="#how">{{ t("landing.navHow") }}</a>
          <RouterLink to="/guide">{{ t("landing.navGuide") }}</RouterLink>
        </nav>
        <div class="lp-nav__end">
          <LangSwitch />
          <RouterLink
            :to="signedIn ? '/dashboard' : '/login'"
            class="btn btn--outline lp-nav__signin"
          >
            {{ signedIn ? t("landing.openApp") : t("landing.signIn") }}
          </RouterLink>
        </div>
      </div>
    </header>

    <!-- ── Hero ────────────────────────────────────────── -->
    <section class="lp-hero">
      <div class="lp-wrap lp-hero__grid">
        <div class="lp-hero__text">
          <span class="lp-eyebrow">
            <HardHatIcon :size="16" /> {{ t("landing.eyebrow") }}
          </span>
          <h1 class="lp-hero__title">
            {{ t("landing.title1") }}<br />
            <span>{{ t("landing.title2") }}</span>
          </h1>
          <p class="lp-hero__lead">{{ t("landing.subtitle") }}</p>

          <div class="lp-hero__cta">
            <RouterLink
              :to="signedIn ? '/dashboard' : '/register'"
              class="btn btn--primary btn--lg"
            >
              {{ signedIn ? t("landing.openApp") : t("landing.ctaRegister") }}
              <ArrowRightIcon :size="18" />
            </RouterLink>
            <button
              v-if="installReady"
              type="button"
              class="btn btn--outline btn--lg"
              @click="handleInstall"
            >
              <DownloadIcon :size="18" /> {{ t("landing.install") }}
            </button>
            <RouterLink
              v-else-if="!signedIn"
              to="/login"
              class="btn btn--outline btn--lg"
            >
              {{ t("landing.signIn") }}
            </RouterLink>
          </div>

          <p v-if="showIosTip" class="lp-hero__tip">{{ t("landing.iosTip") }}</p>

          <ul class="lp-facts">
            <li><LanguagesIcon :size="18" /> {{ t("landing.factLanguages") }}</li>
            <li><FileTextIcon :size="18" /> {{ t("landing.factPdf") }}</li>
            <li><MonitorSmartphoneIcon :size="18" /> {{ t("landing.factDevices") }}</li>
          </ul>
        </div>

        <!-- App preview (decorative) -->
        <div class="lp-hero__visual" aria-hidden="true">
          <div class="lp-mock">
            <div class="lp-mock__top">
              <span class="lp-mock__project">
                <span class="avatar avatar--sm">F8</span> FAB8
              </span>
              <span class="lp-mock__week">{{ t("landing.previewWeek", { week: week }) }}</span>
            </div>
            <span class="lp-mock__label">{{ t("landing.previewHours") }}</span>
            <strong class="lp-mock__value"><HoursValue :value="38.5" /></strong>
            <span class="lp-mock__money">{{ formatMoney(1155, locale) }}</span>
            <ul class="lp-mock__rows">
              <li v-for="row in previewRows" :key="row.code">
                <span class="lp-mock__code">{{ row.code }}</span>
                <span class="lp-mock__desc">{{ t(row.label) }}</span>
                <strong>{{ formatHours(row.hours) }}</strong>
              </li>
            </ul>
          </div>
          <div class="lp-pdf">
            <span class="lp-pdf__icon"><FileTextIcon :size="20" /></span>
            <span>
              <strong>{{ t("landing.previewPdf") }}</strong>
              <small>report_week{{ week }}.pdf</small>
            </span>
          </div>
        </div>
      </div>
    </section>

    <!-- ── Features ────────────────────────────────────── -->
    <section id="features" class="lp-section">
      <div class="lp-wrap">
        <div class="lp-section__head">
          <span class="eyebrow">{{ t("landing.featuresEyebrow") }}</span>
          <h2>{{ t("landing.featuresTitle") }}</h2>
        </div>
        <div class="lp-features">
          <article v-for="f in features" :key="f.key" class="lp-feature">
            <span class="lp-feature__icon">
              <component :is="f.icon" :size="22" />
            </span>
            <h3>{{ t(`landing.${f.key}Title`) }}</h3>
            <p>{{ t(`landing.${f.key}Text`) }}</p>
          </article>
        </div>
      </div>
    </section>

    <!-- ── How it works ────────────────────────────────── -->
    <section id="how" class="lp-section lp-section--dark">
      <div class="lp-wrap">
        <div class="lp-section__head">
          <span class="eyebrow">{{ t("landing.howEyebrow") }}</span>
          <h2>{{ t("landing.howTitle") }}</h2>
        </div>
        <ol class="lp-steps">
          <li v-for="n in 3" :key="n" class="lp-step">
            <span class="lp-step__num">{{ n }}</span>
            <h3>{{ t(`landing.step${n}Title`) }}</h3>
            <p>{{ t(`landing.step${n}Text`) }}</p>
          </li>
        </ol>
      </div>
    </section>

    <!-- ── Call to action ──────────────────────────────── -->
    <section class="lp-section">
      <div class="lp-wrap">
        <div class="lp-cta">
          <div>
            <h2>{{ t("landing.ctaTitle") }}</h2>
            <p>{{ t("landing.ctaText") }}</p>
          </div>
          <RouterLink
            :to="signedIn ? '/dashboard' : '/register'"
            class="btn btn--dark btn--lg"
          >
            {{ signedIn ? t("landing.openApp") : t("landing.ctaRegister") }}
            <ArrowRightIcon :size="18" />
          </RouterLink>
        </div>
      </div>
    </section>

    <!-- ── Footer ──────────────────────────────────────── -->
    <footer class="lp-footer">
      <div class="lp-wrap lp-footer__inner">
        <AppLogo light :height="40" />
        <nav class="lp-footer__links">
          <RouterLink to="/guide">{{ t("landing.footerGuide") }}</RouterLink>
          <RouterLink to="/privacy">{{ t("landing.footerPrivacy") }}</RouterLink>
          <RouterLink to="/login">{{ t("landing.signIn") }}</RouterLink>
        </nav>
        <p class="lp-footer__copy">&copy; {{ year }} DoneGo · {{ COMPANY.name }}</p>
      </div>
    </footer>
  </div>
</template>

<script setup>
import HoursValue from "../components/HoursValue.vue";
import { ref, computed, onMounted, onBeforeUnmount } from "vue";
import { useI18n } from "vue-i18n";
import {
  ArrowRightIcon,
  ChartNoAxesColumnIcon,
  ClipboardListIcon,
  DownloadIcon,
  FileTextIcon,
  FolderKanbanIcon,
  HardHatIcon,
  HashIcon,
  LanguagesIcon,
  MonitorSmartphoneIcon,
  SmartphoneIcon,
} from "lucide-vue-next";
import { useAuthStore } from "../stores/auth";
import AppLogo from "../components/AppLogo.vue";
import { COMPANY } from "../content/privacy";
import LangSwitch from "../components/LangSwitch.vue";
import { formatHours, formatMoney, isoWeek } from "../utils/format";

const { t, locale } = useI18n();
const auth = useAuthStore();

const signedIn = computed(() => auth.isLoggedIn);
const year = new Date().getFullYear();
const week = isoWeek(new Date()).week;

const previewRows = [
  { code: 101, label: "landing.previewRow1", hours: 16 },
  { code: 104, label: "landing.previewRow2", hours: 14.5 },
  { code: 210, label: "landing.previewRow3", hours: 8 },
];

const features = [
  { key: "reports", icon: ClipboardListIcon },
  { key: "pdf", icon: FileTextIcon },
  { key: "projects", icon: FolderKanbanIcon },
  { key: "stats", icon: ChartNoAxesColumnIcon },
  { key: "codes", icon: HashIcon },
  { key: "app", icon: SmartphoneIcon },
];

// ── PWA install prompt ─────────────────────────────
let deferredPrompt = null;
const installReady = ref(false);
const showIosTip = ref(false);

function onBeforeInstall(e) {
  e.preventDefault();
  deferredPrompt = e;
  installReady.value = true;
}

function onInstalled() {
  installReady.value = false;
  deferredPrompt = null;
}

onMounted(() => {
  window.addEventListener("beforeinstallprompt", onBeforeInstall);
  window.addEventListener("appinstalled", onInstalled);

  // iOS Safari has no install prompt: show a tip instead
  const standalone = window.matchMedia("(display-mode: standalone)").matches;
  showIosTip.value = /iphone|ipad|ipod/i.test(navigator.userAgent) && !standalone;
});

onBeforeUnmount(() => {
  window.removeEventListener("beforeinstallprompt", onBeforeInstall);
  window.removeEventListener("appinstalled", onInstalled);
});

async function handleInstall() {
  if (!deferredPrompt) return;
  deferredPrompt.prompt();
  await deferredPrompt.userChoice;
  onInstalled();
}
</script>
