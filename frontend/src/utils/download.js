// PDF downloads straight from the user's click.
// A fetch() + blob download starts the file only after the server has made it; the
// browser then no longer counts the click and asks for "permission to download".
// Here the app asks for a 2-minute ticket (quick), then opens the PDF link itself,
// so the browser downloads it as a normal link while the server makes the file.
import api from "../api";

/** path: an API path like "/reports/7/pdf"; params: extra query, e.g. { prices: false }. */
export async function downloadLink(path, params = {}) {
  const { data } = await api.post("/downloads/ticket", { path: `/api${path}` });
  const query = new URLSearchParams({ ...params, ticket: data.ticket });
  const a = document.createElement("a");
  a.href = `/api${path}?${query}`;
  a.download = ""; // keep the page: the server names the file (report_week52_2026.pdf)
  document.body.appendChild(a);
  a.click();
  a.remove();
}
