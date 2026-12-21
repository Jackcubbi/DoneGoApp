import { onBeforeUnmount, ref, watch } from "vue";

/**
 * Debounced search-as-you-type. `fetcher(q)` returns a promise of results.
 * Only the newest request's answer is kept, so slow replies can't overwrite fresh ones.
 */
export function useSearch(fetcher, { min = 2, delay = 250 } = {}) {
  const query = ref("");
  const results = ref([]);
  const loading = ref(false);
  const searched = ref(false); // a search for the current text has finished
  const error = ref(""); // "" | "rate" | "error"
  let timer = null;
  let seq = 0;

  async function run(q) {
    const mine = ++seq;
    loading.value = true;
    try {
      const data = await fetcher(q);
      if (mine !== seq) return;
      results.value = data;
      error.value = "";
      searched.value = true;
    } catch (e) {
      if (mine !== seq) return;
      results.value = [];
      error.value = e?.response?.status === 429 ? "rate" : "error";
      searched.value = true;
    } finally {
      if (mine === seq) loading.value = false;
    }
  }

  watch(query, (value) => {
    clearTimeout(timer);
    const q = value.trim();
    searched.value = false;
    if (q.length < min) {
      seq++; // drop any reply still on its way
      results.value = [];
      loading.value = false;
      error.value = "";
      return;
    }
    loading.value = true;
    timer = setTimeout(() => run(q), delay);
  });

  onBeforeUnmount(() => clearTimeout(timer));

  /** Search the current text again now (e.g. after inviting someone). */
  function refresh() {
    const q = query.value.trim();
    if (q.length >= min) return run(q);
  }

  function clear() {
    query.value = "";
  }

  return { query, results, loading, searched, error, refresh, clear };
}
