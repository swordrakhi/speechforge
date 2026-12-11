import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { Route, Routes } from "react-router";
import { describe, expect, it } from "vitest";

import type { SessionSummary } from "../api/types";
import { mockFetch, renderApp, USER } from "../test/utils";
import { recentTrend } from "../lib/stats";
import { History } from "./History";

const day = 86_400_000;
function session(i: number, overall: number, mode = "practice", ageDays = i): SessionSummary {
  return {
    id: `s${i}`,
    mode,
    input_mode: "audio",
    topic: `Topic ${i}`,
    created_at: new Date(Date.now() - ageDays * day).toISOString(),
    duration_s: 90,
    overall,
    pacing_score: 70,
    filler_score: 60,
    structure_score: 50,
    wpm: 140,
    filler_count: 3,
  };
}

describe("recentTrend", () => {
  it("compares the latest five with the five before", () => {
    const chron = [50, 50, 50, 50, 50, 60, 60, 60, 60, 60].map((v, i) => session(i, v));
    expect(recentTrend(chron)).toEqual({ recent: 60, delta: 10 });
    expect(recentTrend(chron.slice(0, 3)).delta).toBeNull();
  });
});

describe("History", () => {
  it("filters every view by date range and type", async () => {
    const sessions = [session(1, 80), session(2, 70, "debate"), session(3, 60, "practice", 45)];
    mockFetch({ "GET /api/auth/me": USER, "GET /api/sessions": sessions });
    renderApp(
      <Routes>
        <Route path="/history" element={<History />} />
      </Routes>,
      { route: "/history", token: "tok" },
    );
    const summary = await screen.findByRole("region", { name: "Summary" });
    expect(within(summary).getByText("Sessions").nextSibling).toHaveTextContent("2"); // 45-day-old one is outside 30 days
    expect(screen.getAllByRole("row")).toHaveLength(3);

    await userEvent.selectOptions(screen.getByLabelText("Date range"), "All time");
    expect(within(summary).getByText("Sessions").nextSibling).toHaveTextContent("3");

    await userEvent.selectOptions(screen.getByLabelText("Type"), "debate");
    expect(screen.getAllByRole("row")).toHaveLength(2);
    expect(screen.getByText("Complete one more session in this range to see a trend.")).toBeInTheDocument();
  });

  it("shows an empty state with no sessions", async () => {
    mockFetch({ "GET /api/auth/me": USER, "GET /api/sessions": [] });
    renderApp(
      <Routes>
        <Route path="/history" element={<History />} />
      </Routes>,
      { route: "/history", token: "tok" },
    );
    expect(await screen.findByText("No sessions yet")).toBeInTheDocument();
  });
});

describe("recentTrend with a partial prior window", () => {
  it("doesn't compare against fewer than five earlier sessions", () => {
    const chron = [20, 60, 60, 60, 60, 60].map((v, i) => session(i, v));
    expect(recentTrend(chron)).toEqual({ recent: 60, delta: null });
  });
});
