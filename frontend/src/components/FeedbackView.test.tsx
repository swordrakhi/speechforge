import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";

import { FEEDBACK } from "../test/fixtures";
import { FeedbackView } from "./FeedbackView";

describe("FeedbackView", () => {
  it("leads with the overall score and lists the three sub-scores as meters", () => {
    render(<FeedbackView feedback={FEEDBACK} clientLatencyMs={812} />);
    const scores = screen.getByRole("region", { name: "Scores" });
    expect(within(scores).getByText("72")).toBeInTheDocument();
    expect(within(scores).getByText("Strong")).toBeInTheDocument();
    const meters = within(scores).getAllByRole("meter");
    expect(meters.map((m) => [m.getAttribute("aria-label"), m.getAttribute("aria-valuenow")])).toEqual([
      ["Pacing", "81"],
      ["Filler words", "64"],
      ["Argument structure", "70"],
    ]);
    expect(screen.getByText("Feedback in 812 ms after you stopped")).toBeInTheDocument();
  });

  it("shows tips with a text label, not colour alone", () => {
    render(<FeedbackView feedback={FEEDBACK} />);
    expect(screen.getByText("Work on this:")).toBeInTheDocument();
    expect(screen.getByText("Nice work:")).toBeInTheDocument();
  });

  it("highlights fillers and flags unsupported claims in the transcript", async () => {
    render(<FeedbackView feedback={FEEDBACK} />);
    const mark = document.querySelector("mark");
    expect(mark).toHaveTextContent("Um (filler)");
    expect(screen.getAllByText(/needs evidence/)).toHaveLength(1);
    await userEvent.click(screen.getByLabelText("Highlight fillers"));
    expect(document.querySelector("mark")).toBeNull();
  });
});
