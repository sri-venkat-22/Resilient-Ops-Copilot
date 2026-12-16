import { test, expect, type Page } from "@playwright/test";
import { readFile } from "node:fs/promises";

async function signIn(page: Page, role = "operator") {
  await page.goto("./");
  await page.getByPlaceholder("Enter username").fill(role);
  await page.getByPlaceholder("Enter password").fill("playwright-only");
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page.getByRole("heading", { name: "Dashboard" })).toBeVisible();
}
async function inspect(page: Page) {
  await page.getByRole("link", { name: "Scenario catalog" }).click();
  await expect(
    page.getByRole("button", { name: "Inspect", exact: true }),
  ).toHaveCount(20);
  await page.getByRole("button", { name: "Table view" }).click();
  await expect(page.locator("tbody tr")).toHaveCount(20);
  await page.getByPlaceholder("Search scenarios or jobs").fill("SC-01");
  await page.locator("tbody button.link").click();
  await expect(page.getByRole("dialog")).toContainText(
    "exchange-trades.csv missing",
  );
  await page.getByRole("button", { name: "Logs", exact: true }).click();
  await expect(page.getByRole("dialog")).toContainText("1240 pending trades");
  await page.getByRole("dialog").getByText("Simulate").click();
}
async function start(page: Page) {
  await page.getByRole("button", { name: "Start simulation" }).click();
  await page.waitForURL(/live\//);
  await expect(page.locator(".step").first()).toBeVisible();
}
async function exportsFor(page: Page, count: number) {
  await page.waitForURL(/\/(evaluations|comparison)\/[0-9a-f-]+$/);
  await expect(page.locator("main .badge.completed")).toBeVisible({
    timeout: 110000,
  });
  for (const kind of ["JSON", "CSV"]) {
    const pending = page.waitForEvent("download");
    await page.getByText("Export " + kind).click();
    const file = await pending;
    const body = await readFile(await file.path(), "utf8");
    if (kind === "JSON") expect(JSON.parse(body).results).toHaveLength(count);
    else expect(body).toContain("latency_ms");
  }
}
test("catalog, retry, session refresh, approval, settlement, replay and trace", async ({
  page,
}) => {
  await signIn(page);
  await inspect(page);
  await page.getByLabel("Execution mode").selectOption("");
  await page.getByLabel("Targeted fault").selectOption("timeout");
  await start(page);
  await page.reload();
  await expect(
    page.getByRole("button", { name: "Approve recovery" }),
  ).toBeVisible();
  await expect(
    page.locator(".graph .step").filter({ hasText: "Human approval" }),
  ).toBeVisible();
  await page.getByRole("button", { name: "Errors" }).click();
  await expect(page.locator("main section").last()).toContainText("timeout");
  await page.getByRole("button", { name: "Approve recovery" }).click();
  await expect(page.getByText("1,240 / 1,240 trades settled")).toBeVisible();
  await expect(page.getByText("Settlement verified")).toBeVisible();
  await page
    .locator("summary")
    .filter({ hasText: "Execution receipt" })
    .click();
  await expect(page.locator("details[open]").first()).toContainText(
    "succeeded",
  );
  await page.getByRole("button", { name: "Replay", exact: true }).click();
  await expect(page.getByRole("button", { name: "Pause" })).toBeVisible();
  await page.getByLabel("Replay position").press("End");
  await page.getByText("View trace").click();
  await expect(page.locator(".waterfall").first()).toBeVisible();
});
test("auditor can inspect the catalog but cannot launch or access exchanges", async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await signIn(page, "auditor");
  await page.getByLabel("Toggle navigation").click();
  await page.getByText("Scenario catalog", { exact: true }).click();
  await expect(page.getByText("Simulate", { exact: true })).toHaveCount(0);
  await expect(page.locator(".cards")).toHaveCount(8);
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(
    390,
  );
  await page.getByRole("button", { name: "Switch theme" }).click();
  await page.reload();
  await expect(page.locator("html")).toHaveClass("dark");
  const res = await page.request.get("/api/v1/runs");
  const [run] = await res.json();
  if (run)
    expect(
      (
        await page.request.get("/api/v1/runs/" + run.run_id + "/llm-exchanges")
      ).status(),
    ).toBe(403);
  await page.getByLabel("Toggle navigation").click();
  await page.getByLabel("Sign out").click();
  await expect(page.getByPlaceholder("Enter username")).toBeVisible();
});
test("isolated deterministic evaluation and exports", async ({ page }) => {
  await signIn(page);
  const before = await (await page.request.get("/api/v1/runs")).json();
  await page.getByText("Evaluations", { exact: true }).click();
  await page.getByLabel("Scope").selectOption("");
  await page.getByRole("button", { name: "Start evaluation" }).click();
  await exportsFor(page, 20);
  await expect(page.getByText("20 / 20", { exact: true })).toBeVisible();
  expect(await (await page.request.get("/api/v1/runs")).json()).toEqual(before);
});
test("live Qwen, wire capture, verified memory, comparison and report exports", async ({
  page,
}) => {
  test.skip(
    process.env.LIVE_OLLAMA !== "1",
    "Requires both Qwen models and MiniLM",
  );
  test.setTimeout(360000);
  await signIn(page);
  await inspect(page);
  await page.getByLabel("Execution mode").selectOption("qwen2.5:3b");
  await page.getByLabel("Targeted fault").selectOption("temporary");
  await page.getByLabel("Capture LLM exchange").check();
  await start(page);
  await expect(page.getByText("Approve recovery")).toBeVisible({
    timeout: 125000,
  });
  const rid = page.url().split("/").pop();
  await page.locator("main").getByText("AI inspector").click();
  await expect(page.getByText("System prompt", { exact: true })).toBeVisible();
  const [attempt] = await (
    await page.request.get("/api/v1/runs/" + rid + "/llm-exchanges")
  ).json();
  const p = attempt.payload;
  expect(
    JSON.parse(p.request_json).messages.map(
      (m: { content: string }) => m.content,
    ),
  ).toEqual([p.system_prompt, p.user_prompt]);
  expect(JSON.parse(p.response_json).message.content).toBe(p.raw_response);
  for (const tab of [
    "User prompt",
    "Retrieved memory",
    "Request JSON",
    "Response schema",
    "Raw response",
    "Response JSON",
    "Parsed findings",
    "Validation",
    "Performance",
  ]) {
    await page.getByRole("button", { name: tab, exact: true }).click();
    await expect(page.locator("pre")).toBeVisible();
  }
  await page.getByText("Return to simulation").click();
  await page.getByText("Approve recovery").click();
  await expect(page.getByText("Settlement verified")).toBeVisible();
  await page.getByText("Run again").click();
  await page
    .getByRole("combobox", { name: "Scenario", exact: true })
    .selectOption("SC-20");
  await page.getByLabel("Execution mode").selectOption("qwen2.5:3b");
  await start(page);
  await expect(page.getByText("Approve recovery")).toBeVisible({
    timeout: 125000,
  });
  await expect(page.locator(".graph .step:visible")).toHaveCount(10);
  await expect(page.locator(".react-flow__edge-path")).toHaveCount(9);
  await page
    .locator("main a")
    .filter({ hasText: /^Memory$/ })
    .click();
  await expect(
    page.getByText("Included", { exact: true }).first(),
  ).toBeVisible();
  await expect(page.getByText("SC-20 • Retrieved context")).toBeVisible();
  await expect(
    page
      .locator("section")
      .filter({ hasText: "Included" })
      .locator('a[href="#/live/' + rid + '"]'),
  ).toHaveCount(1);
  await page.getByText("Return to simulation").click();
  await page.getByText("Reject", { exact: true }).click();
  await expect(
    page
      .locator("section.panel")
      .first()
      .getByRole("heading", { name: "Rejected" }),
  ).toBeVisible();
  await page.getByRole("link", { name: "Model comparison" }).click();
  await page.getByText("Start evaluation").click();
  await exportsFor(page, 2);
  await expect(page.locator("th").filter({ hasText: "qwen2.5" })).toHaveCount(
    2,
  );
});

test("EventSource reconnects with the last event ID and recovers the checkpoint", async ({
  page,
}) => {
  await signIn(page);
  let sent = 0;
  let resumed: string | undefined;
  await page.route("**/api/v1/runs/*/stream*", async (route) => {
    const req = route.request();
    if (sent) {
      resumed =
        new URL(req.url()).searchParams.get("after") ||
        req.headers()["last-event-id"];
      await route.continue();
      return;
    }
    const endpoint = req.url().replace("/stream", "/events");
    await expect
      .poll(async () =>
        (await page.request.get(endpoint)).json().then((rows) => rows.length),
      )
      .toBeGreaterThan(0);
    const [first] = await (await page.request.get(endpoint)).json();
    sent = first.id;
    await route.fulfill({
      contentType: "text/event-stream",
      body:
        "retry: 100\nid: " + sent + "\ndata: " + JSON.stringify(first) + "\n\n",
    });
  });
  await page.getByText("New simulation").click();
  await page.getByLabel("Execution mode").selectOption("");
  await page.getByLabel("Targeted fault").selectOption("interrupt");
  await start(page);
  await expect.poll(() => sent > 0 && resumed === String(sent)).toBe(true);
  await page.getByRole("button", { name: "Checkpoints" }).click();
  await expect(page.locator("main section").last()).toContainText(
    "Worker interrupted",
  );
  await expect(page.locator("main section").last()).toContainText(
    "Checkpoint resumed",
  );
  await expect(
    page.getByRole("button", { name: "Approve recovery" }),
  ).toBeVisible();
});

test("a lost launch response can be retried without a duplicate incident", async ({
  page,
}) => {
  await signIn(page);
  const keys: string[] = [];
  const before = await (await page.request.get("/api/v1/runs")).json();
  await page.route("**/api/v1/runs", async (route) => {
    if (route.request().method() !== "POST") return route.continue();
    keys.push(route.request().headers()["idempotency-key"]);
    if (keys.length === 1) {
      const result = await route.fetch();
      expect(result.status()).toBe(202);
      await route.abort("failed");
    } else await route.continue();
  });
  await page.getByText("New simulation").click();
  await page.getByLabel("Execution mode").selectOption("");
  await page.getByLabel("Targeted fault").selectOption("changed");
  await page.getByText("Start simulation").click();
  await expect(page.getByRole("dialog").getByRole("alert")).toBeVisible();
  await start(page);
  expect(keys).toHaveLength(2);
  expect(keys[0]).toBeTruthy();
  expect(keys[1]).toBe(keys[0]);
  await page.getByText("Approve recovery").click();
  await expect(
    page.getByText(/Live prerequisites changed/).first(),
  ).toBeVisible();
  await expect(
    page.locator(".step").filter({ hasText: "Execute recovery" }),
  ).toHaveCount(0);
  const after = await (await page.request.get("/api/v1/runs")).json();
  expect(after.length).toBe(before.length + 1);
  const detail = await (
    await page.request.get("/api/v1/runs/" + after[0].run_id)
  ).json();
  expect(detail.receipts).toHaveLength(0);
  expect(detail.decisions).toHaveLength(1);
});
test("mobile defaults, disabled healing, fault escalation, and history", async ({
  page,
}) => {
  await page.setViewportSize({ width: 360, height: 780 });
  await signIn(page);
  await page.getByLabel("Toggle navigation").click();
  await page.getByRole("link", { name: "Settings", exact: true }).click();
  await page.getByLabel("Execution mode").selectOption("");
  await page.getByLabel("Targeted fault").selectOption("timeout");
  await page.getByRole("checkbox", { name: "Self-healing" }).uncheck();
  await page.getByLabel("Random seed").fill("71");
  await page.getByText("Save defaults").click();
  await page.getByText("Configure simulation").click();
  const dialog = page.getByRole("dialog");
  await expect(dialog.getByLabel("Random seed")).toHaveValue("71");
  await expect(dialog.getByLabel("Maximum read attempts")).toHaveValue("1");
  await start(page);
  await expect(page.getByText(/exhausted its 1-attempt/).first()).toBeVisible();
  await expect(page.getByText("Approve recovery")).toHaveCount(0);
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(
    360,
  );
  await page.getByText("View report").click();
  await expect(page.locator("details[open] pre").first()).toContainText(
    "escalated",
  );
  await page.getByLabel("Toggle navigation").click();
  await page.getByText("Run history", { exact: true }).click();
  await page.getByLabel("Run status").selectOption("escalated");
  await expect(page.locator("tbody .badge").first()).toHaveText("Escalated");
});
test("bounded reads recover the original SC-01 timeouts and wait for approval", async ({
  page,
}) => {
  await signIn(page);
  await page.getByText("Evaluations", { exact: true }).click();
  await page.getByLabel("Evaluation mode").selectOption("matrix");
  await expect(page.getByLabel("Read policy")).toHaveValue("bounded");
  await page.getByLabel("Read policy").selectOption("linked");
  await expect(
    page.getByText(/B and D also disable read retries/),
  ).toBeVisible();
  await page.getByRole("link", { name: "Dashboard" }).click();
  await page.getByText("New simulation").click();
  await page.getByLabel("Execution mode").selectOption("");
  await page.getByRole("checkbox", { name: "Self-healing" }).uncheck();
  await page.getByLabel("Read retries").selectOption("on");
  await expect(page.getByLabel("Maximum read attempts")).toHaveValue("6");
  await page.getByLabel("Random seed").fill("42");
  const rate = page.getByRole("slider", { name: /Random tool faults/ });
  await rate.press("Home");
  for (let i = 0; i < 3; i++) await rate.press("PageUp");
  await expect(rate).toHaveValue("30");
  await start(page);
  await expect(page.getByText("Approve recovery")).toBeVisible();
  const endpoint = "/api/v1/runs/" + page.url().split("/").pop();
  const pending = await (await page.request.get(endpoint)).json();
  expect(pending.config).toMatchObject({
    healing: false,
    retry_reads: true,
    fault_rate: 0.3,
    seed: 42,
  });
  expect(pending.receipts).toHaveLength(0);
  const tools = await (await page.request.get(endpoint + "/tools")).json();
  expect(
    tools.filter(
      (a: { data: { outcome: string } }) => a.data.outcome === "timeout",
    ),
  ).toHaveLength(5);
  await page.getByText("Approve recovery").click();
  await expect(page.getByText("Settlement verified")).toBeVisible();
  const result = await (await page.request.get(endpoint)).json();
  expect(result.receipts).toHaveLength(1);
  expect(result.decisions).toHaveLength(1);
  expect(result.snapshot.settlement.settled).toBe(1240);
});
test("live fallback opens the matching raw response and records only one write", async ({
  page,
}) => {
  test.skip(process.env.LIVE_OLLAMA !== "1", "Requires Qwen");
  test.setTimeout(220000);
  await signIn(page);
  await page.getByText("New simulation").click();
  await page.getByLabel("Fallback model").selectOption("qwen2.5:3b");
  await expect(page.getByLabel("Execution mode")).toHaveValue("qwen2.5:1.5b");
  await page.getByLabel("Targeted fault").selectOption("unavailable");
  await page.getByLabel("Capture LLM exchange").check();
  await start(page);
  await expect(page.getByText("Approve recovery")).toBeVisible({
    timeout: 125000,
  });
  await page.locator(".step").filter({ hasText: "Fallback model" }).click();
  await page.getByRole("link", { name: "Raw response" }).click();
  await expect(page.getByLabel("Model attempt")).toHaveValue("1");
  await expect(page.locator("pre")).toContainText("rerun_job");
  await page.getByRole("button", { name: "Show raw" }).click();
  const pending = page.waitForEvent("download");
  await page.getByRole("button", { name: "Download" }).click();
  const download = await pending;
  expect(await readFile(await download.path(), "utf8")).toBe(
    await page.locator("pre").textContent(),
  );
  await page.getByLabel("Model attempt").selectOption("0");
  await expect(page.getByText(/synthetic fault before/)).toBeVisible();
  await page.getByText("Return to simulation").click();
  await page.getByText("Approve recovery").click();
  await expect(page.getByText("Settlement verified")).toBeVisible();
  await page.getByText("View trace").click();
  await expect(
    page.locator(".waterfall").filter({ hasText: "rerun_job" }),
  ).toHaveCount(1);
});
