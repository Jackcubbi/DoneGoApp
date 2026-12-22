<template>
  <div class="admin-grid firm-partners">
    <section v-if="invites.length" class="admin-card firm-members__wide">
      <h2 class="admin-card__title">{{ t("firm.partners.invitesTitle") }}</h2>
      <ul class="firm-list">
        <li v-for="s in invites" :key="s.link_id">
          <HandshakeIcon :size="20" class="firm-list__icon" />
          <span class="firm-list__main">
            <strong>{{ s.main_org?.name }}</strong>
            <small>{{ s.project?.name }}<template v-if="s.project?.address"> · {{ s.project.address }}</template></small>
          </span>
          <span class="firm-list__actions">
            <button type="button" class="btn btn--outline btn--sm" :disabled="busy" @click="run(() => firms.declineSite(firm.id, s.link_id))">
              {{ t("firm.members.decline") }}
            </button>
            <button type="button" class="btn btn--primary btn--sm" :disabled="busy" @click="run(() => firms.acceptSite(firm.id, s.link_id))">
              {{ t("firm.partners.accept") }}
            </button>
          </span>
        </li>
      </ul>
      <p class="admin-card__foot">{{ t("firm.partners.acceptHint") }}</p>
    </section>

    <section class="admin-card firm-members__wide">
      <h2 class="admin-card__title">{{ t("firm.partners.incoming") }}</h2>
      <p class="admin-card__foot">{{ t("firm.partners.incomingHint") }}</p>
      <div v-if="!incoming" class="skeleton" style="height: 80px" />
      <p v-else-if="!incoming.items.length" class="empty">{{ t("firm.partners.incomingEmpty") }}</p>
      <div v-else class="list-card">
        <RouterLink v-for="r in incoming.items" :key="r.id" :to="`/firm/${firm.id}/incoming/${r.id}`" class="row">
          <span class="vk">
            <span>{{ t("dashboard.weekShort") }}</span>
            <strong>{{ r.week_number }}</strong>
          </span>
          <span class="row__body">
            <span class="row__title">{{ r.sub?.name }} · {{ r.worker.name }}</span>
            <span class="row__sub">{{ r.project?.name }} · {{ formatHours(r.hours) }}<template v-if="r.area"> · {{ n(r.area) }} m²</template></span>
          </span>
          <span class="rchip" :class="`rchip--c-${r.contractor_status}`">{{ t(`review.contractor.${r.contractor_status}`) }}</span>
          <ChevronRightIcon :size="18" />
        </RouterLink>
      </div>
    </section>

    <section class="admin-card">
      <h2 class="admin-card__title">{{ t("firm.partners.ourSites") }}</h2>
      <p class="admin-card__foot">{{ t("firm.partners.ourSitesHint") }}</p>
      <form class="firm-invite firm-invite--stack" novalidate @submit.prevent="inviteSub">
        <select v-model="projectId" :aria-label="t('firm.project')">
          <option value="">{{ t("firm.partners.pickProject") }}</option>
          <option v-for="p in ownProjects" :key="p.id" :value="p.id">{{ p.name }}</option>
        </select>
        <input v-model="businessId" type="text" inputmode="numeric" placeholder="1234567-8" :aria-label="t('firm.partners.businessId')" />
        <button type="submit" class="btn btn--primary" :disabled="!projectId || businessId.trim().length < 9 || busy">
          <SendIcon :size="16" /> {{ t("firm.partners.inviteSub") }}
        </button>
      </form>
      <p v-if="msg" class="settings__msg" :class="msg.ok ? 'settings__msg--ok' : 'settings__msg--err'" role="status">{{ msg.text }}</p>

      <ul v-if="sites?.as_main.length" class="firm-sites">
        <li v-for="s in sites.as_main" :key="s.project.id">
          <strong>{{ s.project.name }}</strong>
          <ul class="firm-list">
            <li v-for="sub in s.subs" :key="sub.link_id">
              <span class="firm-list__main">
                <strong>{{ sub.org?.name }}</strong>
                <small>{{ sub.org?.business_id }} · {{ t(`firm.partners.status.${sub.status}`) }}</small>
              </span>
              <span class="firm-list__actions">
                <span v-if="sub.waiting" class="rchip rchip--c-forwarded">{{ t("firm.projects.waiting", { n: sub.waiting }) }}</span>
                <button
                  v-if="sub.status !== 'ended'"
                  type="button"
                  class="btn btn--outline btn--sm"
                  :disabled="busy"
                  @click="run(() => firms.endSite(firm.id, sub.link_id))"
                >
                  {{ sub.status === "invited" ? t("confirm.cancel") : t("firm.partners.end") }}
                </button>
              </span>
            </li>
          </ul>
        </li>
      </ul>
    </section>

    <section class="admin-card">
      <h2 class="admin-card__title">{{ t("firm.partners.weSub") }}</h2>
      <p class="admin-card__foot">{{ t("firm.partners.weSubHint") }}</p>
      <p v-if="sites && !subSites.length" class="empty">{{ t("firm.partners.weSubEmpty") }}</p>
      <ul v-else-if="sites" class="firm-list">
        <li v-for="s in subSites" :key="s.link_id">
          <span class="firm-list__main">
            <strong>{{ s.project?.name }}</strong>
            <small>{{ s.main_org?.name }} · {{ t(`firm.partners.status.${s.status}`) }}</small>
          </span>
          <span class="firm-list__actions">
            <RouterLink
              v-if="s.child_project_id"
              :to="`/firm/${firm.id}/reports?status=approved&project=${s.child_project_id}`"
              class="btn btn--outline btn--sm"
            >
              {{ t("firm.partners.toForward") }}
            </RouterLink>
            <button
              v-if="s.status === 'active'"
              type="button"
              class="btn btn--outline btn--sm"
              :disabled="busy"
              @click="run(() => firms.endSite(firm.id, s.link_id))"
            >
              {{ t("firm.partners.end") }}
            </button>
          </span>
        </li>
      </ul>
    </section>
  </div>
</template>

<script setup>
import { formatHours } from "../../utils/format";
import { computed, onMounted, ref } from "vue";
import { useI18n } from "vue-i18n";
import { ChevronRightIcon, HandshakeIcon, SendIcon } from "lucide-vue-next";
import { useFirmsStore } from "../../stores/firms";

const props = defineProps({ firm: { type: Object, required: true } });
const emit = defineEmits(["changed"]);
const { t } = useI18n();
const firms = useFirmsStore();

const sites = ref(null);
const incoming = ref(null);
const projects = ref([]);
const projectId = ref("");
const businessId = ref("");
const busy = ref(false);
const msg = ref(null);
const n = (v) => (Math.round(v * 100) / 100).toLocaleString("fi-FI");

// Sites we run ourselves (not ones we are subcontracting on)
const ownProjects = computed(() => projects.value.filter((p) => !p.parent_project_id));
const invites = computed(() => sites.value?.as_sub.filter((s) => s.status === "invited") ?? []);
const subSites = computed(() => sites.value?.as_sub.filter((s) => s.status !== "invited") ?? []);

async function load() {
  [sites.value, incoming.value, projects.value] = await Promise.all([
    firms.sites(props.firm.id),
    firms.incoming(props.firm.id, {}),
    firms.projects(props.firm.id),
  ]);
}

async function run(fn) {
  busy.value = true;
  msg.value = null;
  try {
    await fn();
    await load();
    emit("changed");
  } catch (e) {
    msg.value = { ok: false, text: errorText(e) };
  } finally {
    busy.value = false;
  }
}

function errorText(e) {
  const d = e?.response?.data?.detail;
  if (d === "No firm with that business ID") return t("firm.partners.noFirm");
  if (d === "Already invited") return t("firm.partners.already");
  if (d === "That is your own firm") return t("firm.partners.own");
  if (e?.response?.status === 422) return t("settings.invalidBusinessId");
  return d || t("admin.actionError");
}

function inviteSub() {
  return run(async () => {
    const res = await firms.inviteSub(props.firm.id, Number(projectId.value), businessId.value.trim());
    businessId.value = "";
    msg.value = { ok: true, text: t("firm.partners.invited", { firm: res.org.name }) };
  });
}

onMounted(load);
</script>
