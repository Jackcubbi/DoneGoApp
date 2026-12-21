import { nextTick, onBeforeUnmount, onMounted, watch } from "vue";

const THREAD_EVERY_MS = 10_000;

/**
 * Load a support thread now and every 10 s while the tab is visible,
 * and keep the view scrolled to the newest message when one arrives.
 */
export function useThreadPolling(load, ticketRef) {
  let timer = null;
  let lastCount = 0;

  function scrollToEnd() {
    nextTick(() => window.scrollTo({ top: document.documentElement.scrollHeight, behavior: "smooth" }));
  }

  watch(
    () => ticketRef.value?.messages?.length ?? 0,
    (count) => {
      if (count > lastCount) scrollToEnd();
      lastCount = count;
    },
  );

  const tick = () => {
    if (document.visibilityState === "visible") load();
  };

  onMounted(() => {
    load();
    timer = setInterval(tick, THREAD_EVERY_MS);
    document.addEventListener("visibilitychange", tick);
  });

  onBeforeUnmount(() => {
    clearInterval(timer);
    document.removeEventListener("visibilitychange", tick);
  });

  return { scrollToEnd };
}
