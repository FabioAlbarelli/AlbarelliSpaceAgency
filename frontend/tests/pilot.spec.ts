import { test, expect } from "@playwright/test";

test("autoridade e condições em conexão simulada", async ({ page }, info) => {
  const actions: any[] = [];
  const row = {
    session: "simulada",
    mission: "ASA-999",
    vessel: "Teste",
    revision: "01",
    body: "Kerbin",
    situation: "flying",
    speed: 300,
    mean_altitude: 60000,
    throttle: 0.25,
  };
  let recording = true;
  await page.routeWebSocket("**/api/live", (ws) => {
    let seq = 0;
    const timer = setInterval(
      () =>
        ws.send(
          JSON.stringify({
            seq: ++seq,
            running: true,
            recording,
            status: "Conectado",
            events: [],
            row,
          }),
        ),
      200,
    );
    ws.onClose(() => clearInterval(timer));
  });
  await page.routeWebSocket("**/api/pilot", (ws) => {
    let state = "MONITORAMENTO",
      mine = false,
      confirm: null | [string, number] = null;
    const send = () =>
      ws.send(
        JSON.stringify({
          state,
          mine,
          confirm,
          busy: mine,
          ticket: "mock",
          identity: row,
          ready: true,
          vessel_id: "42",
          requested: {},
          observed: { stage: 3, sas: false },
          recent: [],
          engines: [],
        }),
      );
    send();
    const timer = setInterval(send, 250);
    ws.onClose(() => clearInterval(timer));
    ws.onMessage((raw) => {
      const cmd = JSON.parse(String(raw));
      if (cmd.action !== "heartbeat") actions.push(cmd);
      if (cmd.action === "arm") {
        mine = true;
        state = "CONTROLE REMOTO ARMADO";
      }
      if (cmd.action === "activate") state = "CONTROLE REMOTO ATIVO";
      if (cmd.action === "prepare") confirm = ["teste", 3];
      if (["release", "stage"].includes(cmd.action)) {
        mine = false;
        state = "CONTROLE LIBERADO AO JOGADOR";
        confirm = null;
      }
      send();
    });
  });
  await page.route("**/api/parts", (r) =>
    r.fulfill({
      json: {
        session: row.session,
        parts: [{ name: "engine", title: "LV-T45 Swivel" }],
      },
    }),
  );
  await page.goto("/");
  const click = (name: string) =>
    page.getByText(name, { exact: true }).first().click();
  await click("Pilotagem");
  await expect(page.getByText("Aplicar Pitch")).toBeDisabled();
  expect(actions).toEqual([]);
  await click("Armar controle");
  await click("Ativar controle");
  await click("50%");
  await page.getByRole("slider", { name: "Pitch" }).fill("-0.25");
  await click("Aplicar Pitch");
  await click("Neutralizar os três eixos");
  await click("Ligar");
  await click("Preparar próximo estágio");
  await click("Confirmar próximo estágio");
  await expect.poll(() => actions.length).toBe(8);
  expect(actions.map((x) => x.action)).toEqual([
    "arm",
    "activate",
    "throttle",
    "pitch",
    "neutral",
    "sas",
    "prepare",
    "stage",
  ]);
  expect(actions[2].value).toBe(0.5);
  expect(actions[3].value).toBe(-0.25);
  expect(actions[7].confirmation).toBe("teste");
  await click("Armar controle");
  await click("Ativar controle");
  await expect(page.getByText("Aplicar Pitch")).toBeEnabled();
  const tops = await page
    .locator(".pilot-grid > section")
    .evaluateAll((nodes) => nodes.map((n) => n.getBoundingClientRect().top));
  expect(tops).toHaveLength(4);
  expect(new Set(tops).size).toBe(1);
  await page.evaluate(() => window.scrollTo(0, 0));
  await page.screenshot({ path: info.outputPath("screen5.png") });
  await page.keyboard.press("Escape");
  await expect.poll(() => actions.at(-1).action).toBe("release");
  expect(actions.at(-1).trigger).toBe("escape");
  const rearm = async () => {
    await click("Armar controle");
    await click("Ativar controle");
    await expect(page.getByText("Aplicar Pitch")).toBeEnabled();
  };
  await rearm();
  await page.evaluate(() => window.dispatchEvent(new Event("blur")));
  await expect.poll(() => actions.at(-1).trigger).toBe("blur");
  await rearm();
  await page.keyboard.press("Shift");
  await page.getByText(/Liberar ao jogador/).click();
  await expect.poll(() => actions.at(-1).trigger).toBe("button");
  await rearm();
  await page.evaluate(() => {
    Object.defineProperty(document, "hidden", { configurable: true, value: true });
    document.dispatchEvent(new Event("visibilitychange"));
    Reflect.deleteProperty(document, "hidden");
  });
  await expect.poll(() => actions.at(-1).trigger).toBe("hidden");
  await rearm();
  await page.evaluate(() => window.dispatchEvent(new Event("pagehide")));
  await expect.poll(() => actions.at(-1).trigger).toBe("pagehide");
  await rearm();
  recording = false;
  await expect.poll(() => actions.at(-1).trigger).toBe("recording");
  recording = true;
  await rearm();
  await click("Contratos");
  await expect.poll(() => actions.at(-1).trigger).toBe("unmount");
  await expect(page.getByText("Correspondência encontrada")).toBeVisible();
  await expect(
    page.locator(".criterion").first().locator(".green"),
  ).toHaveCount(4);
});
