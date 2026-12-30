import { test } from "node:test";
import assert from "node:assert/strict";
import { chromium } from "playwright-core";

test("built dashboard: browser lifecycle, accessibility, responsive layout and real local API", { timeout: 120000 }, async () => {
  const executablePath = process.env.SPAWNREADY_CHROME;
  assert.ok(executablePath, "A reviewed runner-installed Chrome binary is required");
  const origin = "http://127.0.0.1:4173";
  const browser = await chromium.launch({ executablePath, headless: true });
  try {
    const context = await browser.newContext({ viewport: { width: 1280, height: 900 }, serviceWorkers: "block" });
    await context.route("**/*", route => new URL(route.request().url()).origin === origin ? route.continue() : route.abort());
    const page = await context.newPage();
    const errors: string[] = [];
    page.on("pageerror", error => errors.push(error.message));
    await page.goto(origin);
    await page.getByRole("heading", { name: "Workspace console" }).waitFor();
    await page.getByRole("heading", { name: "No workspace selected" }).waitFor();
    assert.equal(await page.getByText("Local simulation · No AWS operations").count(), 1);
    await page.keyboard.press("Tab");
    assert.equal(await page.evaluate(() => document.activeElement?.id), "workspace-id");
    const id = page.getByLabel("Existing workspace ID");
    await id.fill("missing-workspace");
    await page.getByRole("button", {name:"Open", exact:true}).click();
    await page.getByRole("alert").filter({hasText:"Workspace not found"}).waitFor();
    const input = page.getByLabel("Blueprint JSON");
    await input.fill("not JSON");
    await page.getByRole("button", {name:"Create simulated workspace"}).click();
    await page.getByRole("alert").filter({hasText:"Blueprint is not valid JSON"}).waitFor();
    await page.getByRole("button", {name:"Reset example"}).click();
    const blueprint=JSON.parse(await input.inputValue());
    const longName="application-"+"a".repeat(20);
    blueprint.name="workspace-"+"z".repeat(22);
    blueprint.nodes[0].name=longName;
    for (const check of blueprint.checks) {
      if (check.from==="application") check.from=longName;
      if (check.to==="application") check.to=longName;
    }
    blueprint.connections=[];
    await input.fill(JSON.stringify(blueprint));
    await page.getByRole("button", {name:"Create simulated workspace"}).click();
    await page.getByRole("heading", {name:blueprint.name}).waitFor();
    await page.getByRole("heading", {name:"Intended topology"}).waitFor();
    assert.equal(await page.getByText("not recorded", {exact:true}).count(), 2);
    assert.equal(await page.getByText("No allowed connections.").count(), 1);
    for (const action of ["plan","start"]) {
      await page.getByRole("button", {name:"Queue "+action,exact:true}).click();
      await page.locator(".job strong").filter({hasText:"queued"}).waitFor();
      await page.getByRole("button", {name:"Run queued job"}).click();
      await page.locator(".job strong").filter({hasText:action==="plan"?"succeeded":"failed"}).waitFor();
    }
    await page.locator(".tag").filter({hasText:"cleanup pending"}).waitFor();
    assert.equal(await page.locator(".outcome.failed").count(),1);
    assert.equal(await page.locator(".outcome.passed").count(),1);
    await page.getByRole("heading", {name:"Simulated lifecycle events"}).waitFor();
    await page.setViewportSize({width:375,height:812});
    const size=await page.evaluate(()=>({content:document.documentElement.scrollWidth,viewport:window.innerWidth}));
    assert.ok(size.content<=size.viewport+1, JSON.stringify(size));
    assert.equal(await page.getByRole("status").getAttribute("aria-live"), "polite");
    const jobId=await page.locator(".job code").innerText();
    const savedId=await id.inputValue();
    await page.reload();
    await page.getByLabel("Existing workspace ID").fill(savedId);
    await page.getByRole("button",{name:"Open",exact:true}).click();
    await page.getByRole("heading",{name:blueprint.name}).waitFor();
    await page.getByLabel("Inspect or resume existing job by ID").fill(jobId);
    await page.getByRole("button",{name:"Load job"}).click();
    await page.locator(".job strong").filter({hasText:"start · failed"}).waitFor();
    await page.getByRole("button",{name:"Queue end",exact:true}).click();
    await page.getByRole("button",{name:"Run queued job"}).click();
    await page.locator(".tag").filter({hasText:"ended"}).waitFor();
    await page.getByText("0 nodes",{exact:true}).waitFor();
    assert.deepEqual(errors,[]);
    await context.close();
  } finally { await browser.close(); }
});
