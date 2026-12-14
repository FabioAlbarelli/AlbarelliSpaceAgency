import { test, expect } from "@playwright/test";
test("Engenharia offline distingue histórico, atmosfera e ausência", async ({
  page,
}, info) => {
  const field = (value: unknown, unit = "1") => ({
    value,
    source: "kRPC",
    quality: "direto",
    unit,
  });
  const body = (air: boolean) => ({
    physical: {
      has_atmosphere: field(air),
      equatorial_radius: field(200000, "m"),
    },
    orbit: {},
    profile: air ? [{ pressure_at: field(123, "Pa") }] : [],
  });
  const latest = {
    utc: "2026-12-13T00:00Z",
    elapsed: 1,
    context: { mission: "ASA-999", body: "Mod A", vessel: "Teste" },
    catalog: { "Mod A": body(true), "Mod B": body(false) },
    vehicle: {
      summary: {},
      components: [
        {
          part: {
            id: field(1),
            title: field("Peça"),
            systems: field(["escudo térmico provável"]),
            parent: field(null),
          },
          engine: null,
          resources: [],
          recovery: {},
        },
      ],
      stages: [{ number: field(2), parts: field([1]) }],
      decouple_stages: null,
    },
  };
  await page.route("**/api/inspection", (r) =>
    r.fulfill({ json: { latest, status: "Sem vínculo", busy: false } }),
  );
  await page.goto("/");
  await page.getByText("Engenharia", { exact: true }).click();
  await expect(page.locator(".intel")).toContainText("Histórico · 2026");
  await expect(page.getByText("Inspecionar", { exact: true })).toBeDisabled();
  await page.getByText(/Perfil atmosférico/).click();
  await expect(page.getByText("123 Pa")).toBeVisible();
  await page.getByLabel("Corpo celeste", { exact: true }).selectOption("Mod B");
  await expect(page.getByText("Sem atmosfera")).toBeVisible();
  await page.getByText(/Inventário · proteção/).click();
  await expect(page.getByText(/escudo térmico provável/).first()).toBeVisible();
  await page.getByText(/Estágios · ativação/).click();
  await expect(
    page.locator(".intel p").filter({ hasText: "Peça" }).first(),
  ).toBeVisible();
  await page.screenshot({ path: info.outputPath("screen6.png") });
  await page.setViewportSize({ width: 390, height: 844 });
  expect(
    await page.evaluate(() => document.body.scrollWidth),
  ).toBeLessThanOrEqual(390);
});
