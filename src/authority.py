"""Exclusive manual or backend-guided lease. Never retain instructions for later execution."""
from collections import deque
from dataclasses import dataclass, field
import math
import secrets
from threading import Event, RLock
import time

from .actuation import AXES, Actuator, Rejected, validate
from .command_log import Journal
from .automated_launch import Launch, ORDER, preflight
from .guidance import Guidance, settings, Attitude
from .safety import assess, regressed

MONITOR = "MONITORAMENTO"
ARMED = "CONTROLE REMOTO ARMADO"
ACTIVE = "CONTROLE REMOTO ATIVO"
FAULT = "FALHA"
RELEASED = "CONTROLE LIBERADO AO JOGADOR"
TTL, WATCHDOG, MAX_AGE = .9, 1.6, 1.2


# Never accept arbitrary browser text into the journal.
CLIENT_RELEASES = {
    "button": ("voluntary", "Botão Liberar ao jogador"),
    "escape": ("voluntary", "Tecla Esc"),
    "cancel": ("voluntary", "Cancelamento na orientação de ascensão"),
    "blur": ("automatic", "Janela manual sem foco"),
    "hidden": ("automatic", "Página oculta"),
    "pagehide": ("automatic", "Saída da página"),
    "unmount": ("automatic", "Saída de Pilotagem"),
    "recording": ("automatic", "Monitor informou gravação inativa"),
    "monitor": ("automatic", "Monitor desconectado sem amostra válida de Pilotagem"),
    "session": ("automatic", "Sessões de monitoramento e pilotagem divergentes"),
    "timeout": ("automatic", "Sem resposta de Pilotagem por mais de 1,1 s"),
}
KINDS = {"voluntary": "Voluntária", "automatic": "Automática", "unknown": "Origem indeterminada"}
SAS_CANCEL = "SAS ligado no KSP · orientação cancelada"


def safe(value):
    if type(value) in (bool, int) or (type(value) is float and math.isfinite(value)):
        return value
    return None


@dataclass
class Peer:
    origin: str = field(default_factory=lambda: "web-" + secrets.token_hex(6))
    sequence: int = 0
    tickets: deque = field(default_factory=lambda: deque(maxlen=12))


class Authority:
    def __init__(self, data, clock=time.monotonic):
        self.clock = clock
        self.lock = RLock()
        self.cancel = Event()
        self.journal = Journal(data)
        self.state, self.reason = MONITOR, "Somente leitura"
        self.adapter: Actuator | None = None
        self.owner = None
        self.row, self.observed, self.requested = {}, {}, {}
        self.epoch = secrets.token_hex(16)
        self.session = None
        self.last = None
        self.due = 0
        self.confirm = None
        self.axes = set()
        self.follow = {}
        self.guide = Guidance()
        self.plan = {}
        self.mode = "observer"
        self.approved = None
        self.preflight = False
        self.driven = self.guided_stage = None
        self.context = {}
        self.info = {}
        self.launch = None

    def expected_link(self, adapter, session, stage):
        with self.lock:
            return bool(self.launch and stage is not None and stage == self.launch.pending
                        and session == self.session and adapter.vessel_id == self.adapter.vessel_id
                        and adapter.conn is self.adapter.conn)

    def bind(self, adapter, session, info, stage=None):
        with self.lock:
            if self.expected_link(adapter, session, stage):
                self.adapter, self.info = adapter, info
                return
            self.disconnect("Nova conexão de telemetria")
            if session != self.session:
                self.approved = None
                self.guide = Guidance()
            self.plan = {}
            self.preflight = False
            self.adapter, self.session = adapter, session
            self.info = info
            self.row, self.observed, self.requested = {}, {}, {}
            self.last = None
            self.epoch = secrets.token_hex(16)

    def disconnect(self, reason):
        self.cancel.set()
        with self.lock:
            if self.owner:
                self._release(FAULT, reason)
            self._cancel_observations(reason)
            self.adapter, self.last = None, None
            self.info = {}
            self.epoch = secrets.token_hex(16)

    def suspend(self, reason):
        self.cancel.set()
        with self.lock:
            if self.owner:
                self._release(FAULT, reason)
            self.last = None
            self.epoch = secrets.token_hex(16)

    def sample(self, row, readings, context=None):
        with self.lock:
            if not self.adapter:
                return
            if row.get("session") != self.session:
                self.disconnect("Sessão alterada")
                return
            self.tick()
            if regressed(self.row, row):
                self.approved = None
                self.guide = Guidance()
                self.suspend("Regressão de relógio")
            self.row, self.last = row, self.clock()
            self.context = context or {}
            self.preflight = False
            try:
                self.plan = self.guide.step(row, self.context.get("capacity"))
                if row.get("situation") == "pre_launch" and (
                        row.get("vessel") != "ASA Explorer III" or row.get("current_stage") == 5):
                    report = assess(row, self.context)
                    self.preflight = (report["level"] == "NORMAL" and all(report["checks"].values())
                                      and self.plan["energy"]["level"] != "CRITICAL")
                    if row.get("vessel") == "ASA Explorer III":
                        self.preflight = (self.preflight and self.plan.get("phase") == "PRELAUNCH"
                                          and self.plan["energy"]["level"] != "UNKNOWN"
                                          and self.plan.get("dv") is not None
                                          and 15000 <= row["mass"] <= 15500)
                    if not self.preflight:
                        self.approved = None
            except (ArithmeticError, ValueError, KeyError, TypeError):
                self.approved = None
                self.plan = {"block": "Dados de orientação inválidos"}
            if self.mode != "observer" and readings.get("sas") is True:
                self._release(FAULT, SAS_CANCEL, trigger="sas")
            if self.launch:
                try:
                    self.launch.observe(row.get("current_stage"))
                except Rejected as exc:
                    self._release(FAULT, str(exc))
            elif self.mode != "observer" and (self.plan.get("block") or self.guided_stage != row.get("current_stage")):
                self._release(FAULT, self.plan.get("block") or "Mudança de estágio")
            self.observed = {k: safe(v) for k, v in readings.items()}
            self.observed.update(stage=safe(row.get("current_stage")), throttle=safe(row.get("throttle")))
            for uid, (origin, key, value, sent) in list(self.follow.items()):
                if self.last - sent >= .25:
                    try:
                        if not self.adapter.verify():
                            self.suspend("Veículo ou cena alterados durante a confirmação")
                            self._cancel_observations("Vínculo inválido")
                            break
                        seen = safe(self.adapter.read(key))
                    except Exception:
                        seen = None
                        if self.owner:
                            self._release(FAULT, "Falha de leitura após o comando")
                            self.last = None
                            break
                    self.observed[key] = seen
                    result = "observado" if seen is not None else "sem leitura"
                    self._log(origin, key, value, result, observed=seen, uid=uid)
                    del self.follow[uid]

    def _log(self, origin, key, value, result, reason="", **extra):
        return self.journal.add(self.row, self.adapter.vessel_id if self.adapter else None,
                                origin, key, value, result, reason, **extra)

    def _cancel_observations(self, reason):
        for uid, (origin, key, value, _) in self.follow.items():
            self._log(origin, key, value, "sem confirmação", reason, uid=uid)
        self.follow.clear()

    def _release(self, state, reason, kind="automatic", trigger="backend"):
        # Only zero axes actually held by this lease, on its original handle.
        # Never touch throttle, switches, a newly selected vessel or staging.
        origin = self.owner.origin if self.owner else "sistema"
        if self.launch:
            self.approved = None
            self.launch = None
            reason = "Lançamento · " + reason
        previous = self.mode if self.mode != "observer" else self.state
        self.mode = "observer"
        self.guide.pid = Attitude()
        self.owner, self.confirm = None, None
        self.epoch = secrets.token_hex(16)
        if state != RELEASED or ("stage" not in self.requested and self.requested.get("throttle") != 0):
            self._cancel_observations(reason)
        failures = []
        for key in sorted(self.axes):
            uid = self._log("proteção", key, 0, "tentativa", reason)
            try:
                self.adapter.apply(key, 0)
                self._log("proteção", key, 0, "enviado", reason, uid=uid)
            except Exception:
                failures.append(key)
                self._log("proteção", key, 0, "incerto", reason, uid=uid)
        self.axes.clear()
        self.requested.clear()
        if failures:
            state = FAULT
            reason += " · neutro não confirmado em " + ", ".join(failures)
        reason = f"{KINDS[kind]} · {previous} → jogador · {reason}"
        self.state, self.reason = state, reason
        self._log(origin, "release", None, state, reason, release_kind=kind, trigger=trigger)

    def lost(self, peer):
        if self.owner is peer:
            self.cancel.set()
        with self.lock:
            if self.owner is peer:
                self._release(FAULT, "Canal da aba encerrado")

    def fresh(self):
        return self.adapter is not None and self.last is not None and self.clock()-self.last <= MAX_AGE

    def tick(self):
        with self.lock:
            if self.owner:
                if self.clock() >= self.due:
                    self._release(FAULT, "Watchdog · " + ("comunicação interrompida" if self.mode == "observer" else "ciclo guiado expirado"))
                elif not self.fresh():
                    self._release(FAULT, "Telemetria sem atualização")
                elif self.journal.error:
                    self._release(FAULT, "Caixa-preta indisponível")
            if self.confirm and self.clock() >= self.confirm[2]:
                self.confirm = None

    def view(self, peer):
        with self.lock:
            self.tick()
            token = secrets.token_urlsafe(16)
            peer.tickets.append((token, self.epoch, self.clock()))
            mine = self.owner is peer
            identity = {k:self.row.get(k) for k in ("mission","session","revision","vessel")}
            # A live owner can retain instruments during an independent /live reconnect.
            telemetry = None
            if mine and self.fresh():
                telemetry = {k: "NaN" if isinstance(v, float) and not math.isfinite(v) else v
                             for k, v in self.row.items()}
            return dict(telemetry=telemetry, ticket=token, state=self.state, reason=self.reason, mine=mine,
                        busy=bool(self.owner), ready=self.fresh(), identity=identity,
                        vessel_id=self.adapter.vessel_id if self.adapter else None,
                        requested=dict(self.requested), observed=dict(self.observed),
                        confirm=self.confirm[:2] if mine and self.confirm else None,
                        recent=list(self.journal.recent), log_error=self.journal.error,
                        engines=self.info.get("engines"), mode=self.mode,
                        launch=self.launch.phase if self.launch else None,
                        launch_block=preflight(self.row, self.plan, self.preflight, self.info),
                        guidance=self.plan if self.fresh() else None,
                        approved=self._go(), preflight=self.preflight and self.fresh())

    def _identity(self):
        return tuple(self.row.get(k) for k in ("session", "mission", "vessel", "revision", "body"))

    def _go(self):
        return self.approved == self._identity() and self.fresh() and (
            self.row.get("situation") != "pre_launch" or self.preflight)

    def _check_guidance(self):
        stage = self.row.get("current_stage")
        if (not self._go() or self.plan.get("block") or not self.plan.get("axes")
                or self.clock()-self.last > .55 or self.row.get("situation") not in ("flying","sub_orbital")
                or self.context.get("control") != "full" or self.context.get("comm") is not True
                or self.context.get("propulsion") is not True or self.context.get("hot")):
            raise Rejected(self.plan.get("block") or "NO GO · vínculo, controle ou leitura insuficiente")
        names = {p.get("name") for p in self.info.get("parts") or []}
        if {4:"liquidEngine.v2", 2:"liquidEngine2.v2"}.get(stage) not in names:
            raise Rejected("Motor incompatível com o estágio")
        sas = self.adapter.read("sas")
        if sas is True:
            if self.mode != "observer":
                self._release(FAULT, SAS_CANCEL, trigger="sas")
            raise Rejected("SAS ligado no KSP")
        if sas is not False or self.adapter.stage() != stage:
            raise Rejected("SAS desconhecido ou estágio incompatível")

    def _launch_step(self):
        flight = self.launch
        if self.approved != self._identity():
            raise Rejected("Identidade de lançamento alterada")
        action = flight.step(self.row, self.plan, self.context, self.clock())
        if action == "guide":
            self.reason = self.plan["reason"]
            return False
        self.driven = self.plan["ut"]
        if action == "wait":
            return True
        if action == "done":
            self._release(RELEASED, "Corte observado · conferir apoastro")
            return True
        if action == "stage":
            if flight.stage == 5:
                block = preflight(self.row, self.plan, self.preflight, self.info)
                if block:
                    raise Rejected(block)
            layout = self.adapter.layout()
            remaining = [item for item in layout if item[0] < flight.stage]
            if (flight.stage not in (5,4,3) or remaining != list(enumerate(ORDER[:flight.stage]))
                    or flight.stage == 5 and len(layout) != 5):
                raise Rejected("Ordem de estágios incompatível")
            if self.adapter.read("throttle") != 0:
                raise Rejected("Potência não zerada antes do estágio")
            self._write(self.owner, "stage", flight.stage, self.last, self.last+.55, transition=True)
            flight.pending = flight.stage-1
            flight.phase = f"Aguardando estágio {flight.pending}"
        else:
            power = 1. if action == "power" else 0.
            self._write(self.owner, "throttle", power, self.last, transition=True)
            flight.cutoff = action == "cut"
            flight.phase = {"power":"Aguardando empuxo", "idle":"Esgotamento", "cut":"Corte · " + self.plan["reason"]}[action]
        self.reason = flight.phase
        self._log(self.owner.origin, "ascent", flight.stage, action, self.reason)
        self._validate_time(self.last)
        self.due = flight.deadline = self.clock()+WATCHDOG
        return True

    def drive(self):
        """Watchdog worker. At most one batch per fresh UT. No queued proposals."""
        with self.lock:
            self.tick()
            if self.mode == "observer" or not self.owner:
                return
            try:
                if self.last is None or self.clock()-self.last > .55:
                    raise Rejected("Telemetria antiga")
                if self.driven == self.plan["ut"]:
                    return
                if self.launch and self._launch_step():
                    return
                self._check_guidance()
                self.driven = self.plan["ut"]
                self._log(self.owner.origin, "guidance", self.plan["errors"], self.mode,
                          self.plan["phase"]+" · "+self.plan["reason"])
                if self.journal.error:
                    raise OSError("Caixa-preta")
                cutoff = self.plan["phase"] == "CUTOFF"
                if self.mode == "auto":
                    self._write(self.owner, "throttle", self.plan["power"], self.last)
                if cutoff:
                    self._release(RELEASED, "Corte enviado · verificar empuxo" if self.mode == "auto"
                                  else "Corte manual recomendado · potência mantida")
                    return
                for key in AXES:
                    self._write(self.owner, key, self.plan["axes"][key], self.last)
                # Only a completed, current batch can renew backend authority.
                self._validate_time(self.last)
                self.due = self.clock()+WATCHDOG
            except Exception as exc:
                # A direct SAS or vessel check may already have revoked the lease.
                if self.owner:
                    self._release(FAULT, str(exc) if isinstance(exc, Rejected) else "Falha de orientação · "+type(exc).__name__)

    def _validate_time(self, issue):
        if self.clock()-issue > TTL or not self.fresh() or (
                self.owner and self.clock() >= self.due):
            raise Rejected("Comando expirado ou telemetria ausente")

    def _verify(self, issue):
        self._validate_time(issue)
        if not self.adapter.verify():
            self._release(FAULT, "Veículo, cena, pausa ou controle incompatível")
            self.last = None
            raise Rejected(self.reason)
        self._validate_time(issue)

    def _write(self, peer, key, value, issue, deadline=None, *, transition=False):
        if key != "stage":
            validate(key, value)
        uid = self._log(peer.origin, key, value, "tentativa")
        if self.journal.error:
            raise OSError("Caixa-preta indisponível")
        self._verify(issue)
        if transition:
            if (not self.launch or self.adapter.stage() != self.launch.stage
                    or self.adapter.read("sas") is not False or self.clock()-self.last > .55):
                raise Rejected("Transição bloqueada · estágio, SAS ou idade")
            self._validate_time(issue)
        elif self.mode != "observer":
            self._check_guidance()
            self._validate_time(issue)
            if self.clock()-self.last > .55:
                raise Rejected("Lote de controle vencido")
        if key == "stage":
            if self.adapter.stage() != value or self.clock() >= deadline:
                raise Rejected("Estágio alterado ou autorização expirada")
            self._validate_time(issue)
        if self.cancel.is_set():
            raise Rejected("Controle cancelado")
        if key in AXES and value:
            self.axes.add(key)
        try:
            self.adapter.apply(key, value)
        except Exception:
            self._log(peer.origin, key, value, "incerto", "Falha kRPC · sem repetição", uid=uid)
            raise
        if key in AXES and not value:
            self.axes.discard(key)
        for previous, (source, channel, old, _) in list(self.follow.items()):
            if channel == key:
                self._log(source, channel, old, "sem confirmação", "Substituído", uid=previous)
                del self.follow[previous]
        self.requested[key] = value
        self._log(peer.origin, key, value, "enviado", uid=uid)
        self.follow[uid] = (peer.origin, key, value, self.clock())

    def command(self, peer, message):
        if isinstance(message, dict) and message.get("action") == "release" and self.owner is peer:
            self.cancel.set()
        with self.lock:
            self.tick()
            msg = message if isinstance(message, dict) else {}
            key, value = msg.get("action"), msg.get("value")
            if not isinstance(key, str) or len(key)>24 or not key.isascii():
                key = "invalid"
            if value is not None and safe(value) is None:
                value = "inválido"
            try:
                if key == "release" and self.owner is peer:
                    trigger = msg.get("trigger")
                    if not isinstance(trigger, str) or trigger not in CLIENT_RELEASES:
                        trigger = "unknown"
                    kind, detail = CLIENT_RELEASES.get(trigger, ("unknown", "Solicitação da aba sem motivo válido"))
                    self._release(RELEASED, detail + " · potência mantida", kind, trigger)
                    return True
                seq = msg.get("seq")
                issue = next((at for token, epoch, at in peer.tickets
                              if msg.get("ticket")==token and self.epoch==epoch), None)
                if issue is None or type(seq) is not int or seq <= peer.sequence:
                    raise Rejected("Aba, sessão ou sequência inválida")
                peer.sequence = seq
                self._validate_time(issue)
                if key == "launch":
                    if (self.owner or value is not True or not self.session or msg.get("session") != self.session
                            or self.journal.error or self.clock()-self.last > .55):
                        raise Rejected("Autorização de lançamento inválida")
                    block = preflight(self.row, self.plan, self.preflight, self.info)
                    if block:
                        raise Rejected(block)
                    self._verify(issue)
                    if self.adapter.stage() != 5 or self.adapter.read("sas") is not False:
                        raise Rejected("SAS ou estágio incompatível")
                    self._validate_time(issue)
                    self.cancel.clear()
                    self.owner, self.state, self.mode = peer, ACTIVE, "auto"
                    self.launch = Launch()
                    self.approved = self._identity()
                    self.guide.pid = Attitude()
                    self.driven = None
                    self.epoch = secrets.token_hex(16)
                    self.due = self.clock()+WATCHDOG
                    self.reason = "Ascensão autorizada · 100 km"
                elif key == "arm":
                    if self.owner or value is not True or not self.row.get("session"):
                        raise Rejected("Outra aba detém o controle ou falta autorização")
                    self._verify(issue)
                    self.cancel.clear()
                    self.owner, self.state = peer, ARMED
                    self.reason = "Autorização recebida · falta ativar"
                    self.epoch = secrets.token_hex(16)
                    self.due = self.clock()+WATCHDOG
                elif self.owner is not peer:
                    raise Rejected("Aba sem autoridade")
                elif key == "heartbeat":
                    if self.mode == "observer":
                        self.due = self.clock()+WATCHDOG
                    return True
                elif key == "activate" and self.state == ARMED and value is True:
                    self._verify(issue)
                    self.state, self.reason = ACTIVE, "Comandos manuais habilitados"
                    self.epoch = secrets.token_hex(16)
                elif self.state != ACTIVE:
                    raise Rejected("Controle não ativado")
                elif key == "approve" and self.mode == "observer":
                    self._verify(issue)
                    if (not self.preflight or self.row.get("situation") != "pre_launch"
                            or value is not True or msg.get("checks") != [True]*4
                            or not all(x is True for x in msg["checks"])):
                        raise Rejected("NO GO · checklist incompleto")
                    self.approved = self._identity()
                    self.reason = "Pré-voo aprovado nesta sessão"
                elif key == "configure" and self.mode == "observer":
                    try:
                        cfg = settings(msg.get("config"))
                    except ValueError as exc:
                        raise Rejected("Configuração inválida · "+str(exc)) from exc
                    if self.row.get("situation") != "pre_launch":
                        raise Rejected("Parâmetros ajustáveis somente no pré-voo")
                    self.approved = None
                    self.preflight = False
                    self.guide.config = cfg
                    self.plan = {"block": "Aguardar nova amostra"}
                    self.guide.pid = Attitude()
                    self._log(peer.origin, "parameters", cfg, "configurado")
                elif key == "guide" and self.mode == "observer":
                    mode = msg.get("mode")
                    if value is not True or mode not in ("assist", "auto") or self.confirm:
                        raise Rejected("Autorização de ascensão ausente ou estágio pendente")
                    self._verify(issue)
                    self._check_guidance()
                    self.guide.pid = Attitude()
                    self.driven = self.plan["ut"]
                    self.guided_stage = self.row["current_stage"]
                    self._validate_time(issue)
                    self.mode = mode
                    self.epoch = secrets.token_hex(16)
                    self.due = self.clock()+WATCHDOG
                    self.reason = "Assistência de atitude" if mode == "assist" else "Ascensão automática"
                    self._log(peer.origin, "mode", mode, "autorizado", "Manual → backend · " + self.reason)
                elif self.mode != "observer" and not (key == "throttle" and self.mode == "assist"):
                    raise Rejected("Cancele a orientação antes de comandar manualmente")
                elif not self._go() and (self.row.get("situation") == "pre_launch" or (
                        self.row.get("vessel") == "ASA Explorer III" and self.row.get("current_stage") in (2,3,4,5))):
                    raise Rejected("NO GO · falta aprovação do pré-voo")
                elif key == "prepare":
                    self._verify(issue)
                    stage = self.adapter.stage()
                    if type(value) is not int or stage != value or stage <= 0:
                        raise Rejected("Estágio indisponível ou alterado")
                    self.confirm = (secrets.token_urlsafe(16), stage, self.clock()+6)
                elif key == "stage":
                    confirm, self.confirm = self.confirm, None
                    if (not confirm or type(value) is not int or msg.get("confirmation") != confirm[0]
                            or value != confirm[1]):
                        raise Rejected("Confirmação de estágio inválida")
                    self._write(peer, key, value, issue, confirm[2])
                    self._release(RELEASED, "Estágio enviado · confira o veículo antes de rearmar")
                    self.last = None
                    return True
                elif key == "neutral":
                    for axis in AXES:
                        self._write(peer, axis, 0, issue)
                    return True
                else:
                    validate(key, value)
                    self._write(peer, key, value, issue)
                    return True
                self._log(peer.origin, key, value, "aceito", self.reason if key in ("arm", "activate", "launch") else "")
                if self.journal.error:
                    raise OSError("Caixa-preta indisponível")
                return True
            except Rejected as exc:
                if self.owner is peer or (key == "launch" and not self.owner):
                    self.reason = str(exc)
                if key == "neutral" and self.owner is peer and self.axes:
                    self._release(FAULT, "Neutralização interrompida")
                self._log(peer.origin, key, value, "rejeitado", str(exc))
                return False
            except Exception as exc:
                reason = "Falha de atualização · "+type(exc).__name__
                self._log(peer.origin, key, value, "erro", reason)
                self._release(FAULT, reason)
                self.last = None
                return False
