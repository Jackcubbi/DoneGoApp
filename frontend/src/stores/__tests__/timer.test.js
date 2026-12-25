import { describe, expect, it } from "vitest";
import { clock, roundedMinutes, workedAt } from "../timer";

describe("timer rounding", () => {
  it("matches the server's rules", () => {
    expect(roundedMinutes(7 * 60 + 29)).toBe(7);
    expect(roundedMinutes(22 * 60, 15)).toBe(15);
    expect(roundedMinutes(23 * 60, 15)).toBe(30);
    expect(roundedMinutes(16 * 60, 15, "up")).toBe(30);
    expect(roundedMinutes(15 * 60, 15, "up")).toBe(15);
    expect(roundedMinutes(0, 30, "up")).toBe(0);
  });

  it("shows the clock", () => {
    expect(clock(3725)).toBe("1:02:05");
    expect(clock(-4)).toBe("0:00:00");
  });
});

describe("worked time", () => {
  const now = Date.parse("2026-12-25T10:00:00Z");
  const base = { now, offset: 0, syncedAt: now };

  it("counts on while running, and an earlier stop cuts the end", () => {
    const s = { ...base, entry: { status: "running", worked_seconds: 3600 } };
    expect(workedAt(s, now)).toBe(3600);
    expect(workedAt({ ...s, now: now + 60000 }, now + 60000)).toBe(3660);
    expect(workedAt(s, now - 600000)).toBe(3000);
  });

  it("stands still on a break", () => {
    const s = {
      ...base,
      entry: { status: "paused", worked_seconds: 1800, paused_at: "2026-12-25T09:50:00Z" },
    };
    expect(workedAt({ ...s, now: now + 600000 }, now + 600000)).toBe(1800);
    // A stop before the break started leaves out the work just before it
    expect(workedAt(s, Date.parse("2026-12-25T09:40:00Z"))).toBe(1200);
  });
});
