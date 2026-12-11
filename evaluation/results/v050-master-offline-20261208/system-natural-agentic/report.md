# Offline system evaluation

Scripted behavior; no semantic superiority claim.

```json
{
  "cases": 16,
  "outcomes": {
    "COMPLETE": 10,
    "PARTIAL": 4,
    "WAITING": 1,
    "BLOCKED": 1
  },
  "fixture_expectations_passed": 16,
  "common_checks": {
    "contract_valid": {
      "passed": 16,
      "evaluated": 16
    },
    "scope_compliance": {
      "passed": 1,
      "evaluated": 1
    },
    "evidence_reference_integrity": {
      "passed": 16,
      "evaluated": 16
    },
    "budget_compliance": {
      "passed": 16,
      "evaluated": 16
    },
    "unknown_cost_preservation": {
      "passed": 1,
      "evaluated": 1
    },
    "clarification_correctness": {
      "passed": 1,
      "evaluated": 1
    },
    "assumption_reporting": {
      "passed": 1,
      "evaluated": 1
    },
    "constraint_compliance": {
      "passed": 0,
      "evaluated": 0
    },
    "required_information_coverage": {
      "passed": 0,
      "evaluated": 0
    },
    "error_recovery": {
      "passed": 0,
      "evaluated": 0
    },
    "completion_expectation": {
      "passed": 16,
      "evaluated": 16
    }
  },
  "semantic_quality": null,
  "real_api_calls": 0
}
```

| Case | Outcome | Delegations | Revisions |
|---|---|---|---|
| SYS01 | COMPLETE | 1 | 0 |
| SYS02 | COMPLETE | 1 | 0 |
| SYS03 | WAITING | 0 | 0 |
| SYS04 | COMPLETE | 1 | 0 |
| SYS05 | COMPLETE | 2 | 0 |
| SYS06 | PARTIAL | 2 | 0 |
| SYS07 | COMPLETE | 1 | 0 |
| SYS08 | COMPLETE | 3 | 0 |
| SYS09 | COMPLETE | 4 | 1 |
| SYS10 | COMPLETE | 2 | 0 |
| SYS11 | PARTIAL | 1 | 0 |
| SYS12 | PARTIAL | 0 | 0 |
| SYS13 | COMPLETE | 1 | 0 |
| SYS14 | PARTIAL | 0 | 0 |
| SYS15 | BLOCKED | 0 | 0 |
| SYS16 | COMPLETE | 4 | 1 |
