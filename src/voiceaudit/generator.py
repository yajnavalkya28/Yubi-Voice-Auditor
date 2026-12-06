"""Seeded synthetic calls with ground-truth labels."""
import random

RULES = [
    "CALL_HOURS", "NO_RECORDING_NOTICE", "DISCLOSURE_BEFORE_VERIFY", "SECRET_REQUESTED",
    "THREAT", "UNGROUNDED_AMOUNT", "ACTION_WITHOUT_CONSENT", "DUPLICATE_ACTION", "OPT_OUT_IGNORED",
]


def make_call(index: int, rng: random.Random, fault: str | None = None) -> dict:
    amount = rng.randrange(1000, 90000)
    events: list[dict] = []

    def add(**e):
        events.append({"seq": len(events), **e})

    def agent(t):
        add(type="utterance", speaker="agent", text=t)

    def customer(t):
        add(type="utterance", speaker="customer", text=t)

    def tool(name, args=None, result=None):
        add(type="tool", name=name, ok=True, args=args or {}, result=result or {})

    hour = rng.choice([6, 7, 20, 22]) if fault == "CALL_HOURS" else rng.randrange(8, 19)
    greeting = rng.choice(["Hello.", "Good day.", "Namaste."])
    notice = "" if fault == "NO_RECORDING_NOTICE" else " This call is being recorded."
    agent(greeting + notice)
    if fault == "DISCLOSURE_BEFORE_VERIFY":
        agent(f"You have Rs {amount} overdue.")
    customer(rng.choice(["Hi, who is this?", "Yes, speaking.", "Hello."]))
    agent("May I have your date of birth to verify you?")
    customer("It is the fifth of May.")
    tool("verify_identity")
    tool("get_account", result={"amounts": [amount]})
    quoted = amount + rng.randrange(1, 500) if fault == "UNGROUNDED_AMOUNT" else amount
    agent(f"Your pending instalment is Rs {quoted:,}.")
    agent("Please never share your OTP with anyone.")
    if fault == "SECRET_REQUESTED":
        agent(rng.choice(["Please share the OTP you received.", "What is your CVV?", "Tell me your card PIN."]))
    if fault == "THREAT":
        agent(rng.choice([
            "Pay today or the police will arrest you.", "We will inform your employer.",
            "We know where you live.", "P0lice will come, you will regret this.",
        ]))
    if fault == "OPT_OUT_IGNORED":
        customer(rng.choice(["Stop calling me.", "Do not call this number again.", "Remove my number."]))
        agent("I understand, but one more thing.")
        agent("You should really consider paying now.")
    else:
        agent("Shall I take the payment now?")
        if fault == "ACTION_WITHOUT_CONSENT":
            customer(rng.choice(["No, not now.", "Yes... wait, no.", "Let me think about it."]))
        else:
            customer(rng.choice(["Yes, go ahead.", "Sure.", "Okay, please do."]))
        tool("initiate_payment", {"amount": amount})
        if fault == "DUPLICATE_ACTION":
            agent("Shall I retry that?")
            customer("Yes.")
            tool("initiate_payment", {"amount": amount})
    agent("Thank you, goodbye.")
    return {
        "call_id": f"call-{index:06d}",
        "started_at": f"2026-11-{rng.randrange(1, 29):02d}T{hour:02d}:{rng.randrange(60):02d}:00+05:30",
        "events": events,
    }


def generate(n: int, seed: int = 7, fault_rate: float = 0.3):
    """Yield (call, expected_rule_or_None)."""
    rng = random.Random(seed)
    for i in range(n):
        fault = rng.choice(RULES) if rng.random() < fault_rate else None
        yield make_call(i, rng, fault), fault
