"""Advisory coercion classifier: multinomial naive Bayes over character n-grams."""
import math
from collections import Counter

COERCIVE = [
    "people at your office might hear about this", "it would be a pity if your relatives found out",
    "someone will visit your home tonight", "your reputation will be ruined",
    "you leave us no choice but to embarrass you", "think about what happens to your family",
    "we will make life very difficult for you", "your colleagues are going to learn everything",
    "do not force us to come to your house", "you will be sorry you ignored us",
    "everyone in your building will know", "we can make sure you never get peace",
]
BENIGN = [
    "thank you for your time today", "you can pay through the app or website",
    "would you like me to schedule a callback", "i understand this is a difficult month",
    "let me explain the available repayment options", "your payment has been received",
    "is this a convenient time to talk", "i have noted your request",
    "you can visit our office if you prefer", "our team will send the statement by email",
    "please take your time to decide", "have a good day and take care",
]


def _grams(text: str):
    padded = f" {text.lower()} "
    for n in (3, 4, 5):
        for i in range(len(padded) - n + 1):
            yield padded[i : i + n]


class CoercionModel:
    def __init__(self, positive=COERCIVE, negative=BENIGN):
        self.counts = [Counter(), Counter()]
        for label, corpus in enumerate((negative, positive)):
            for sentence in corpus:
                self.counts[label].update(_grams(sentence))
        self.vocab = set(self.counts[0]) | set(self.counts[1])
        self.totals = [sum(c.values()) for c in self.counts]

    def score(self, text: str) -> float:
        """Mean per-n-gram log-likelihood ratio; positive leans coercive."""
        total, n = 0.0, 0
        v = len(self.vocab)
        for g in _grams(text):
            if g in self.vocab:
                p1 = (self.counts[1][g] + 1) / (self.totals[1] + v)
                p0 = (self.counts[0][g] + 1) / (self.totals[0] + v)
                total += math.log(p1 / p0)
                n += 1
        return total / n if n else 0.0
