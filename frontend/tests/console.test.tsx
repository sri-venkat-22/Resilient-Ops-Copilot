import { afterEach, describe, test, expect, vi } from "vitest";
import { cleanup, render, fireEvent, screen } from "@testing-library/react";
import { Badge, NewRun, Tabs, State } from "@/components/shared";
import { useUI } from "@/api/client";
import { defaults } from "@/features/config";
import { replayStatus, stages } from "@/features/live";
import type { Detail, EventRow } from "@/features/run";
import { csv, summarize } from "@/features/bench";
afterEach(() => {
  cleanup();
  localStorage.clear();
  useUI.setState({ user: null, launch: "" });
});
test("role-aware launch, status and tabs", () => {
  const user = { username: "night", csrf: "x", role: "auditor" as const };
  useUI.setState({ user });
  const view = render(<NewRun />);
  expect(screen.queryByText("New simulation")).toBeNull();
  useUI.setState({ user: { ...user, role: "operator" } });
  view.rerender(<NewRun />);
  fireEvent.click(screen.getByText("New simulation"));
  expect(useUI.getState().launch).toBe("SC-01");
  const set = vi.fn();
  render(
    <>
      <Badge status="awaiting_approval" />
      <Tabs value="Logs" items={["Logs", "History"]} set={set} />
    </>,
  );
  expect(screen.getByText("Awaiting approval")).toBeTruthy();
  fireEvent.click(screen.getByText("History"));
  expect(set).toHaveBeenCalledWith("History");
});
test("retry and empty states are explicit", () => {
  const retry = vi.fn();
  const view = render(
    <State error={new Error("Disconnected")} retry={retry} />,
  );
  fireEvent.click(screen.getByText("Retry"));
  expect(retry).toHaveBeenCalled();
  view.rerender(<State empty="No attempts yet" />);
  expect(screen.getByRole("status").textContent).toContain("No attempts");
});
describe("workflow projection", () => {
  const run = {
    config: { console: true, model: "qwen2.5:3b", memory: true },
  } as Detail;
  const rows = (...pairs: [string, object][]) =>
    pairs.map(
      ([kind, data], id) =>
        ({ id, kind, data, at: "", trace_id: "" }) as EventRow,
    );
  test("shows failed attempts separately from a successful fallback", () => {
    const events = rows(
      ["model_started", { stage: "primary" }],
      ["model_completed", { stage: "primary", outcome: "transient" }],
      ["model_started", { stage: "fallback" }],
      ["model_completed", { stage: "fallback", outcome: "ok" }],
    );
    const steps = stages(run, events, "awaiting_approval");
    expect(
      steps.filter((s) => s.name === "diagnose").map((s) => s.state),
    ).toEqual(["failed", "ok"]);
    expect(steps.find((s) => s.name === "approval")?.state).toBe("pending");
  });
  test("blocked writes never show execution or verification", () => {
    const steps = stages(
      run,
      rows(
        ["decision", { choice: "approve" }],
        ["prerequisites_checked", { passed: false }],
      ),
      "escalated",
    );
    expect(steps.find((s) => s.name === "recheck")?.state).toBe("failed");
    expect(steps.some((s) => ["execute", "verify"].includes(s.name))).toBe(
      false,
    );
  });
});
test("comparison uses nearest rank percentiles and CSV escapes nested JSON", () => {
  const rows = Array.from({ length: 20 }, (_, i) => ({
    variant: "A",
    passed: i < 15,
    latency_ms: i + 1,
    summary: 'a, "b"',
  })) as Parameters<typeof summarize>[0];
  const [group] = summarize(rows);
  expect(group.accuracy).toBe(75);
  expect(group.metrics.P95).toBe("19.0 ms");
  expect(csv(rows)).toContain('"a, ""b"""');
});
test("replay never turns a rejection into an execution", () => {
  const event = (kind: string, data: object = {}) =>
    ({ kind, data }) as EventRow;
  expect(replayStatus([])).toBe("queued");
  const pending = [event("awaiting_approval")];
  expect(replayStatus(pending)).toBe("awaiting_approval");
  expect(
    replayStatus([...pending, event("decision", { choice: "reject" })]),
  ).toBe("rejected");
  const approved = [...pending, event("decision", { choice: "approve" })];
  expect(replayStatus(approved)).toBe("executing");
  expect(replayStatus([...approved, event("resume_batch")])).toBe("verifying");
  expect(
    replayStatus([...approved, event("rerun_on_standby"), event("resolved")]),
  ).toBe("resolved");
});
test("read-only and skipped-model traces do not invent actions", () => {
  const r = { config: { console: true, model: "qwen2.5:3b" } } as Detail;
  const rows = [
    { kind: "model_completed", data: { stage: "primary", outcome: "skipped" } },
    { kind: "model_started", data: { stage: "fallback" } },
    { kind: "model_completed", data: { stage: "fallback", outcome: "ok" } },
    { kind: "read_runbook", data: {} },
    { kind: "stage_completed", data: { stage: "propose" } },
    { kind: "resolved", data: {} },
  ] as EventRow[];
  const projection = stages(r, rows, "resolved");
  expect(projection.map((s) => s.label)).toEqual([
    "AI diagnosis",
    "Fallback model",
    "Validate prerequisites",
    "Resolved",
  ]);
  expect(projection.map((s) => s.state)).toEqual(["failed", "ok", "ok", "ok"]);
});
test("settings tolerate obsolete data and capture stays opt-in", () => {
  const models = {
    available: ["qwen2.5:3b", "qwen2.5:1.5b"],
    memory: true,
  } as Parameters<typeof defaults>[0];
  localStorage.opsDefaults = "{";
  const base = defaults(models);
  expect(base.model).toEqual("qwen2.5:3b");
  localStorage.opsDefaults = JSON.stringify({
    ...base,
    seed: 155,
    capture: true,
    fallback: base.model,
  });
  expect(defaults(models)).toEqual({ ...base, seed: 155 });
  localStorage.opsDefaults = JSON.stringify({ ...base, read_attempts: 0 });
  expect(defaults(models)).toEqual(base);
});
test("evaluation summaries include context usage and CSV preserves all variant columns", () => {
  const input = [
    {
      variant: "alpha",
      input_tokens: 500,
      input_budget: 2000,
      latency_ms: 1,
      summary: " =formula",
    },
    {
      variant: "alpha",
      input_tokens: 1000,
      input_budget: 4000,
      latency_ms: 5,
      extra: "more",
    },
  ] as unknown as Parameters<typeof summarize>[0];
  expect(summarize(input)[0].metrics["Context utilization"]).toBe("25.0%");
  expect(csv(input)).toContain(",extra");
  expect(csv(input)).toContain(`"' =formula"`);
});
test("reports distinguish bounded reads from the original single-attempt control", () => {
  const disabled = {
    variant: "D",
    model: "qwen2.5:3b",
    healing: false,
    latency_ms: 12,
  };
  const metrics = (settings: object) =>
    summarize([settings] as Parameters<typeof summarize>[0])[0].metrics;
  expect(metrics(disabled)["Read attempt limit"]).toBe(1);
  const bounded = metrics({ ...disabled, read_limit: 6 });
  expect(bounded["Model recovery"]).toBe("Off");
  expect(bounded["Read attempt limit"]).toBe(6);
});
