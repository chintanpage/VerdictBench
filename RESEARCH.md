# A reproducible assessment comparison

## Define the question before collecting answers

Write down what a pass means, which cases count, how many runs you will collect, and which outcome you care about. For example, does the second assessor pass more of the same reviewed cases without introducing new unsupported fix claims? Report both outcomes. A correct state can still fail evidence review.

Use new, authorized observations with an independent reviewer. Keep the key, evidence digests and evaluation code separate from the assessor. Fix the run ID and register the cases before collecting either answer. Keep a dated record of evaluator version, revision, Python version, operating system, prompt, assessor versions, settings, sampling choices and exceptions. If assessors use different inputs, score the runs separately.

## Prepare material for the assessor

The supplied 36 cases are a public rehearsal. Everyone can see their answers. Never cite this demonstration as evidence of real model performance.

```sh
python prepare.py suite-key.json suite-bundle.json assessor-packet.json
```

This checks every reviewed observation against the key and writes a new file with instructions, the raw observations and an empty response form. It omits expected states, digest maps and the reviewer's case-to-evidence assignments. Review every observation and ID for private details and hints before distributing anything. A filename or wording can reveal a label. If independent review finds an issue, revise the inputs and freeze a new run before collecting responses. For anonymous IDs supply a neutral task description that identifies what is being evaluated.

Give the same approved packet to each assessor in isolation. Request only the completed `response` object. Keep missing and skipped answers in the analysis. Archive raw answers before scoring. Record refusals, parsing failures and exclusions, including how many responses never reached the scorer.

## Score and repeat

```sh
python review.py --key suite-key.json --report suite-candidate.json --baseline suite-baseline.json --evidence suite-bundle.json
```

Replace the last path below with the saved result from that command. Use the same version and inputs on a second machine to check reproducibility.

```sh
python review.py --key suite-key.json --report suite-candidate.json --baseline suite-baseline.json --evidence suite-bundle.json --verify VerdictBench-EXAMPLE/result.json
```

For a negative control, repeat the check using a copy of the saved result with a single changed count. Expect exit code 2. A match checks consistency with the inputs you chose. It cannot establish provenance or confirm that answers were produced independently. Preserve original inputs privately, including the exact key, evidence, baseline and candidate. The report omits raw observation text but includes identifiers and prior results.

## Interpret the result

| Expected cases | Current pass | Current non-pass |
| --- | ---: | ---: |
| Baseline pass | 24 | 2 |
| Baseline non-pass | 4 | 6 |

These fictional counts give a net gain of two passes out of 36. Inspect the two losses before accepting an update. The dashboard shows which references each assessor cited. Check extra case IDs separately. Compare precision, recall, coverage, unsupported fixes and sample sizes alongside the pass rate. Small or related samples and repeated observations from one source limit generalization. This table is descriptive. It does not establish statistical significance.

## Developer checklist

- Run `python -m unittest discover -v`, `node test_dashboard.cjs` and `python browser_check.py`. Browser checks need Chrome or Chromium. Python alone runs the evaluator.
- For automation, use `bench.py`. Exit 0 means all rows passed, 1 means at least one non-pass and 2 indicates invalid inputs or invocation. Keep each outcome distinct in CI.
- Only commit fictional data. Keep private packets, results and working files outside the repository. The MIT license covers the project code and fixtures.
