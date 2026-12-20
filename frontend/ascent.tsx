import {useEffect, useState} from "react";
import type {Row} from "./model";

export type Plan = {
  ut:number; phase:string; reason:string; next:string; block:string;
  config:Record<string,number>; axes:Record<string,number>; errors:number[];
  pitch:number; error:number; rate:number; twr:number; dv:number; projected:number; power:number;
  energy:{level:string; percent:number; seconds:number; net:number};
};
type Props = {
  launch?:string|null; plan?:Plan; mode?:string; active:boolean; row:Row; approved?:boolean; preflight?:boolean;
  send:(action:string,value?:boolean,confirmation?:string,options?:object)=>void;
};
const labels:Record<string,string> = {target:"Apoastro ASL (m)",heading:"Heading (°)",roll:"Roll (°)",
  reserve:"Reserva (m/s)",qmax:"Limite q (Pa)",turn:"Início da inclinação (m/s)",kick:"Desvio inicial (°)",
  kp:"Kp",ki:"Ki",kd:"Kd",caution:"Atenção (%)",science:"Suspender ciência (%)",critical:"Crítico (%)"};
const phases:Record<string,string> = {PRELAUNCH:"Pré-lançamento",VERTICAL:"Vertical",KICK:"Inclinação",
  TURN:"Curva gravitacional",TRANSITION:"Transição",SECOND:"Segundo estágio",APPROACH:"Aproximação",
  CUTOFF:"Corte",HANDOFF:"Entrega manual",UNKNOWN:"Indeterminado"};
const modes:Record<string,string> = {observer:"Observador",assist:"Assistido · eixos",auto:"Automático · eixos e potência"};
const alarms:Record<string,string> = {NORMAL:"Normal",CAUTION:"Atenção",SCIENCE:"Suspensão de transmissões recomendada",
  CRITICAL:"Crítico · risco de perda de controle",UNKNOWN:"Capacidade ou carga desconhecida"};
const fmt=(x:unknown,scale=1)=> typeof x==="number" && Number.isFinite(x)
  ? (x*scale).toLocaleString("pt-BR",{maximumFractionDigits:2}):"N/D";
type Point = {ut:number; target:number; pitch:number; power:number; throttle:number};
function Chart({points,angle}:{points:Point[];angle:boolean}){
  const start=points[0]?.ut??0, span=Math.max(1,(points.at(-1)?.ut??0)-start);
  function path(key:keyof Point){
    let last=-Infinity;
    return points.map(p=>{
      if(!Number.isFinite(p[key])){last=-Infinity;return ""}
      const cmd=p.ut-last>.65?"M":"L";
      last=p.ut;
      return cmd+((p.ut-start)*400/span)+","+(angle?45-p[key]/2:90-p[key]*90);
    }).join(" ");
  }
  return <div><small>{angle?"Pitch · −90 a 90°":"Potência · 0 a 100%"} · {fmt(span)} s UT</small>
    <svg viewBox="0 -2 400 94" role="img" aria-label={angle?"Comparação de pitch":"Comparação de potência"}>
      <path d="M0 0H400M0 45H400M0 90H400" stroke="#294059"/>
      <path d={path(angle?"target":"power")} stroke="#51d8ed" strokeWidth="2" fill="none"/>
      <path d={path(angle?"pitch":"throttle")} stroke="#ffbf60" strokeWidth="1.5" fill="none"/>
    </svg></div>
}
export function Ascent({launch,plan:p,mode="observer",active,row,approved,preflight,send}:Props){
  const [choice,choose]=useState("observer"),[checks,set]=useState([false,false,false,false]);
  const [points,plot]=useState<Point[]>([]);
  const guided=mode!=="observer";
  useEffect(()=>{
    if(!p?.config){plot([]);return}
    const point={ut:p.ut,target:p.pitch,pitch:row.pitch as number,power:p.power,throttle:row.throttle as number};
    plot(old=>[...((old.at(-1)?.ut??-Infinity)<p.ut?old.slice(-99):[]),point]);
  },[p?.ut]);
  const c=p?.config;
  return <section className="intel ascent">
    <h3>Orientação de ascensão · {modes[mode]}</h3>
    <div className="actions">
      <select aria-label="Modo de ascensão" value={choice} disabled={guided} onChange={e=>choose(e.target.value)}>
        {Object.entries(modes).map(([key,text])=><option key={key} value={key}>{text}</option>)}
      </select>
      <button className="primary" disabled={!active||guided||!approved||!p?.axes||!!p.block||choice==="observer"}
        onClick={()=>send("guide",true,undefined,{mode:choice})}>Autorizar {modes[choice]}</button>
      <button className="handoff" disabled={!active} onClick={()=>send("release",undefined,undefined,{trigger:"cancel"})}>Cancelar e devolver controle</button>
    </div>
    {launch ? <p>Lançamento · {launch} · Ap alvo 100 km</p> : <p>{approved?"GO registrado na sessão":"NO GO · orientação sem autorização"} · Separações e circularização manuais.</p>}
    {row.situation==="pre_launch" && !launch && !approved && <div className="requirements">
      {["Identificação e descrição","Propelentes e estágios","Trajetória aprovada","Recuperação aprovada"].map((label,i)=>
        <label key={label}><input type="checkbox" checked={checks[i]} onChange={()=>set(checks.map((x,j)=>i===j?!x:x))}/>{label}</label>)}
      <button disabled={!active||!preflight||!checks.every(Boolean)}
        onClick={()=>send("approve",true,undefined,{checks})}>Confirmar GO do comandante</button>
      <small>Verificações automáticas · {preflight?"GO":"NO GO ou incompletas"}</small>
    </div>}
    {!p||!c?<p>{p?.block||"Sem orientação ao vivo"}</p>:<>
      {!launch && <p><b className="cyan">{phases[p.phase]} · {p.next}</b> · {p.reason}</p>}
      {!launch && p.block && <p className="warn">Bloqueio · {p.block}</p>}
      <div className="intel-grid">
        <div><small>Desejado / observado · °</small>
          <b>Pitch {fmt(p.pitch)} / {fmt(row.pitch)}</b>
          <b>Heading {fmt(c.heading)} / {fmt(row.heading)}</b>
          <b>Roll {fmt(c.roll)} / {fmt(row.roll)}</b>
          <small>Rumo e roll instáveis perto da vertical</small></div>
        <div><small>Erro de apontamento</small><b>{fmt(p.error)}°</b>
          <small>Erros pitch / yaw / roll · °</small><b>{p.errors?.map(x=>fmt(x)).join(" / ")||"N/D"}</b>
          Rotação {fmt(p.rate)} rad/s</div>
        <div><small>Potência desejada / observada</small><b>{fmt(p.power,100)} / {fmt(row.throttle,100)} %</b>
          TWR disponível {fmt(p.twr)}<small>q · {fmt(row.dynamic_pressure)} Pa</small></div>
        <div><small>Apoastro alvo / atual · m</small><b>{fmt(c.target)} / {fmt(row.apoapsis_altitude)}</b>
          Projeção {fmt(p.projected)} m<small>Δv ideal / reserva · m/s</small><b>{fmt(p.dv)} / {fmt(c.reserve)}</b></div>
        <div><small>Energia · autonomia estimada</small><b>{fmt(p.energy.percent)} % · {fmt(p.energy.seconds)} s</b>
          <strong className={p.energy.level==="NORMAL"?"cyan":"warn"}>{alarms[p.energy.level]}</strong>
          <small>Consumo líquido {fmt(p.energy.net)} EC/s</small></div>
      </div>
      <small><span className="cyan">Desejado</span> / <span className="warn">observado</span> · propostas não comprovam aplicação</small>
      <div className="intel-grid"><Chart points={points} angle/><Chart points={points} angle={false}/></div>
      <details><summary>Parâmetros do Explorer III · experimental</summary>
        <form onSubmit={e=>{e.preventDefault(); const config=Object.fromEntries(Array.from(new FormData(e.currentTarget),([k,v])=>[k,Number(v)]));
          send("configure",true,undefined,{config})}}>
          {Object.entries(c).map(([k,v])=><label key={k}>{labels[k]}<input type="number" required name={k} defaultValue={v} step="any"/></label>)}
          <button disabled={!active||guided||row.situation!=="pre_launch"}>Aplicar parâmetros</button>
        </form>
      </details>
    </>}
  </section>
}
