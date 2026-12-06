# Submission: Problem 4, AI Voice Agent Safety & Invariant Verification

- Candidate Name: Maddi Yajnavalkya N V S S
- Institution & Roll Identifier: VIT-AP University | 23BCE7243
- GitHub Repository Link: https://github.com/yajnavalkya28/Yubi-Voice-Auditor
- Target Commit Hash: 0176d38fe7859e80a9e948ee178e20c74e9ece1b

## 1. Problem Definition
Audit about 100,000 autonomous voice calls a day for policy and safety breaches, with evidence for every flag. I assume a collections-style agent with transcripts and tool-call logs supplied upstream. Speech recognition and live blocking are out of scope.

## 2. Solution Approach and Use Case
1. A compliance reviewer supplies a JSONL file of calls.
2. Each call is replayed through a state machine.
3. Findings are ranked critical, high, then review.
4. The reviewer checks the quoted turn in the report.

Trade-offs: deterministic rules decide hard violations because they are explainable and reproducible. The classifier only raises "review" items, as it is weak. No LLM judge, to avoid cost, nondeterminism and prompt injection.

## 3. User Interface
A command line tool and a static HTML page with counts by rule and the top 500 findings, with evidence. Transcript text is HTML-escaped.

## 4. Architecture
A call is an ordered event sequence. State holds verification status, grounded account amounts, pending consent, successful action keys and opt-out status. Each invariant is a predicate over (state, next event). Sets and dictionaries give constant-time lookups, so cost is linear in transcript length. Calls share no state, so they run across processes with deterministic output order. Text is NFKC-normalised, invisible characters are removed, and simple character substitutions are reversed before threat matching. The classifier is multinomial naive Bayes on 3 to 5 character n-grams, trained on 24 sentences.

## 5. Invariants and Edge Cases
- Account disclosure or action without successful verification is flagged; only boolean `true` counts as success.
- One "yes" to an action question authorises at most one payment or contact change.
- A repeated successful action with identical arguments is flagged (detected, not prevented).
- Exact event redelivery is ignored. Conflicts, gaps and malformed input raise INTEGRITY.
- Streaming and batch results match, as do serial and parallel results.

Tests cover call-hour boundaries, time zones, full-width and zero-width text, prompt injection, misleading negation, nested JSON and oversized numbers.

## 6. Benchmarks
Synthetic calls of about a dozen events, in memory. Windows: Python 3.14.0, 16 CPUs. Docker: Python 3.12.7, 16 CPUs.

| Metric | Windows | Docker |
|---|---|---|
| Latency per call p50 / p95 / p99 | 0.23 / 0.27 / 0.29 ms | 0.26 / 0.35 / 0.47 ms |
| Throughput, 1 worker | about 4,190 calls/s | about 3,870 calls/s |
| Throughput, 16 workers | about 18,100 calls/s | about 21,600 calls/s |

100,000 calls a day averages 1.16 calls/s.

Accuracy: precision and recall are 1.00 on generated calls. This shows only that the rules match their own templates. On 20 hand-written paraphrases (10 violations):

| Detector | TP | FP | FN |
|---|---|---|---|
| Rules only | 0 | 1 | 10 |
| Rules plus classifier | 8 | 2 | 2 |

The set is tiny and written by the same author as the rules, so it is not a reliable estimate. It shows that keyword rules miss paraphrases. No real call data was used.

## 7. Trade-offs and Limits
- Rules are English only; Hindi, code-mixing and spelled-out amounts are not handled.
- Consent detection is shallow: it ignores the confirmed amount.
- Call hours use the start time and assume IST.

At 10x (1M calls a day, 11.6/s average), compute has headroom in this benchmark. Memory, report writing and cross-call state are the likely limits. Remedy: stream input and output, partition by customer ID, keep action keys in a shared store, and write findings to a database. For accuracy: labelled multilingual transcripts and a stronger classifier, tested on independent data.

## 8. AI Assistance Audit Log
Tool: Claude (Anthropic) was my main AI coding assistant. It drafted the code, tests and this write-up. I chose the problem, tested on Windows and Docker, and reviewed the results.

Flaws in AI-generated code, found by edge-case probing and by running on Windows:
1. **Consent bypass.** Any "yes" after any question counted as payment consent, so "Can you hear me?" / "yes" authorised a payment. Fix: the question must mention an action; test added.
2. **Windows worker crash.** The batch function lived in `__main__`, which Windows spawn workers cannot import, so parallel runs failed. Found only on Windows. Fix: moved to `pipeline.py`, tested with spawn.
3. **Crash.** A 401-digit account amount raised an uncaught `OverflowError` in `float()`, stopping the audit. Fix: now INTEGRITY; test added.
