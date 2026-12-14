import { test, expect } from "@playwright/test";

test("painéis Full HD, histórico e troca de abas", async ({
  page,
  context,
}, info) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await page.goto("/");
  await expect(page.getByText("Servidor local")).toBeVisible();
  const catalog = await (await page.request.get("/api/library")).json();
  if (catalog.flights.length) {
    await expect(page.getByText("Histórico", { exact: true })).toBeVisible();
    const pos = page.getByRole("slider");
    await pos.fill("0");
    await page.getByLabel("Reproduzir").click();
    await expect.poll(() => pos.inputValue()).not.toBe("0");
    if (await page.getByLabel("Pausar").isVisible())
      await page.getByLabel("Pausar").click();
    await page.reload();
    await expect(pos).toBeVisible();
  }
  const second = await context.newPage();
  await second.goto("/");
  await expect(second.getByText("Servidor local")).toBeVisible();
  await second.close();
  for (const [i, name] of [
    "Voo",
    "Missões",
    "Engenharia",
    "Contratos",
    "Pilotagem",
  ].entries()) {
    await page.getByRole("navigation").getByText(name, { exact: true }).click();
    if (i === 4) {
      await expect(
        page.getByText("MONITORAMENTO", { exact: true }),
      ).toBeVisible();
      await expect(page.getByText("Armar controle")).toBeDisabled();
    }
    if (i === 1) await expect(page.locator("article h1").first()).toBeVisible();
    if (i === 2) {
      const inspection = await page.request.get("/api/inspection");
      expect(inspection.ok()).toBeTruthy();
      if ((await inspection.json()).latest)
        await expect(page.locator(".intel .warn").first()).toContainText(
          "Histórico",
        );
    }
    if (i === 2 && catalog.flights.length)
      await expect(page.locator(".compare").first()).toContainText("amostras");
    await expect(page.locator("h1").first()).toBeVisible();
    expect(
      await page.evaluate(() => document.body.scrollWidth),
    ).toBeLessThanOrEqual(1920);
    await page.screenshot({ path: info.outputPath("screen" + i + ".png") });
  }
  await page.setViewportSize({ width: 390, height: 844 });
  for (const name of [
    "Voo",
    "Missões",
    "Engenharia",
    "Contratos",
    "Pilotagem",
  ]) {
    await page.getByRole("navigation").getByText(name, { exact: true }).click();
    expect(
      await page.evaluate(() => document.body.scrollWidth),
    ).toBeLessThanOrEqual(390);
  }
  expect(errors).toEqual([]);
});

test("reconexão do navegador e qualidade dos sinais", async ({ page }) => {
  let connections = 0;
  await page.routeWebSocket("**/api/live", (ws) => {
    connections++;
    ws.send(
      JSON.stringify({
        seq: connections,
        running: true,
        recording: true,
        status: "Conectado",
        events: [],
        row: {
          session: "teste",
          mission: "ASA-999",
          ut: connections,
          met: 0,
          speed: "nan",
          thrust: 0,
          mass: null,
          throttle: 0.5,
        },
      }),
    );
    if (connections === 1) setTimeout(() => ws.close(), 250);
  });
  await page.goto("/");
  await expect.poll(() => connections).toBeGreaterThanOrEqual(2);
  await expect(page.getByText("Ao vivo", { exact: true })).toBeVisible();
  await expect(page.getByText("Inválido").first()).toBeVisible();
  await expect(page.getByText("ASA-999", { exact: true })).toBeVisible();
  await expect(
    page.locator(".value").filter({ hasText: "Potência comandada" }),
  ).toContainText("50,00");
  await expect(
    page.locator(".value").filter({ hasText: "Massa" }),
  ).toContainText("N/D");
  await expect(
    page.locator(".value").filter({ hasText: "Empuxo" }).first(),
  ).toContainText("0,00");
});
