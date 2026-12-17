import {test, expect} from "@playwright/test";

test("parecer de pré-voo e alerta crítico persistente", async ({page})=>{
  let send: (s: string)=>void;
  await page.routeWebSocket("**/api/live", ws=>{
    send = s=>ws.send(s);
    send(JSON.stringify({seq:1, running:true, recording:true, phase:"recording", status:"Teste", events:[],
      row:{session:"teste",situation:"pre_launch"},
      safety:{level:"NORMAL",state:"RECOVERY_READY",checks:{Energia:true},devices:[],estimate:{},info:{},alerts:[]}}));
  });
  await page.goto("/");
  const panel=page.locator(".safety");
  await panel.getByText(/Pré-voo/).click();
  await expect(panel).toContainText("NO GO");
  for(const box of await panel.locator("details input").all()) await box.check();
  await expect(panel.locator("summary").last()).not.toContainText("NO GO");
  await panel.getByLabel("Destaques").uncheck();
  send!(JSON.stringify({seq:2,running:true,recording:true,phase:"recording",status:"Teste",events:[],
    row:{session:"teste",situation:"flying",surface_altitude:300,vertical_speed:-200},
    safety:{level:"CRITICAL",state:"SEMI_DEPLOYED",checks:{},devices:[{id:"1",name:"Mk16",state:"semi_deployed"}],
      estimate:{margin:-1300},info:{},alerts:[{level:"CRITICAL",cause:"Reserva",evidence:"300 m",action:"Contingência",quality:"estimativa"}]}}));
  await expect(panel).toHaveAttribute("data-level","CRITICAL");
  await expect(panel).toContainText("Mk16");
  await page.setViewportSize({width:390,height:844});
  expect(await page.evaluate(()=>document.body.scrollWidth)).toBeLessThanOrEqual(390);
  send!(JSON.stringify({seq:3, running:true,recording:false,phase:"paused",status:"Pausa",events:[],row:{session:"teste"}}));
  await expect(panel).toContainText("Pausa confirmada");
  await expect(panel).not.toContainText("CRITICAL");
});
