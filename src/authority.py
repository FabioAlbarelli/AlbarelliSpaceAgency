"""One short-lived manual lease. Never retain instructions for later execution."""
from collections import deque
from dataclasses import dataclass, field
import math
import secrets
from threading import RLock
import time

from .actuation import AXES, Actuator, Rejected, validate
from .command_log import Journal

MONITOR = "MONITORAMENTO"
ARMED = "CONTROLE REMOTO ARMADO"
ACTIVE = "CONTROLE REMOTO ATIVO"
FAULT = "FALHA"
RELEASED = "CONTROLE LIBERADO AO JOGADOR"
TTL, WATCHDOG, MAX_AGE = .9, 1.6, 1.2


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
        self.info = {}

    def bind(self, adapter, session, info):
        with self.lock:
            self.disconnect("Nova conexão de telemetria")
            self.adapter, self.session = adapter, session
            self.info = info
            self.row, self.observed, self.requested = {}, {}, {}
            self.last = None
            self.epoch = secrets.token_hex(16)

    def disconnect(self, reason):
        with self.lock:
            if self.owner:
                self._release(FAULT, reason)
            self._cancel_observations(reason)
            self.adapter, self.last = None, None
            self.info = {}
            self.epoch = secrets.token_hex(16)

    def suspend(self, reason):
        with self.lock:
            if self.owner:
                self._release(FAULT, reason)
            self.last = None
            self.epoch = secrets.token_hex(16)

    def sample(self, row, readings):
        with self.lock:
            if not self.adapter:
                return
            if row.get("session") != self.session:
                self.disconnect("Sessão alterada")
                return
            self.tick()
            self.row, self.last = row, self.clock()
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

    def _release(self, state, reason):
        # Only zero axes actually held by this lease, on its original handle.
        # Never touch throttle, switches, a newly selected vessel or staging.
        origin = self.owner.origin if self.owner else "sistema"
        self.owner, self.confirm = None, None
        self.epoch = secrets.token_hex(16)
        if state != RELEASED or "stage" not in self.requested:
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
        self.state, self.reason = state, reason
        self._log(origin, "release", None, state, reason)

    def lost(self, peer):
        with self.lock:
            if self.owner is peer:
                self._release(FAULT, "Canal da aba encerrado")

    def fresh(self):
        return self.adapter is not None and self.last is not None and self.clock()-self.last <= MAX_AGE

    def tick(self):
        with self.lock:
            if self.owner:
                if self.clock() >= self.due:
                    self._release(FAULT, "Watchdog · comunicação interrompida")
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
            return dict(ticket=token, state=self.state, reason=self.reason, mine=mine,
                        busy=bool(self.owner), ready=self.fresh(), identity=identity,
                        vessel_id=self.adapter.vessel_id if self.adapter else None,
                        requested=dict(self.requested), observed=dict(self.observed),
                        confirm=self.confirm[:2] if mine and self.confirm else None,
                        recent=list(self.journal.recent), log_error=self.journal.error,
                        engines=self.info.get("engines"))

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

    def _write(self, peer, key, value, issue, deadline=None):
        uid = self._log(peer.origin, key, value, "tentativa")
        if self.journal.error:
            raise OSError("Caixa-preta indisponível")
        self._verify(issue)
        if key == "stage":
            if self.adapter.stage() != value or self.clock() >= deadline:
                raise Rejected("Estágio alterado ou autorização expirada")
            self._validate_time(issue)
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
                    self._release(RELEASED, "Controle devolvido · potência mantida")
                    return True
                seq = msg.get("seq")
                issue = next((at for token, epoch, at in peer.tickets
                              if msg.get("ticket")==token and self.epoch==epoch), None)
                if issue is None or type(seq) is not int or seq <= peer.sequence:
                    raise Rejected("Aba, sessão ou sequência inválida")
                peer.sequence = seq
                self._validate_time(issue)
                if key == "arm":
                    if self.owner or value is not True or not self.row.get("session"):
                        raise Rejected("Outra aba detém o controle ou falta autorização")
                    self._verify(issue)
                    self.owner, self.state = peer, ARMED
                    self.reason = "Autorização recebida · falta ativar"
                    self.epoch = secrets.token_hex(16)
                    self.due = self.clock()+WATCHDOG
                elif self.owner is not peer:
                    raise Rejected("Aba sem autoridade")
                elif key == "heartbeat":
                    self.due = self.clock()+WATCHDOG
                    return True
                elif key == "activate" and self.state == ARMED and value is True:
                    self._verify(issue)
                    self.state, self.reason = ACTIVE, "Comandos manuais habilitados"
                    self.epoch = secrets.token_hex(16)
                elif self.state != ACTIVE:
                    raise Rejected("Controle não ativado")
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
                self._log(peer.origin, key, value, "aceito")
                if self.journal.error:
                    raise OSError("Caixa-preta indisponível")
                return True
            except Rejected as exc:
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
