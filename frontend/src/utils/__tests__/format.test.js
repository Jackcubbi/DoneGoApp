import { describe, it, expect } from "vitest";
import {
  entryM2,
  formatHours,
  formatMoney,
  formatNumber,
  parseHours,
  initials,
  isoWeek,
  sortReports,
  totals,
} from "../format";

describe("initials", () => {
  it.each([
    ["Lattian Rakennus", "LR"],
    ["Nissnikun talo", "NT"],
    ["IV huoneet äänieristetyt seinät", "IV"],
    ["FAB8", "F8"],
    ["Fabianinkatu", "FA"],
    ["Anatoli Rostsin", "AR"],
    ["", "?"],
    [null, "?"],
  ])("%s -> %s", (name, expected) => {
    expect(initials(name)).toBe(expected);
  });
});

describe("number formatting", () => {
  it("formats euros the Finnish way", () => {
    // Intl uses a no-break space as the thousands separator
    expect(formatMoney(10637.5, "fi").replace(/\s/g, " ")).toBe("10 637,50 €");
  });

  it("drops trailing zeros from hours", () => {
    expect(formatNumber(116)).toBe("116");
    expect(formatNumber(425.5)).toBe("425.5");
    expect(formatNumber("7.255")).toBe("7.26");
    expect(formatNumber(undefined)).toBe("0");
  });
});

describe("isoWeek", () => {
  it("returns ISO-8601 week and week-year", () => {
    expect(isoWeek(new Date(2026, 11, 20))).toEqual({ week: 51, year: 2026 });
    // 1 Jan 2027 is a Friday: still week 53 of 2026
    expect(isoWeek(new Date(2027, 0, 1))).toEqual({ week: 53, year: 2026 });
  });
});

describe("totals", () => {
  const projects = [
    { id: 1, hour_price: 25, m2_price: 0 },
    { id: 2, hour_price: null, m2_price: 10 },
  ];
  const report = (id, project_id, status, entries) => ({
    id,
    project_id,
    status,
    entries,
  });

  it("sums saved and sent reports and prices them per project", () => {
    const reports = [
      report(1, 1, "saved", [{ hours: "8", area: "" }, { hours: "4", area: null }]),
      report(2, 2, "sent", [{ hours: "2", area: "3.5" }]),
      report(3, 1, "draft", [{ hours: "100", area: "100" }]),
    ];
    expect(totals(reports, projects)).toEqual({
      hours: 14,
      area: 3.5,
      earnings: 12 * 25 + 3.5 * 10,
    });
  });

  it("is zero for no reports", () => {
    expect(totals([], projects)).toEqual({ hours: 0, area: 0, earnings: 0 });
  });
});

describe("sortReports", () => {
  it("orders newest week first without changing the input", () => {
    const input = [
      { id: 1, year: 2026, week_number: 49 },
      { id: 2, year: 2025, week_number: 52 },
      { id: 3, year: 2026, week_number: 51 },
      { id: 4, year: 2026, week_number: 51 },
    ];
    expect(sortReports(input).map((r) => r.id)).toEqual([4, 3, 1, 2]);
    expect(input[0].id).toBe(1);
  });
});

describe("hours", () => {
  it.each([
    ["7.5", 7.5],
    ["7,5", 7.5],
    ["1:15", 1.25],
    [0.25, 0.25],
    ["", 0],
    [null, 0],
    ["abc", 0],
  ])("parseHours(%j) = %s", (input, out) => expect(parseHours(input)).toBe(out));

  it.each([
    [7.5, "7 t 30 min"],
    ["8", "8 t"],
    ["0.25", "15 min"],
    [0, "0 t"],
    ["1.75", "1 t 45 min"],
    [39.5, "39 t 30 min"],
  ])("formatHours(%j) = %s", (input, out) => expect(formatHours(input)).toBe(out));
});

describe("entryM2", () => {
  const item = (over) => ({ price_item_id: 1, item_name: "Lattia", item_kind: "qty", item_unit: "m²", quantity: "150", item_part: 0, ...over });

  it("counts plain rows and whole m² items", () => {
    expect(entryM2({ area: "10" })).toBe(10);
    expect(entryM2({ area: "12,5" })).toBe(12.5);
    expect(entryM2(item())).toBe(150);
    expect(entryM2(item({ item_unit: "M2", quantity: "12,5" }))).toBe(12.5);
  });

  it("skips sub-parts, other units, hourly and % rows", () => {
    expect(entryM2(item({ item_part: 1 }))).toBe(0);
    expect(entryM2(item({ item_unit: "jm" }))).toBe(0);
    expect(entryM2(item({ item_kind: "hourly", item_unit: "h" }))).toBe(0);
    expect(entryM2(item({ item_kind: "pct" }))).toBe(0);
    expect(entryM2(item({ item_part: null }))).toBe(0); // unknown (item deleted)
  });

  it("takes the editor's sub-part flag over the saved one", () => {
    expect(entryM2(item({ item_part: null }), false)).toBe(150);
    expect(entryM2(item(), true)).toBe(0);
  });

  it("feeds the report totals", () => {
    const r = { id: 1, status: "saved", project_id: 1, entries: [item(), item({ item_part: 1, quantity: "65" }), { area: "10" }] };
    expect(totals([r], [{ id: 1 }]).area).toBe(160);
  });
});
