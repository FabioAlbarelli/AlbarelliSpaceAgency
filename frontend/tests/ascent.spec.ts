import {test,expect} from "@playwright/test";

test("orientação exige GO, autorização e cancelamento", async ({page})=>{
  const sent:string[]=[];
  let trigger = "";
  const row={session:"test",mission:"ASA-011",vessel:"ASA Explorer III",revision:"Rev. 01",
    situation:"pre_launch",current_stage:5,pitch:89,heading:90,roll:89,throttle:1};
  let publish=()=>{};
  await page.routeWebSocket("**/api/live",ws=>{
    let seq=0;
    publish=()=>ws.send(JSON.stringify({seq:++seq, running:true,recording:true,phase:"recording",row,status:"Teste",events:[]}));
    publish();
    const timer=setInterval(publish,250);
    ws.onClose(()=>clearInterval(timer));
  });
  await page.routeWebSocket("**/api/pilot",ws=>{
    let mode="observer",approved=false,mine=true,ut=1;
    const send=()=>ws.send(JSON.stringify({ticket:"x",mode,mine,busy:mine,ready:true,identity:row,
      state:mine?"CONTROLE REMOTO ATIVO":"MONITORAMENTO",reason:"Teste",recent:[],engines:[],
      observed:{stage:row.current_stage},requested:{},preflight:true,approved,
      guidance:{ut:ut++,phase:approved?"VERTICAL":"PRELAUNCH",config:{target:100000,heading:90,roll:90,reserve:200},
        axes:{pitch:0,yaw:0,roll:0},pitch:90,power:1,block:approved?"":"Pré-voo",
        energy:{level:"SCIENCE",percent:18,seconds:50}}}));
    send();
    const timer=setInterval(send,250);
    ws.onClose(()=>clearInterval(timer));
    ws.onMessage(raw=>{
      const cmd=JSON.parse(String(raw));
      if(cmd.action==="heartbeat")return;
      sent.push(cmd.action);
      if(cmd.action==="approve"){approved=true;row.situation="flying";row.current_stage=4;publish()}
      if(cmd.action==="guide")mode=cmd.mode;
      if(cmd.action==="release"){trigger=cmd.trigger;mine=false;mode="observer"}
      send();
    });
  });
  await page.goto("/");
  await page.getByText("Pilotagem",{exact:true}).click();
  await expect(page.getByText("Aplicar Pitch")).toBeDisabled();
  const approve=page.getByText("Confirmar GO do comandante");
  await expect(approve).toBeDisabled();
  await expect(page.locator(".ascent")).toContainText("Suspensão de transmissões");
  for(const box of await page.locator(".ascent input[type=checkbox]").all())await box.check();
  await approve.click();
  await expect(page.locator(".ascent")).toContainText("GO registrado");
  await page.getByLabel("Modo de ascensão").selectOption("auto");
  expect(sent).toEqual(["approve"]);
  await page.getByText(/Autorizar Automático/).click();
  await expect(page.locator(".authority")).toContainText("Backend · Automático");
  await page.evaluate(() => {
    window.dispatchEvent(new Event("blur"));
    Object.defineProperty(document,"hidden",{configurable:true,value:true});
    document.dispatchEvent(new Event("visibilitychange"));
  });
  await page.waitForTimeout(1800);
  await page.evaluate(() => Reflect.deleteProperty(document,"hidden"));
  await page.getByText("Voo",{exact:true}).click();
  await page.getByText(/Orientação ativa/).click();
  expect(sent).toEqual(["approve","guide"]);
  await expect(page.getByText("Aplicar Pitch")).toBeDisabled();
  await expect(page.locator(".ascent svg[role=img]")).toHaveCount(2);
  await page.getByText("Cancelar e devolver controle").click();
  await expect.poll(()=>sent).toEqual(["approve","guide","release"]);
  expect(trigger).toBe("cancel");
  await page.setViewportSize({width:390,height:844});
  expect(await page.evaluate(()=>document.body.scrollWidth)).toBeLessThanOrEqual(390);
});

test("um clique autoriza a ascensão sem armar nem ativar", async ({ page }) => {
  const row = {session:"pad", mission:"ASA-011", vessel:"ASA Explorer III",
    revision:"Rev. 01", situation:"pre_launch", current_stage:5, throttle:0};
  const commands: string[] = [];
  let block = "Verificando";
  await page.routeWebSocket("**/api/live", ws => {
    ws.send(JSON.stringify({seq:1, running:true, recording:true, row, events:[], status:"Teste"}));
  });
  await page.routeWebSocket("**/api/pilot", ws => {
    let mine = false;
    const send = () => ws.send(JSON.stringify({ticket:"pad", identity:row, ready:true,
      launch_block:block, launch:mine?"Ignição inferior":null, mode:mine?"auto":"observer",
      state:mine?"CONTROLE REMOTO ATIVO":"MONITORAMENTO", mine, busy:mine,
      approved:mine, requested:{}, observed:{stage:5}, recent:[], engines:[]}));
    send();
    const timer = setInterval(send,200);
    ws.onClose(()=>clearInterval(timer));
    ws.onMessage(raw=>{
      const cmd = JSON.parse(String(raw));
      commands.push(cmd.action);
      mine = cmd.action === "launch" && cmd.session === row.session && cmd.value === true;
      send();
    });
  });
  await page.goto("/");
  await page.getByText("Pilotagem",{exact:true}).click();
  const button=page.getByRole("button",{name:"Executar lançamento"});
  await expect(button).toBeDisabled();
  block="";
  await button.click();
  await expect(page.getByText(/Lançamento · Ignição inferior/)).toBeVisible();
  await page.evaluate(()=>window.dispatchEvent(new Event("blur")));
  await page.getByText("Cancelar e devolver controle").click();
  await expect.poll(()=>commands).toEqual(["launch","release"]);
});
