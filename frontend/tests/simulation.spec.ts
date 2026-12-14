import { test, expect } from "@playwright/test";
test("Simulação offline, recuperação e comparação com histórico", async ({
  page,
}, info) => {
  const index = await (await page.request.get("/api/forecasts")).json();
  await page.goto("/");
  await page.getByText("Engenharia", { exact: true }).click();
  for (const label of [
    "Corpos celestes",
    "Veículo",
    "Propulsão",
    "Estágios",
    "Segurança",
    "Análise de voo",
    "Simulação",
  ]) {
    const button = page.locator(".subtabs").getByText(label, { exact: true });
    await button.click();
    await expect(button).toHaveAttribute("aria-pressed", "true");
  }
  await expect(page.getByText(/Simulação offline/)).toBeVisible();
  if (!index.profiles.length) {
    await expect(page.getByText(/Sem perfil registrado/)).toBeVisible();
    return;
  }
  await page.getByLabel("Cenário").selectOption("inclined");
  await expect(page.getByLabel(/Desvio da vertical/)).toBeVisible();
  await page.getByLabel("Cenário").selectOption("orbit");
  await expect(page.getByLabel(/Usar velocidade circular/)).toBeVisible();
  await page.getByLabel("Cenário").selectOption("vertical");
  await page.screenshot({ path: info.outputPath("screen7.png") });
  if (index.runs.length) {
    const uid = index.runs[0].id;
    const stored = await (
      await page.request.get("/api/forecasts/" + uid)
    ).json();
    await page.route("**/api/forecasts", (r) =>
      r.request().method() === "POST"
        ? r.fulfill({ json: stored })
        : r.continue(),
    );
    await page.getByText("Calcular e salvar", { exact: true }).click();
    await expect(page.locator(".sim")).toContainText(uid);
    await page.getByLabel("Previsão A", { exact: true }).selectOption("");
    await page.getByLabel("Previsão A", { exact: true }).selectOption(uid);
    await expect(page.locator(".sim")).toContainText(uid);
    await expect(page.locator(".sim .plot > svg")).toHaveCount(8);
    await page.getByLabel("Comparar com B").selectOption(uid);
    await expect(page.getByText(/B · previsão salva/)).toBeVisible();
    const flight = page
      .locator('.sim option[value^="csv:"]')
      .filter({ hasText: "3092" });
    if (await flight.count()) {
      await page
        .getByLabel("Comparar com B")
        .selectOption((await flight.first().getAttribute("value"))!);
      await expect(page.getByText(/B · voo histórico/)).toBeVisible();
      await expect(
        page.locator(".sim .plot").first().locator('path[stroke="#ffbf60"]'),
      ).toHaveCount(1);
    }
    await page.locator(".sim .intel").nth(1).scrollIntoViewIfNeeded();
    await page.screenshot({ path: info.outputPath("screen8.png") });
  }
  await page.setViewportSize({ width: 390, height: 844 });
  expect(
    await page.evaluate(() => document.body.scrollWidth),
  ).toBeLessThanOrEqual(390);
});
