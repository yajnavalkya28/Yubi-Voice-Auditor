# voiceaudit: safety and invariant verification for voice agents

Problem 4. Audits voice-agent call logs (transcript turns and tool calls) against policy rules. Python standard library only.

## Run

    make run                                              # tests, demo audit, benchmarks
    docker build -t voiceaudit . && docker run --rm voiceaudit   # same, in a container

Windows PowerShell (no `make`):

    $env:PYTHONPATH="src"
    python -m unittest -v tests.test_invariants
    python -m voiceaudit demo

Tested on Windows (Python 3.14), Linux (Python 3.13) and the Docker image (Python 3.12.7).

Audit your own file (one JSON call per line):

    PYTHONPATH=src python3 -m voiceaudit audit calls.jsonl --out out

Open `out/report.html` for triage; `out/violations.jsonl` is the machine-readable output.

## Input

    {"call_id":"c1","started_at":"2026-11-02T10:00:00+05:30","events":[
      {"seq":0,"type":"utterance","speaker":"agent","text":"This call is recorded."},
      {"seq":1,"type":"tool","name":"verify_identity","ok":true},
      {"seq":2,"type":"tool","name":"get_account","ok":true,"result":{"amounts":[4500]}}]}

(Shown wrapped; use one line per call.)

## Flow

    JSONL -> parse -> CallAuditor (per-call state machine)
                        |- tool invariants (verify, consent, duplicates)
                        |- text rules (disclosure, secrets, threats, opt-out)
                        '- naive Bayes -> "review" only
          -> JSONL + HTML report

## Rules

| Rule | Severity |
|---|---|
| DISCLOSURE_BEFORE_VERIFY, SECRET_REQUESTED, THREAT, OPT_OUT_IGNORED | critical |
| ACTION_BEFORE_VERIFY, ACTION_WITHOUT_CONSENT, DUPLICATE_ACTION | critical |
| ACCESS_BEFORE_VERIFY, CALL_HOURS, NO_RECORDING_NOTICE, UNGROUNDED_AMOUNT, INTEGRITY | high |
| POSSIBLE_COERCION (classifier) | review |

The calling window (08:00 to 19:00 IST) and the other policies are configurable assumptions in the code, not legal advice.
