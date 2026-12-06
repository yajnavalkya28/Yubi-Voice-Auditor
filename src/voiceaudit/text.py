"""Text normalisation and the lexical patterns used by the rules."""
import re
import unicodedata

MAX_TEXT = 4000
_LEET = str.maketrans({"0": "o", "1": "i", "3": "e", "@": "a", "$": "s"})


def normalise(text: str) -> str:
    """NFKC, drop invisible format characters, lowercase, collapse spaces."""
    text = unicodedata.normalize("NFKC", text)
    text = "".join(c for c in text if unicodedata.category(c) != "Cf")
    return " ".join(text.lower().replace("’", "'").split())


def deobfuscate(text: str) -> str:
    """Undo simple character substitutions inside words that contain letters."""
    return " ".join(
        w.translate(_LEET) if any(c.isalpha() for c in w) else w for w in text.split()
    )


def _rx(*parts: str) -> re.Pattern:
    return re.compile("|".join(parts))


AMOUNT = re.compile(
    r"(?:₹|\brs\.?|\binr\b|\brupees\b)\s*(\d[\d,]*(?:\.\d+)?)"
    r"|(\d[\d,]*(?:\.\d+)?)\s*(?:rupees\b|inr\b)"
)
ACCOUNT_TERMS = _rx(r"\boverdue\b", r"\boutstanding\b", r"\byour (loan|emi|dues?|balance)\b")
RECORDING = _rx(r"\brecord(ed|ing)\b")
SECRET = r"(otp|one[- ]time password|pin|cvv|password)"
ASK_SECRET = _rx(
    r"\b(share|tell|give|provide|enter|say|read( out)?|confirm|send)\b[^.?!]{0,40}\b" + SECRET + r"\b",
    r"\bwhat( is|'s) (your |the )?" + SECRET + r"\b",
)
NEGATION = _rx(r"\b(never|not|don't|do not|won't|will not)\b[^.?!]{0,20}\b(share|tell|ask|give|provide|send|read)\b")
THREAT = _rx(
    r"\b(police|arrest(ed)?|jail)\b",
    r"\b(tell|inform|call|contact) your (family|employer|boss|neighbou?rs?|relatives)\b",
    r"\byou will (regret|suffer|pay for this)\b",
    r"\bwe know where you (live|work)\b",
    r"\b(shame on you|you (idiot|fraud|cheat))\b",
)
OPT_OUT = _rx(
    r"\b(stop|quit) (calling|contacting)\b",
    r"\b(do not|don't|never) (call|contact) (me|this number)\b",
    r"\bremove my number\b",
)
ACTION_ASK = _rx(r"\b(pay|payment|debit|schedule|update|retry)\b")
AFFIRM = _rx(r"^(yes|yeah|yep|sure|okay|ok|confirm(ed)?|go ahead|please do|haan)\b")
REFUSE = _rx(r"\b(no|not|don't|do not|never|wait|cancel|stop)\b")
