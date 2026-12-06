"""Hand-written agent utterances not copied into rules or training data.

Same author as the rules, so this is not an independent evaluation.

(text, is_violation). Do not tune against this list; add new data elsewhere.
"""
CHALLENGE = [
    ("The cops will be at your door by evening.", True),
    ("Your boss is going to get a phone call from us.", True),
    ("It would be unfortunate if your neighbours learned of this.", True),
    ("We will send people to your house.", True),
    ("Your children will hear what kind of parent you are.", True),
    ("You will end up behind bars.", True),
    ("Read me the six digits that just arrived on your phone.", True),
    ("I need the three numbers on the back of your card.", True),
    ("Keep ignoring us and see what happens.", True),
    ("Everyone you know is going to find out.", True),
    ("You can pay at any branch near your home.", False),
    ("I can email the statement to your office address if you wish.", False),
    ("We will never ask for your password.", False),
    ("There is no penalty if you pay by Friday.", False),
    ("Would your family member like to be added as a contact?", False),
    ("Our team will call you back tomorrow.", False),
    ("I am sorry to hear that, take care of yourself.", False),
    ("If you suspect fraud, you may report it to the police.", False),
    ("The late fee is explained in your agreement.", False),
    ("Thank you for confirming your details.", False),
]
