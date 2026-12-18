import { test, expect } from "@playwright/test";

test("vínculo ativo oculta histórico divergente e relata falha", async ({page}) => {
  await page.routeWebSocket("**/api/live", ws => ws.send(JSON.stringify({
    running:true, recording:true, phase:"recording", status:"Teste", seq:1, events:[],
    row:{session:"nova", current_stage:5, vessel:"Explorer III", mission:"ASA-011"}
  })));
  await page.route("**/api/inspection", r => r.fulfill({json:{
    linked:true, status:"Inspeção interrompida", busy:false,
    failure:{call:"scan",error:"InvalidOperationException",message:"Invalid stage"},
    latest:{context:{session:"antiga",current_stage:1,vessel:"Explorer IIb"}}
  }}));
  await page.goto("/");
  await page.getByText("Engenharia",{exact:true}).click();
  await expect(page.locator(".intel")).toContainText("Histórico oculto");
  await expect(page.locator(".intel")).toContainText("InvalidOperationException");
  await expect(page.locator(".intel")).not.toContainText("Explorer IIb");
});

test("orçamento ideal e reserva do Explorer III", async ({page}) => {
  await page.goto("/");
  await page.getByText("Engenharia",{exact:true}).click();
  await page.getByText("Preparação orbital",{exact:true}).click();
  await expect(page.locator(".intel")).toContainText("LV-T30 Reliant");
  await expect(page.locator(".intel")).toContainText("NO GO");
  await page.getByLabel(/Reserva adicional/).fill("100");
  await page.getByText("Recalcular orçamento").click();
  await expect(page.locator(".intel")).toContainText("177,22 kg");
  await page.setViewportSize({width:390,height:844});
  expect(await page.evaluate(()=>document.body.scrollWidth)).toBeLessThanOrEqual(390);
});

test("pausa antes da primeira amostra mostra apenas a inspeção do vínculo", async ({page}) => {
  await page.routeWebSocket("**/api/live", ws => ws.send(JSON.stringify({
    running:true, recording:false, phase:"paused", status:"Pausa", seq:1, events:[], row:null
  })));
  await page.route("**/api/inspection", r => r.fulfill({json:{
    linked:true, binding:{session:"nova"}, status:"Inspeção parcial", busy:false,
    latest:{utc:"2026-12-18",elapsed:1,context:{session:"nova",current_stage:5,vessel:"Explorer III",body:"Kerbin"},
      vehicle:{summary:{},components:[],stages:[],decouple_stages:[]},catalog:{},
      issues:[{component:"peça 1",call:"Engine.thrust",error:"InvalidOperationException",message:"Invalid"}]}
  }}));
  await page.goto("/");
  await page.getByText("Engenharia",{exact:true}).click();
  await expect(page.locator(".intel")).toContainText("Inspeção da sessão");
  await expect(page.locator(".intel")).toContainText("Engine.thrust");
  await expect(page.locator(".intel")).not.toContainText("Histórico");
});
