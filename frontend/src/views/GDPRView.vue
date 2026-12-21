<template>
  <div class="lp pp">
    <header class="lp-nav">
      <div class="lp-wrap lp-nav__inner">
        <RouterLink to="/" class="lp-nav__logo" aria-label="DoneGo App">
          <AppLogo :height="46" />
        </RouterLink>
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

    <main class="lp-wrap pp__wrap">
      <RouterLink to="/" class="pp__back">
        <ArrowLeftIcon :size="18" /> {{ t("auth.backHome") }}
      </RouterLink>

      <div class="pp__head">
        <span class="pp__icon"><ShieldCheckIcon :size="24" /></span>
        <div>
          <h1 class="pp__title">{{ doc.title }}</h1>
          <p class="pp__updated">{{ doc.updated }}: {{ updatedText }}</p>
        </div>
      </div>

      <div class="pp__langs" role="tablist" :aria-label="t('nav.language')">
        <button
          v-for="code in ['fi', 'en']"
          :key="code"
          type="button"
          role="tab"
          class="pp__lang"
          :class="{ 'pp__lang--active': lang === code }"
          :aria-selected="lang === code"
          @click="lang = code"
        >
          {{ code === "fi" ? "Suomi" : "English" }}
        </button>
      </div>
      <p v-if="!['fi', 'en'].includes(locale)" class="pp__note">
        {{ t("privacy.langNote") }}
      </p>

      <div class="pp__grid">
        <nav class="pp__toc only-desktop" :aria-label="doc.toc">
          <p class="pp__toc-title">{{ doc.toc }}</p>
          <ol>
            <li v-for="s in doc.sections" :key="s.id">
              <a :href="`#${s.id}`">{{ s.title }}</a>
            </li>
          </ol>
        </nav>

        <article class="pp__card" :lang="lang">
          <p class="pp__intro">{{ doc.intro }}</p>

          <section
            v-for="(s, i) in doc.sections"
            :id="s.id"
            :key="s.id"
            class="pp__section"
          >
            <h2><span class="pp__num">{{ i + 1 }}</span>{{ s.title }}</h2>
            <p v-for="(p, j) in s.paragraphs" :key="'p' + j">
              <template v-for="(part, k) in fill(p)" :key="k">
                <PolicyPart :part="part" :missing="doc.missing" />
              </template>
            </p>
            <ul v-if="s.items">
              <li v-for="(item, j) in s.items" :key="'i' + j">
                <template v-for="(part, k) in fill(item)" :key="k">
                  <PolicyPart :part="part" :missing="doc.missing" />
                </template>
              </li>
            </ul>
            <p v-for="(p, j) in s.after" :key="'a' + j">
              <template v-for="(part, k) in fill(p)" :key="k">
                <PolicyPart :part="part" :missing="doc.missing" />
              </template>
            </p>
          </section>
        </article>
      </div>
    </main>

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
import { ref, computed, watch, h } from "vue";
import { useI18n } from "vue-i18n";
import { ArrowLeftIcon, ShieldCheckIcon } from "lucide-vue-next";
import AppLogo from "../components/AppLogo.vue";
import LangSwitch from "../components/LangSwitch.vue";
import { useAuthStore } from "../stores/auth";
import { COMPANY, UPDATED, POLICY } from "../content/privacy";

const { t, locale } = useI18n();
const auth = useAuthStore();
const signedIn = computed(() => auth.isLoggedIn);
const year = new Date().getFullYear();

// The policy exists in Finnish and English; other UI languages get English.
const pick = (code) => (code === "fi" ? "fi" : "en");
const lang = ref(pick(locale.value));
watch(locale, (code) => (lang.value = pick(code)));

const doc = computed(() => POLICY[lang.value]);
const updatedText = computed(() =>
  new Date(UPDATED).toLocaleDateString(lang.value === "fi" ? "fi-FI" : "en-GB", {
    day: "numeric",
    month: "long",
    year: "numeric",
  })
);

// Split "Email: {email}" into text and company-value parts.
function fill(text) {
  return text.split(/(\{\w+\})/).filter(Boolean).map((chunk) => {
    const m = chunk.match(/^\{(\w+)\}$/);
    if (!m || !(m[1] in COMPANY)) return { text: chunk };
    return { key: m[1], value: COMPANY[m[1]] };
  });
}

// Renders one part: plain text, a mailto link, or a highlighted placeholder.
const PolicyPart = (props) => {
  const { part, missing } = props;
  if (!part.key) return part.text;
  if (!part.value) return h("mark", { class: "pp__missing" }, `[${missing}]`);
  if (part.key === "email") return h("a", { href: `mailto:${part.value}` }, part.value);
  return h("strong", part.value);
};
PolicyPart.props = ["part", "missing"];
</script>
