import { test, expect } from "@playwright/test";
test("Simulação offline, recuperação e comparação com histórico", async ({
  page,
}, info) => {
  test.setTimeout(90000);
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
      await expect(page.getByText(/B · voo histórico/)).toBeVisible({
        timeout: 15000,
      });
      await expect(
        page.locator(".sim .plot").first().locator('path[stroke="#ffbf60"]'),
      ).toHaveCount(1);
    }
    const actual = page
      .locator('.sim option[value^="csv:"]')
      .filter({ hasText: "687d7a" });
    const original = "116f1435ace14ab59eaecbbcf86ab128";
    if (
      (await actual.count()) &&
      index.runs.some((r: { id: string }) => r.id === original)
    ) {
      await page
        .getByLabel("Previsão A", { exact: true })
        .selectOption(original);
      await page
        .getByLabel("Comparar com B")
        .selectOption((await actual.first().getAttribute("value"))!);
      await expect(page.locator(".match")).toContainText("517 pares", {
        timeout: 15000,
      });
      await expect(page.locator(".match")).toContainText("Fora");
      await page
        .getByLabel("Limite dynamic_pressure", { exact: true })
        .fill("25");
      await expect(
        page.locator(".match td").filter({ hasText: "Fora" }),
      ).toHaveCount(0);
      await expect(
        page.locator(".sim .plot").last().locator('path[stroke="#ffbf60"]'),
      ).toHaveAttribute("d", /L/);
      await page.getByText(/Resíduos · viés/).click();
      await page.getByLabel("MET final (s)").fill("30");
      await page.getByText("Aplicar intervalo").click();
      await expect(page.locator(".match h3").first()).toContainText("30 s", {
        timeout: 15000,
      });
    }
    await page.locator(".sim .intel").nth(1).scrollIntoViewIfNeeded();
    await page.screenshot({ path: info.outputPath("screen8.png") });
  }
  await page.setViewportSize({ width: 390, height: 844 });
  expect(
    await page.evaluate(() => document.body.scrollWidth),
  ).toBeLessThanOrEqual(390);
});
