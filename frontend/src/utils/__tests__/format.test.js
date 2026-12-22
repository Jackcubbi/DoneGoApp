import { describe, it, expect } from "vitest";
import {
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
