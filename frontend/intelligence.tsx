import { memo, useState, useEffect } from "react";
import { Orbit, ScanLine } from "lucide-react";
import { api } from "./model";
import "./intelligence.css";

type Datum = { value: unknown; unit: string; source: string; quality: string };
type Fields = Record<string, Datum>;
type Part = {
  part: Fields;
  engine: Fields | null;
  recovery: Fields;
  resources: Fields[];
};
type Body = { physical: Fields; orbit: Fields; profile: Fields[] };
type Issue = { component: string; call: string; error: string; message: string };
type Report = {
  issues?: Issue[];
  utc: string;
  elapsed: number;
  context: Record<string, string | number | undefined>;
  catalog: Record<string, Body>;
  vehicle: {
    summary: Fields;
    components: Part[];
    stages: Fields[] | null;
    decouple_stages: Fields[] | null;
  };
  changes?: {
    previous: string;
    added: Record<string, number>;
    removed: Record<string, number>;
  };
};
type Response = { status: string; busy: boolean; linked?: boolean; binding?: { session?: string; current_stage?: number }; failure?: Issue; latest: Report | null };
const labels: Record<string, string> = {
  mass: "Massa",
  is_star: "Estrela",
  gravitational_parameter: "Parâmetro gravitacional",
  rotational_period: "Período de rotação",
  rotational_speed: "Velocidade angular",
  rotation_angle: "Ângulo de rotação",
  atmosphere_depth: "Topo da atmosfera",
  has_atmospheric_oxygen: "Oxigênio atmosférico",
  sphere_of_influence: "Esfera de influência",
  has_solid_surface: "Superfície sólida",
  has_ocean: "Oceano",
  parent: "Corpo ou peça principal",
  satellites: "Satélites",
  angular_velocity: "Vetor de rotação",
  inclination: "Inclinação",
  semi_major_axis: "Semieixo maior",
  eccentricity: "Excentricidade",
  longitude_of_ascending_node: "Longitude do nó ascendente",
  argument_of_periapsis: "Argumento do periastro",
  mean_anomaly_at_epoch: "Anomalia média na época",
  period: "Período",
  epoch: "Época",
  latitude: "Latitude",
  longitude: "Longitude",
  situation: "Situação",
  max_thrust: "Empuxo máximo",
  available_thrust: "Empuxo disponível",
  crew_capacity: "Capacidade de tripulação",
  moment_of_inertia: "Momento de inércia",
  delta_v_ready: "Δv atualizado",
  state: "Estado",
  center_of_mass: "Centro de massa",
  bounding_box: "Limites da caixa",
  mean_altitude: "Altitude ASL",
  true_air_speed: "Velocidade no ar",
  atmosphere_density: "Densidade atmosférica",
  part_count: "Peças",
  gravity: "Gravidade local",
  dynamic_pressure: "Pressão dinâmica",
  specific_energy: "Energia específica",
  twr: "TWR atual",
  sas: "SAS",
  rcs: "RCS",
  active: "Ativo",
  propellant_names: "Propelentes",
  propellant_ratios: "Proporções",
  specific_impulse: "Impulso específico",
  vacuum_specific_impulse: "Impulso no vácuo",
  throttle: "Potência",
  throttle_locked: "Sinal bruto throttle_locked",
  independent_throttle: "Potência independente",
  thrust_limit: "Limite de empuxo",
  can_shutdown: "Pode desligar",
  can_restart: "Pode religar",
  gimballed: "Com gimbal",
  gimbal_range: "Curso do gimbal",
  gimbal_limit: "Limite do gimbal",
  gimbal_locked: "Gimbal travado",
  has_fuel: "Há combustível",
  flameout: "Falha de combustão",
  propulsion: "Propulsão",
  amount: "Quantidade",
  number: "Número",
  parts: "IDs das peças",
  start_mass: "Massa após ativação",
  end_mass: "Massa ao fim da queima",
  temperature: "Temperatura interna",
  skin_temperature: "Temperatura externa",
  max_temperature: "Limite interno",
  max_skin_temperature: "Limite externo",
  modules: "Módulos",
  title: "Título",
  rotation: "Orientação",
  resources_known: "Recursos consultados",
  armed: "Armado",
  deployed: "Aberto",
  deploy_altitude: "Altitude de abertura",
  deploy_min_pressure: "Pressão mínima",
  safe_state: "Condição de abertura",
  crossfeed: "Alimentação cruzada",
  dry_mass: "Massa seca",
  propellant_mass: "Massa de propelentes",
  body: "Corpo",
  name: "Nome",
  has_atmosphere: "Atmosfera",
  surface_gravity: "Gravidade na superfície",
  equatorial_radius: "Raio equatorial",
  escape: "Velocidade de escape",
  circular: "Circular ideal",
  tangential: "Rotação na latitude",
  current_stage: "Estágio atual kRPC",
  installed_twr: "TWR instalado · limite teórico",
  potential_twr: "TWR máximo · motores ativos",
  thrust: "Empuxo",
  pressure_at: "Pressão",
  density_at: "Densidade por altitude",
  atmospheric_density_at_position: "Densidade local",
  temperature_at: "Temperatura",
  altitude: "Altitude ASL",
  stage: "Ativação",
  decouple_stage: "Separação",
  ideal_delta_v: "Δv ideal",
  systems: "Sistemas reconhecidos",
  protected_normal: "Normal protegida",
  modulation: "Modulação",
  flow: "Vazão",
  speed_of_sound: "Velocidade do som local",
  available_torque: "Torque disponível",
  crew_count: "Tripulação",
  propulsion_acceleration: "Aceleração propulsiva",
};
function show(x: unknown): string {
  if (x == null) return "N/D";
  if (Array.isArray(x))
    return x.length ? x.map(show).join(" · ") : "Lista vazia";
  if (typeof x === "object")
    return Object.entries(x)
      .map(([k, v]) => k + " " + show(v))
      .join(" · ");
  if (typeof x === "boolean") return x ? "Sim" : "Não";
  if (typeof x === "number")
    return x.toLocaleString("pt-BR", {
      maximumSignificantDigits: 6,
      notation:
        Math.abs(x) >= 1e10 || (x !== 0 && Math.abs(x) < 1e-4)
          ? "scientific"
          : "standard",
    });
  return String(x);
}
function measurement(key: string, value: unknown) {
  if (!Array.isArray(value)) return show(value);
  const vector = (v: unknown[]) =>
    v.map((n, i) => "XYZW"[i] + " " + show(n)).join(" · ");
  if (
    [
      "center_of_mass",
      "rotation",
      "angular_velocity",
      "moment_of_inertia",
    ].includes(key)
  )
    return vector(value);
  if (["bounding_box", "available_torque"].includes(key))
    return value.map((v, i) => (
      <span style={{ display: "block" }} key={i}>
        {(key === "bounding_box" ? ["Mín", "Máx"] : ["Pos", "Neg"])[i]} ·{" "}
        {Array.isArray(v) ? vector(v) : show(v)}
      </span>
    ));
  return show(value);
}
function Grid({ data }: { data: Fields }) {
  return (
    <div className="intel-grid">
      {Object.entries(data).map(([k, d]) => (
        <div key={k}>
          <small title={k}>{labels[k] || k.replaceAll("_", " ")}</small>
          <b>
            {k === "id" || k === "parent"
              ? String(d.value ?? "N/D")
              : measurement(k, d.value)}{" "}
            {d.unit !== "1" && d.value != null ? d.unit : ""}
          </b>
          <small
            className={
              d.quality === "estimado"
                ? "warn"
                : d.quality === "direto"
                  ? "cyan"
                  : "muted"
            }
          >
            {d.quality} · {d.source}
          </small>
        </div>
      ))}
    </div>
  );
}
function List({ rows }: { rows: Fields[] | null }) {
  return rows?.length ? (
    <>
      {rows.map((r, i) => (
        <Grid key={i} data={r} />
      ))}
    </>
  ) : (
    <p>{rows ? "Nenhum registro" : "N/D"}</p>
  );
}
function StageList({
  rows,
  pieces,
}: {
  rows: Fields[] | null;
  pieces: Part[];
}) {
  const index = new Map(pieces.map((p) => [p.part.id.value, p]));
  if (!rows?.length) return <List rows={rows} />;
  return (
    <>
      {rows.map((stage, i) => {
        const ids = stage.parts.value;
        const names = Array.isArray(ids)
          ? ids.map((id) => {
              const item = index.get(id);
              return item
                ? show(item.part.title.value) + (item.engine ? " (motor)" : "")
                : "Peça " + id + " não identificada";
            })
          : [];
        return (
          <div key={i}>
            <Grid data={stage} />
            <p>{names.join(" · ")}</p>
          </div>
        );
      })}
    </>
  );
}
function Profile({ r, page, linked }: { r: Report; page: number; linked: boolean }) {
  const [selected, select] = useState("");
  const v = r.vehicle,
    c = r.context;
  const name = selected || String(c.body || Object.keys(r.catalog)[0]);
  const body = r.catalog[name];
  const pieces = v.components;
  const groups = [
    v.summary,
    ...pieces.flatMap((i) => [
      i.part,
      i.engine || {},
      i.recovery,
      ...i.resources,
    ]),
    ...(v.stages || []),
    ...(v.decouple_stages || []),
    ...(body ? [body.physical, body.orbit, ...body.profile] : []),
  ];
  const counts = groups
    .flatMap((g) => Object.values(g))
    .reduce<Record<string, number>>((a, x) => {
      a[x.quality] = (a[x.quality] || 0) + 1;
      return a;
    }, {});
  const warnings: string[] = [];
  if (
    Number(v.summary.dry_mass?.value) > Number(v.summary.mass?.value) &&
    v.summary.mass?.value != null
  )
    warnings.push("Massa seca maior que a total");
  if (!r.catalog[String(c.body)]) warnings.push("Corpo do veículo fora do catálogo");
  if (!pieces.length) warnings.push("Inventário vazio ou indisponível");
  const ids = new Set(pieces.map((i) => i.part.id.value));
  if (
    pieces.some(
      (i) => i.part.parent.value != null && !ids.has(i.part.parent.value),
    )
  )
    warnings.push("Árvore com vínculo ausente");
  return (
    <>
      <p className="warn">
        {linked ? "Inspeção da sessão · leitura pontual" : "Histórico"} · {r.utc} · {c.mission} · {c.vessel} {c.revision} ·{" "}
        {r.elapsed} s de consulta
      </p>
      <small>
        Sessão {c.session} · UT {show(c.ut_start)} a {show(c.ut_end)} s · KSP{" "}
        {c.game || "N/D"} · Mods {c.mods || "N/D"}
      </small>
      {!!r.issues?.length && <details open>
        <summary>Inspeção parcial · {r.issues.length} falha(s)</summary>
        {r.issues.map((x, i) => <p key={i}>{x.component} · {x.call} · {x.error} · {x.message}</p>)}
      </details>}
      <details hidden={page > 1} open>
        <summary>Corpo celeste · {name}</summary>
        <select
          aria-label="Corpo celeste"
          value={name}
          onChange={(e) => select(e.target.value)}
        >
          {Object.keys(r.catalog).map((n) => (
            <option key={n}>{n}</option>
          ))}
        </select>
        {body && (
          <>
            <Grid data={body.physical} />
            <details>
              <summary>Órbita</summary>
              <Grid data={body.orbit} />
            </details>
            <details>
              <summary>
                Perfil atmosférico · {body.profile.length} níveis
              </summary>
              {body.profile.length ? (
                <List rows={body.profile} />
              ) : (
                <p>
                  {body.physical.has_atmosphere.value === false
                    ? "Sem atmosfera"
                    : "Perfil indisponível"}
                </p>
              )}
            </details>
          </>
        )}
      </details>
      <details hidden={page !== 0 && page !== 2} open={page === 2}>
        <summary>Veículo · controle, estabilidade e indicadores</summary>
        <Grid data={v.summary} />
      </details>
      <details hidden={page !== 0 && page !== 3} open={page === 3}>
        <summary>Propulsão e combustíveis</summary>
        {pieces.some((i) => i.engine) ? (
          pieces.map(
            (i, j) =>
              i.engine && (
                <div key={j}>
                  <b>{show(i.part.title.value)}</b>
                  <Grid data={i.engine} />
                </div>
              ),
          )
        ) : (
          <p>Nenhum motor reconhecido</p>
        )}
        {pieces.map(
          (i, j) =>
            i.resources.length > 0 && (
              <div key={j}>
                {show(i.part.title.value)}
                <List rows={i.resources} />
              </div>
            ),
        )}
      </details>
      <details hidden={page !== 0 && page !== 4} open={page === 4}>
        <summary>Estágios · ativação e separação</summary>
        <p>
          Ativação por número kRPC · massas e Δv previstos. −1 indica ausência
          de evento.
        </p>
        <StageList rows={v.stages} pieces={pieces} />
        <p>Grupos de separação</p>
        <StageList rows={v.decouple_stages} pieces={pieces} />
      </details>
      <details hidden={page !== 0 && page !== 5} open={page === 5}>
        <summary>
          Inventário · proteção térmica e recuperação ({pieces.length})
        </summary>
        {pieces.map((i, j) => (
          <details key={j}>
            <summary>
              {show(i.part.title.value)} · {show(i.part.systems.value)}
            </summary>
            <Grid data={i.part} />
            <Grid data={i.recovery} />
          </details>
        ))}
      </details>
      <details hidden={page !== 0 && page !== 5} open>
        <summary>Diagnóstico · veículo e corpo selecionado</summary>
        <p>
          {Object.entries(counts)
            .map(([k, n]) => k + " " + n)
            .join(" · ")}
        </p>
        <p>
          {warnings.join(" · ") ||
            "Sem inconsistências detectadas nas verificações de massa, catálogo e vínculos."}{" "}
          A ausência de reconhecimento não exclui componentes de mods. O Δv
          ideal não garante alcance.
        </p>
        {r.changes && (
          <details>
            <summary>Mudanças desde {r.changes.previous}</summary>
            {[
              ["Adições", r.changes.added],
              ["Remoções", r.changes.removed],
            ].map(([label, items]) => (
              <div key={String(label)}>
                {String(label)} · {Object.keys(items).length} tipos
                {Object.entries(items).map(([k, n]) => (
                  <p key={k}>
                    {n} × {k}
                  </p>
                ))}
              </div>
            ))}
          </details>
        )}
      </details>
    </>
  );
}

const Snapshot = memo(Profile);
export function Intelligence({
  recording, active, session, stage,
  page,
}: {
  recording: boolean;
  active: boolean;
  session: unknown;
  stage: unknown;
  page: number;
}) {
  const [state, set] = useState<Response>(),
    [error, fail] = useState(""),
    [rev, reload] = useState(0);
  useEffect(() => {
    let done = false,
      timer = 0;
    async function load() {
      try {
        const data = await api<Response>("inspection");
        if (!done) {
          set(data);
          fail("");
          if (data.busy || recording) timer = window.setTimeout(load, 1800);
        }
      } catch {
        if (!done) {
          set(undefined);
          fail("Não foi possível consultar o arquivo local.");
          if (recording) timer = window.setTimeout(load, 2500);
        }
      }
    }
    load();
    return () => {
      done = true;
      clearTimeout(timer);
    };
  }, [rev, recording]);
  const r = state?.latest;
  const linked = !!state?.linked;
  // Pausing before the first UT tick can leave the stream without a row.
  const expectedSession = session ?? state?.binding?.session;
  const expectedStage = stage ?? state?.binding?.current_stage;
  const matches = linked && recording && !!expectedSession &&
    r?.context.session === expectedSession && r.context.current_stage != null &&
    (expectedStage == null || r.context.current_stage === expectedStage);
  const visible = r && !state?.failure && !state?.busy &&
    (matches || (!linked && !active));
  return (
    <section className="intel">
      <h3>
        <Orbit />
        Inspeção técnica · registro local
      </h3>
      <form
        onSubmit={async (e) => {
          e.preventDefault();
          const params = new URLSearchParams();
          new FormData(e.currentTarget).forEach((v, k) =>
            params.set(k, String(v)),
          );
          try {
            set(undefined);
            await api("inspection?" + params, {});
            reload(rev + 1);
          } catch {
            fail("Inspeção indisponível. Confira a coleta e as coordenadas.");
          }
        }}
      >
        {["height", "latitude", "longitude"].map((k, i) => (
          <label key={k}>
            {["Altitude ASL (m)", "Latitude (°)", "Longitude (°)"][i]}
            <input
              name={k}
              type="number"
              step="any"
              defaultValue={0}
              required
              min={[-1e8, -90, -180][i]}
              max={[1e10, 90, 180][i]}
            />
          </label>
        ))}
        <label>
          <input name="detailed" type="checkbox" value="true" /> Perfil
          detalhado · 41 níveis no corpo atual
        </label>
        <button className="primary" disabled={!recording || state?.busy}>
          <ScanLine />
          Inspecionar
        </button>
        <button type="button" onClick={() => reload(rev + 1)}>
          Atualizar registro
        </button>
      </form>
      <p role="status">
        {error || state?.status} · Consulta pontual, sem atualização contínua.
      </p>
      {state?.failure && <p className="warn">{state.failure.call} · {state.failure.error} · {state.failure.message}</p>}
      {visible ? (
        <Snapshot page={page} key={r.utc + page} r={r} linked={linked} />
      ) : (
        <p>{active || linked ? "Sem inspeção válida para o vínculo atual. Histórico oculto." : "Sem inspeção local."}</p>
      )}
    </section>
  );
}
