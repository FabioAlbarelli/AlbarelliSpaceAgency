import { test, expect } from "@playwright/test";
import { attitude, gridPath, horizonPath } from "../attitude";

test("eixos locais, norte e leste", () => {
  const basis = attitude({ forward_local: "[0,1,0]", right_local: "[0,0,1]" })!;
  expect(basis.estimated).toBe(false);
  expect(basis.project(0, 0).z).toBeCloseTo(1);
  expect(basis.project(0, 90).x).toBeCloseTo(108);
  expect(basis.project(90, 0).y).toBeCloseTo(-108);
  expect(basis.project(0, 180).z).toBeLessThan(0);
  expect(basis.tilt).toBeCloseTo(0);
});
test("Euler, inclinação, rolagem e passagem pelo norte", () => {
  const attitudeAt = (pitch: number, heading: number, roll: number) =>
    attitude({ pitch, heading, roll })!;
  const north = attitudeAt(30, 360, 0);
  expect(north.project(0, 0).y).toBeCloseTo(54);
  expect(north.project(0, 0).x).toBeCloseTo(0);
  expect(attitudeAt(-30, 0, 0).project(0, 0).y).toBeCloseTo(-54);
  expect(attitudeAt(0, 90, 0).project(0, 90).z).toBeCloseTo(1);
  expect(attitudeAt(0, 0, 45).tilt).toBeCloseTo(-45);
  expect(attitudeAt(0, 0, -90).tilt).toBeCloseTo(90);
  expect(attitudeAt(0, 0, 90).project(90, 0).x).toBeCloseTo(-108);
});
test("polos, vetores inconsistentes, campos inválidos e atitude legada", () => {
  for (const sign of [1, -1]) {
    const pole = attitude({
      forward_local: JSON.stringify([sign, 0, 0]),
      right_local: "[0,0,1]",
      pitch: 1,
      heading: 0,
      roll: 90,
    })!;
    expect(pole.pitch).toBeCloseTo(sign * 90);
    expect(pole.project(sign * 90, 0).z).toBeCloseTo(1);
    expect(horizonPath(pole.pitch) + gridPath(pole, 30, true)).not.toMatch(
      /NaN|Infinity/,
    );
  }
  expect(attitude({ pitch: 91, heading: 0, roll: 0 })).toBeNull();
  expect(
    attitude({ version: "0.1.0", pitch: 0, heading: 0, roll: 0 }),
  ).toBeNull();
  expect(
    attitude({ forward_local: "[1,0,0]", right_local: "[1,0,0]" }),
  ).toBeNull();
  expect(
    attitude({ forward_local: "bad", pitch: 2, heading: 1, roll: 0 })
      ?.estimated,
  ).toBe(true);
});

test("navball ao vivo, pausa, evento e contrato sem inferência", async ({
  page,
}) => {
  await page.routeWebSocket("**/api/live", (ws) => {
    ws.send(
      JSON.stringify({
        seq: 12,
        phase: "paused",
        age: 4.7,
        status: "Pausa confirmada pelo KSP",
        running: true,
        recording: false,
        events: [
          "UT 2.00 · estágio 3 → 2 | situação pre_launch → flying | ignição",
          "UT 7.00 · paraquedas 1 · abertura parcial observada",
        ],
        row: {
          mission: "ASA-101",
          session: "mock",
          ut: 7,
          met: 5,
          speed: 100,
          stale: "speed",
          twr: 1.8,
          pitch: 89,
          heading: 270,
          roll: 45,
          forward_local: "[1,0,0]",
          right_local: "[0,0,1]",
        },
      }),
    );
  });
  await page.route("**/api/contracts", (r) =>
    r.fulfill({
      json: {
        text: "[objetivo concluído] Teste",
        balances: ["0", "N/D", "28"],
        utc: "2026-12-13T12:00:00Z",
      },
    }),
  );
  await page.goto("/");
  await expect(page.locator("[data-basis=axes]")).toBeVisible();
  await expect(page.locator(".ops")).toContainText("4,7 s");
  await expect(page.locator(".ops")).toContainText("Pausa confirmada");
  await expect(page.locator(".delayed")).toContainText("Antigo");
  await expect(page.locator(".stale .suspect")).toHaveCount(2);
  await expect(page.locator(".estimated")).toContainText("Estimado");
  for (const tag of ["Decolagem", "Ignição", "Estágio", "Paraquedas"])
    await expect(page.locator('[data-event="' + tag + '"]')).toHaveCount(1);
  await page.getByRole("navigation").getByText("Contratos").click();
  await page.getByText("Consultar kRPC").click();
  await expect(page.locator(".contracts pre")).toContainText(
    "objetivo concluído",
  );
  await expect(page.locator(".contracts p")).toContainText("não confirma");
  await expect(page.locator(".balances strong")).toHaveText(["0", "N/D", "28"]);
});

test("histórico local e anotações manuais independentes da API de contratos", async ({
  page,
}) => {
  const notes: unknown[] = [];
  await page.route("**/api/notes/**", (r) => r.fulfill({ json: notes }));
  await page.route("**/api/notes", (r) => {
    const item = { ...r.request().postDataJSON(), utc: "2026-12-13T12:00:00Z" };
    notes.push(item);
    return r.fulfill({ json: item });
  });
  await page.route("**/api/game", (r) =>
    r.fulfill({ json: { present: false } }),
  );
  await page.goto("/");
  await expect(page.locator(".ops")).toContainText("KSP x64 não detectado");
  await page.getByRole("navigation").getByText("Missões").click();
  await page.getByPlaceholder("ASA-003").fill("ASA-777");
  await page.locator(".notes textarea").fill("Comparar atitude com o jogo");
  await page.getByText("Salvar observação").click();
  await expect(page.locator(".notes p")).toContainText("Comparar atitude");
  await page.reload();
  await page.getByRole("navigation").getByText("Missões").click();
  await page.getByPlaceholder("ASA-003").fill("ASA-777");
  await expect(page.locator(".notes p")).toContainText("Comparar atitude");
  await page.getByRole("navigation").getByText("Contratos").click();
  await expect(page.locator(".contracts")).not.toContainText(
    "Comparar atitude",
  );
});

test("ASA-003 quando disponível · três sessões, ápice e lacuna UTC", async ({
  page,
}) => {
  const lib = await (await page.request.get("/api/library")).json();
  const flight = lib.flights.find((x: { name: string }) =>
    x.name.includes("30928dd5"),
  );
  test.skip(!flight, "CSV privado da ASA-003 ausente");
  expect(flight.count).toBe(1711);
  const data = await (
    await page.request.get("/api/flights/" + flight.id)
  ).json();
  expect(data.messages.join(" ")).toContain("15.833 s UTC");
  expect(data.messages.join(" ")).not.toContain("paraquedas");
  await page.goto("/");
  await page.getByRole("navigation").getByText("Missões").click();
  await page.locator(".session").filter({ hasText: "30928dd5" }).click();
  await page.getByRole("slider").fill("780");
  await expect(page.locator(".attitude")).toContainText("Euler · estimado");
  await expect(page.locator(".values")).toContainText("37.803,02");
  await page.getByRole("slider").fill("267");
  await expect(page.locator(".angles .suspect")).toHaveCount(2);
  await expect(page.locator('[data-event="Decolagem"]')).toHaveCount(1);
});
