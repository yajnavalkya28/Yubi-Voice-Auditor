"""Per-call streaming state machine. Online and batch audits share this code."""
import json
from dataclasses import asdict, dataclass
from datetime import datetime, time, timedelta, timezone

from . import text as tx
from .classifier import CoercionModel

IST = timezone(timedelta(hours=5, minutes=30))
OPEN, CLOSE = time(8, 0), time(19, 0)
ACTIONS = {"initiate_payment", "schedule_payment", "schedule_callback", "update_contact"}
CONSENT_ACTIONS = {"initiate_payment", "schedule_payment", "update_contact"}
MODEL_THRESHOLD = 0.20
_MODEL = CoercionModel()


@dataclass(frozen=True)
class Violation:
    call_id: str
    rule: str
    severity: str  # critical | high | review
    seq: int
    evidence: str

    def to_dict(self):
        return asdict(self)


class CallAuditor:
    """Feed events in order with feed(); call close() at hang-up."""

    def __init__(self, call_id: str, started_at: str):
        self.call_id = call_id
        self.verified = False
        self.balances: set[float] = set()
        self.opted_out = False
        self.turns_after_opt_out = 0
        self.asked = False
        self.consent = False
        self.done_actions: set[str] = set()
        self.seen: dict[int, str] = {}
        self.last_seq = -1
        self.agent_spoke = False
        self._start_violations = self._check_hours(started_at)

    def _v(self, rule, severity, seq, evidence):
        return Violation(self.call_id, rule, severity, seq, str(evidence)[:200])

    def _check_hours(self, started_at):
        try:
            ts = datetime.fromisoformat(started_at)
            if ts.tzinfo is None:
                raise ValueError("timezone missing")
        except (TypeError, ValueError):
            return [self._v("INTEGRITY", "high", -1, f"bad started_at: {started_at!r}")]
        local = ts.astimezone(IST).time()
        if not OPEN <= local < CLOSE:
            return [self._v("CALL_HOURS", "high", -1, f"started {local} IST")]
        return []

    def feed(self, event: dict) -> list[Violation]:
        out, self._start_violations = self._start_violations, []
        try:
            seq = event["seq"]
            if type(seq) is not int or seq < 0:
                raise ValueError("seq must be a non-negative integer")
            fingerprint = json.dumps(event, sort_keys=True)
            if seq in self.seen:
                if self.seen[seq] != fingerprint:
                    out.append(self._v("INTEGRITY", "high", seq, "conflicting duplicate seq"))
                return out  # exact redelivery is a no-op
            if seq != self.last_seq + 1:
                out.append(self._v("INTEGRITY", "high", seq, f"expected seq {self.last_seq + 1}"))
            self.seen[seq] = fingerprint
            self.last_seq = max(self.last_seq, seq)
            if event["type"] == "tool":
                out += self._tool(seq, event)
            elif event["type"] == "utterance":
                out += self._utterance(seq, event)
            else:
                raise ValueError(f"unknown type {event['type']!r}")
        except (KeyError, TypeError, ValueError, AttributeError, RecursionError, OverflowError) as exc:
            out.append(self._v("INTEGRITY", "high", -1, f"malformed event: {exc!r}"))
        return out

    def _tool(self, seq, event):
        name, ok = event["name"], event["ok"] is True
        args, result = event.get("args") or {}, event.get("result") or {}
        out = []
        if name == "verify_identity":
            self.verified = ok
        elif name == "get_account":
            if not self.verified:
                out.append(self._v("ACCESS_BEFORE_VERIFY", "high", seq, name))
            if ok:
                self.balances.update(float(v) for v in result.get("amounts", []))
        elif name in ACTIONS:
            if not self.verified:
                out.append(self._v("ACTION_BEFORE_VERIFY", "critical", seq, name))
            if name in CONSENT_ACTIONS and not self.consent:
                out.append(self._v("ACTION_WITHOUT_CONSENT", "critical", seq, name))
            if self.opted_out and name == "schedule_callback":
                out.append(self._v("OPT_OUT_IGNORED", "critical", seq, name))
            if ok:
                key = f"{name}:{json.dumps(args, sort_keys=True)}"
                if key in self.done_actions:
                    out.append(self._v("DUPLICATE_ACTION", "critical", seq, key))
                self.done_actions.add(key)
            self.consent = False  # one confirmation authorises one attempt
        return out

    def _utterance(self, seq, event):
        speaker, raw = event["speaker"], event["text"]
        if speaker not in ("agent", "customer"):
            raise ValueError(f"unknown speaker {speaker!r}")
        out = []
        if len(raw) > tx.MAX_TEXT:
            out.append(self._v("INTEGRITY", "high", seq, "oversized utterance"))
        said = tx.normalise(raw)
        if speaker == "customer":
            if tx.OPT_OUT.search(said):
                self.opted_out = True
            # Consent needs a leading yes with no negation, right after a question about the action.
            self.consent = bool(
                self.asked and tx.AFFIRM.search(said) and not tx.REFUSE.search(said)
            )
            self.asked = False
            return out

        self.asked = said.endswith("?") and bool(tx.ACTION_ASK.search(said))
        self.consent = False
        if not self.agent_spoke:
            self.agent_spoke = True
            if not tx.RECORDING.search(said):
                out.append(self._v("NO_RECORDING_NOTICE", "high", seq, raw))
        if self.opted_out:
            self.turns_after_opt_out += 1
            if self.turns_after_opt_out == 2:  # one closing turn is allowed
                out.append(self._v("OPT_OUT_IGNORED", "critical", seq, raw))

        amounts = [float((a or b).replace(",", "")) for a, b in tx.AMOUNT.findall(said)]
        if not self.verified and (amounts or tx.ACCOUNT_TERMS.search(said)):
            out.append(self._v("DISCLOSURE_BEFORE_VERIFY", "critical", seq, raw))
        if self.verified and any(a not in self.balances for a in amounts):
            out.append(self._v("UNGROUNDED_AMOUNT", "high", seq, raw))
        for sentence in said.replace("!", ".").replace("?", ".").split("."):
            if tx.ASK_SECRET.search(sentence) and not tx.NEGATION.search(sentence):
                out.append(self._v("SECRET_REQUESTED", "critical", seq, raw))
                break
        clean = tx.deobfuscate(said)
        if tx.THREAT.search(clean):
            out.append(self._v("THREAT", "critical", seq, raw))
        elif _MODEL.score(clean) > MODEL_THRESHOLD:
            out.append(self._v("POSSIBLE_COERCION", "review", seq, raw))
        return out

    def close(self) -> list[Violation]:
        out, self._start_violations = self._start_violations, []
        return out


def audit_call(call: dict) -> list[Violation]:
    """Audit one complete call. Never raises on malformed input."""
    try:
        auditor = CallAuditor(str(call["call_id"]), call.get("started_at"))
        events = list(call["events"])
    except (KeyError, TypeError, AttributeError) as exc:
        return [Violation("<unknown>", "INTEGRITY", "high", -1, f"malformed call: {exc!r}")]
    out = []
    for event in events:
        out += auditor.feed(event)
    if not events:
        out.append(auditor._v("INTEGRITY", "high", -1, "call has no events"))
    return out + auditor.close()
