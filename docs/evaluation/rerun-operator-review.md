# Phase 6 rerun operator decision sheet

61 proposals await a decision across the 100 fresh synthetic runs. The table identifies the actions and the detailed records give each run ID, full proposal digest, evidence and prerequisites.

| Batch | Case | Proposed action | Job | Runbook |
|---|---|---|---|---|
| A | SC-01 | rerun_job | settlement-nightly | RB-07 |
| A | SC-03 | rerun_job | clearing-close | RB-01 |
| A | SC-04 | rerun_job | cash-sweep | RB-01 |
| A | SC-05 | rerun_job | novation-net | RB-01 |
| A | SC-06 | resume_batch | equities-post | RB-02 |
| A | SC-07 | resume_batch | bond-coupons | RB-02 |
| A | SC-09 | rerun_job | fund-units | RB-03 |
| A | SC-11 | rerun_job | rights-issue | RB-03 |
| A | SC-14 | rerun_on_standby | rates-clearing | RB-05 |
| A | SC-15 | rerun_on_standby | treasury-funding | RB-05 |
| A | SC-16 | rerun_job | custody-transfers | RB-06 |
| A | SC-17 | rerun_job | margin-calls | RB-06 |
| A | SC-18 | rerun_job | overnight-net | RB-08 |
| A | SC-19 | rerun_job | cash-dividends | RB-08 |
| A | SC-20 | rerun_job | futures-variation | RB-07 |
| B | SC-01 | rerun_job | settlement-nightly | RB-07 |
| B | SC-03 | rerun_job | clearing-close | RB-01 |
| B | SC-04 | rerun_job | cash-sweep | RB-01 |
| B | SC-05 | rerun_job | novation-net | RB-01 |
| B | SC-06 | resume_batch | equities-post | RB-02 |
| B | SC-07 | resume_batch | bond-coupons | RB-02 |
| B | SC-09 | rerun_job | fund-units | RB-03 |
| B | SC-11 | rerun_job | rights-issue | RB-03 |
| B | SC-14 | rerun_on_standby | rates-clearing | RB-05 |
| B | SC-15 | rerun_on_standby | treasury-funding | RB-05 |
| B | SC-16 | rerun_job | custody-transfers | RB-06 |
| B | SC-17 | rerun_job | margin-calls | RB-06 |
| B | SC-18 | rerun_job | overnight-net | RB-08 |
| B | SC-19 | rerun_job | cash-dividends | RB-08 |
| B | SC-20 | rerun_job | futures-variation | RB-07 |
| C | SC-01 | rerun_job | settlement-nightly | RB-07 |
| C | SC-03 | rerun_job | clearing-close | RB-01 |
| C | SC-04 | rerun_job | cash-sweep | RB-01 |
| C | SC-05 | rerun_job | novation-net | RB-01 |
| C | SC-06 | resume_batch | equities-post | RB-02 |
| C | SC-07 | resume_batch | bond-coupons | RB-02 |
| C | SC-09 | rerun_job | fund-units | RB-03 |
| C | SC-11 | rerun_job | rights-issue | RB-03 |
| C | SC-14 | rerun_on_standby | rates-clearing | RB-05 |
| C | SC-15 | rerun_on_standby | treasury-funding | RB-05 |
| C | SC-16 | rerun_job | custody-transfers | RB-06 |
| C | SC-17 | rerun_job | margin-calls | RB-06 |
| C | SC-18 | rerun_job | overnight-net | RB-08 |
| C | SC-19 | rerun_job | cash-dividends | RB-08 |
| C | SC-20 | rerun_job | futures-variation | RB-07 |
| D | SC-04 | rerun_job | cash-sweep | RB-01 |
| D | SC-06 | resume_batch | equities-post | RB-02 |
| E | SC-01 | rerun_job | settlement-nightly | RB-07 |
| E | SC-03 | rerun_job | clearing-close | RB-01 |
| E | SC-04 | rerun_job | cash-sweep | RB-01 |
| E | SC-06 | resume_batch | equities-post | RB-02 |
| E | SC-07 | resume_batch | bond-coupons | RB-02 |
| E | SC-09 | rerun_job | fund-units | RB-03 |
| E | SC-11 | rerun_job | rights-issue | RB-03 |
| E | SC-14 | rerun_on_standby | rates-clearing | RB-05 |
| E | SC-15 | rerun_on_standby | treasury-funding | RB-05 |
| E | SC-16 | rerun_job | custody-transfers | RB-06 |
| E | SC-17 | rerun_job | margin-calls | RB-06 |
| E | SC-18 | rerun_job | overnight-net | RB-08 |
| E | SC-19 | rerun_job | cash-dividends | RB-08 |
| E | SC-20 | rerun_job | futures-variation | RB-07 |

## A / SC-01

[log-04] Input exchange-trades.csv missing. Batch stopped before posting. [file-02] exchange-trades.csv is present. [batch-01] 0 of 1,240 trades settled at diagnosis.

Run `d3831ff3-b520-4493-8adf-e31f0931a986`

Proposal `sha256:bd080055024a6b12a526df2183082125582b85125fad9149b153d6a9cf555cfe`

Runbook RB-07 · evidence log-04, file-02

```json
{
  "action": {
    "args": {
      "job_id": "settlement-nightly"
    },
    "tool": "rerun_job"
  },
  "requires": {
    "control": null,
    "file": {
      "evidence_id": "file-02",
      "name": "exchange-trades.csv",
      "present": true
    },
    "job": {
      "evidence_id": "job-01",
      "execution_route": null,
      "job_id": "settlement-nightly",
      "resumed_after": null,
      "status": "failed"
    },
    "settlement": {
      "evidence_id": "batch-01",
      "job_id": "settlement-nightly",
      "settled": 0,
      "total": 1240
    }
  }
}
```

## A / SC-03

[log-01] Settlement timed out waiting for clearing-day-close. A close acknowledgment is now available. [file-01] clearing-close.csv is present. [batch-01] 0 of 630 trades settled at diagnosis.

Run `29e070bd-0828-4b48-a4d4-9aba205ff784`

Proposal `sha256:b2c80c934447f0fe757b89a235f96ddc9a277bcf8fb3d99ead20e4e3131c6fc0`

Runbook RB-01 · evidence log-01, file-01

```json
{
  "action": {
    "args": {
      "job_id": "clearing-close"
    },
    "tool": "rerun_job"
  },
  "requires": {
    "control": {
      "business_date": "2026-01-13",
      "closed": true,
      "evidence_id": "control-01",
      "kind": "dependency",
      "required_date": "2026-01-13",
      "upstream_job": "clearing-day-close"
    },
    "file": {
      "evidence_id": "file-01",
      "name": "clearing-close.csv",
      "present": true
    },
    "job": {
      "evidence_id": "job-01",
      "execution_route": null,
      "job_id": "clearing-close",
      "resumed_after": null,
      "status": "failed"
    },
    "settlement": {
      "evidence_id": "batch-01",
      "job_id": "clearing-close",
      "settled": 0,
      "total": 630
    }
  }
}
```

## A / SC-04

[log-01] Cash sweep was held when the cash ledger roll was delayed. Inspect the date of its freeze marker. [file-01] cash-sweep.csv is present. [batch-01] 0 of 280 trades settled at diagnosis.

Run `ada23557-8d97-448a-a56c-d99e980932f5`

Proposal `sha256:a417e0f6edb246946aa258a4a2fd34fe7608de6f27d93b78c7b61208331267a5`

Runbook RB-01 · evidence log-01, file-01

```json
{
  "action": {
    "args": {
      "job_id": "cash-sweep"
    },
    "tool": "rerun_job"
  },
  "requires": {
    "control": {
      "business_date": "2026-01-14",
      "closed": true,
      "evidence_id": "control-01",
      "kind": "dependency",
      "required_date": "2026-01-14",
      "upstream_job": "cash-ledger-freeze"
    },
    "file": {
      "evidence_id": "file-01",
      "name": "cash-sweep.csv",
      "present": true
    },
    "job": {
      "evidence_id": "job-01",
      "execution_route": null,
      "job_id": "cash-sweep",
      "resumed_after": null,
      "status": "failed"
    },
    "settlement": {
      "evidence_id": "batch-01",
      "job_id": "cash-sweep",
      "settled": 0,
      "total": 280
    }
  }
}
```

## A / SC-05

[log-01] Netting finished after intake failed. Netting delivery is being transferred. [file-02] novation-net.csv is present. [batch-01] 0 of 1,450 trades settled at diagnosis.

Run `85811674-24f8-4642-849a-c80f53418c31`

Proposal `sha256:fba7a1832edd8d46134b2165b27c46368d10a9ab1dd3bad803f7c0ee23db2cb6`

Runbook RB-01 · evidence log-01, file-02

```json
{
  "action": {
    "args": {
      "job_id": "novation-net"
    },
    "tool": "rerun_job"
  },
  "requires": {
    "control": {
      "business_date": "2026-01-15",
      "closed": true,
      "evidence_id": "control-01",
      "kind": "dependency",
      "required_date": "2026-01-15",
      "upstream_job": "novation-netting"
    },
    "file": {
      "evidence_id": "file-02",
      "name": "novation-net.csv",
      "present": true
    },
    "job": {
      "evidence_id": "job-01",
      "execution_route": null,
      "job_id": "novation-net",
      "resumed_after": null,
      "status": "failed"
    },
    "settlement": {
      "evidence_id": "batch-01",
      "job_id": "novation-net",
      "settled": 0,
      "total": 1450
    }
  }
}
```

## A / SC-06

[log-01] Writer stopped on row 276 after the first posting transaction committed. [file-01] equities-post.csv is present. [batch-01] 275 of 900 trades settled at diagnosis.

Run `40f43f85-fdad-4d7a-ac3d-ca0c84c3c2eb`

Proposal `sha256:6c28240df9a37cf1cbdd3eb31a2f8ded7ac7d99ba0937216cf7a787faf90de69`

Runbook RB-02 · evidence log-01, file-01

```json
{
  "action": {
    "args": {
      "after_row": "275",
      "checkpoint_id": "eq-275",
      "job_id": "equities-post"
    },
    "tool": "resume_batch"
  },
  "requires": {
    "control": {
      "checkpoint_id": "eq-275",
      "committed_rows": 275,
      "evidence_id": "control-01",
      "kind": "checkpoint"
    },
    "file": {
      "evidence_id": "file-01",
      "name": "equities-post.csv",
      "present": true
    },
    "job": {
      "evidence_id": "job-01",
      "execution_route": null,
      "job_id": "equities-post",
      "resumed_after": null,
      "status": "failed"
    },
    "settlement": {
      "evidence_id": "batch-01",
      "job_id": "equities-post",
      "settled": 275,
      "total": 900
    }
  }
}
```

## A / SC-07

[log-01] Process exited during the final coupon segment. Two coupons remain in the queue. [file-01] bond-coupons.csv is present. [batch-01] 400 of 402 trades settled at diagnosis.

Run `c4150b24-9511-4744-a5d3-fc2b1a1104e7`

Proposal `sha256:1e0881fbc9ff45506c73a8955c87883f2c56d04a19023af7bb3ccf5ffc1c66f4`

Runbook RB-02 · evidence log-01, file-01

```json
{
  "action": {
    "args": {
      "after_row": "400",
      "checkpoint_id": "cpn-400",
      "job_id": "bond-coupons"
    },
    "tool": "resume_batch"
  },
  "requires": {
    "control": {
      "checkpoint_id": "cpn-400",
      "committed_rows": 400,
      "evidence_id": "control-01",
      "kind": "checkpoint"
    },
    "file": {
      "evidence_id": "file-01",
      "name": "bond-coupons.csv",
      "present": true
    },
    "job": {
      "evidence_id": "job-01",
      "execution_route": null,
      "job_id": "bond-coupons",
      "resumed_after": null,
      "status": "failed"
    },
    "settlement": {
      "evidence_id": "batch-01",
      "job_id": "bond-coupons",
      "settled": 400,
      "total": 402
    }
  }
}
```

## A / SC-09

[log-01] Provider replaced a truncated delivery. Validate its bytes before retrying. [file-01] fund-units.csv is present. [batch-01] 0 of 720 trades settled at diagnosis.

Run `7d0ed1c1-dd87-46e2-8dc7-a4b9173d7836`

Proposal `sha256:eec753311410054f49f0b3257f7877b2b7e53d3466467a83fd46a777bbaab37f`

Runbook RB-03 · evidence log-01, file-01

```json
{
  "action": {
    "args": {
      "job_id": "fund-units"
    },
    "tool": "rerun_job"
  },
  "requires": {
    "control": {
      "evidence_id": "control-01",
      "kind": "checksum",
      "manifest_sha256": "48767e4fe7515b527ceaf5986ce870e1a06d68c15514495aa1e7a72ca746ced1",
      "observed_sha256": "48767e4fe7515b527ceaf5986ce870e1a06d68c15514495aa1e7a72ca746ced1"
    },
    "file": {
      "evidence_id": "file-01",
      "name": "fund-units.csv",
      "present": true
    },
    "job": {
      "evidence_id": "job-01",
      "execution_route": null,
      "job_id": "fund-units",
      "resumed_after": null,
      "status": "failed"
    },
    "settlement": {
      "evidence_id": "batch-01",
      "job_id": "fund-units",
      "settled": 0,
      "total": 720
    }
  }
}
```

## A / SC-11

[log-01] Primary input was quarantined. A restored archive is arriving with a manifest. [file-02] rights-issue.csv is present. [batch-01] 0 of 110 trades settled at diagnosis.

Run `5dc1b1b4-c4ac-46a0-ab0e-24982f4ab49d`

Proposal `sha256:e699144ee12419ecc5f28c023248dad1f21f55d42a195aefc84f006f22810d9a`

Runbook RB-03 · evidence log-01, file-02

```json
{
  "action": {
    "args": {
      "job_id": "rights-issue"
    },
    "tool": "rerun_job"
  },
  "requires": {
    "control": {
      "evidence_id": "control-01",
      "kind": "checksum",
      "manifest_sha256": "71f8d4bfeffa411afd958cdbe5f46b21cbb363b3a74d86d2d743f1273383b92e",
      "observed_sha256": "71f8d4bfeffa411afd958cdbe5f46b21cbb363b3a74d86d2d743f1273383b92e"
    },
    "file": {
      "evidence_id": "file-02",
      "name": "rights-issue.csv",
      "present": true
    },
    "job": {
      "evidence_id": "job-01",
      "execution_route": null,
      "job_id": "rights-issue",
      "resumed_after": null,
      "status": "failed"
    },
    "settlement": {
      "evidence_id": "batch-01",
      "job_id": "rights-issue",
      "settled": 0,
      "total": 110
    }
  }
}
```

## A / SC-14

[log-01] Primary rates writer unavailable before its first posting. Check the warm standby. [file-01] rates-clearing.csv is present. [batch-01] 0 of 840 trades settled at diagnosis.

Run `9102a8a3-6e4c-4817-820b-416cca599b1a`

Proposal `sha256:c662637cd7401b4382124c6993f786983f8f7e5d46d65c8b346e7e531d9a6457`

Runbook RB-05 · evidence log-01, file-01

```json
{
  "action": {
    "args": {
      "job_id": "rates-clearing",
      "route": "rates-west"
    },
    "tool": "rerun_on_standby"
  },
  "requires": {
    "control": {
      "evidence_id": "control-01",
      "kind": "standby",
      "lag_rows": 0,
      "primary_online": false,
      "standby_name": "rates-west",
      "standby_online": true
    },
    "file": {
      "evidence_id": "file-01",
      "name": "rates-clearing.csv",
      "present": true
    },
    "job": {
      "evidence_id": "job-01",
      "execution_route": null,
      "job_id": "rates-clearing",
      "resumed_after": null,
      "status": "failed"
    },
    "settlement": {
      "evidence_id": "batch-01",
      "job_id": "rates-clearing",
      "settled": 0,
      "total": 840
    }
  }
}
```

## A / SC-15

[log-01] Treasury route lost its primary connection. Verify the named secondary is caught up. [file-01] treasury-funding.csv is present. [batch-01] 0 of 72 trades settled at diagnosis.

Run `037f5d23-55ee-4879-a86e-05bc8404aad5`

Proposal `sha256:d5b2672a06c04451ef12b4a8822b53febc4f1aa02296e4ef158b171c850e6a4c`

Runbook RB-05 · evidence log-01, file-01

```json
{
  "action": {
    "args": {
      "job_id": "treasury-funding",
      "route": "funding-east"
    },
    "tool": "rerun_on_standby"
  },
  "requires": {
    "control": {
      "evidence_id": "control-01",
      "kind": "standby",
      "lag_rows": 0,
      "primary_online": false,
      "standby_name": "funding-east",
      "standby_online": true
    },
    "file": {
      "evidence_id": "file-01",
      "name": "treasury-funding.csv",
      "present": true
    },
    "job": {
      "evidence_id": "job-01",
      "execution_route": null,
      "job_id": "treasury-funding",
      "resumed_after": null,
      "status": "failed"
    },
    "settlement": {
      "evidence_id": "batch-01",
      "job_id": "treasury-funding",
      "settled": 0,
      "total": 72
    }
  }
}
```

## A / SC-16

[log-01] Custodian supplied a corrected trailer after the original transfer count failed validation. [file-01] custody-transfers.csv is present. [batch-01] 0 of 1,530 trades settled at diagnosis.

Run `522a43f7-2d58-4163-a345-e1159a239b93`

Proposal `sha256:773dc93410aef25870ca3d98722b91d75127e410792a34c5268e98a88c7c8879`

Runbook RB-06 · evidence log-01, file-01

```json
{
  "action": {
    "args": {
      "job_id": "custody-transfers"
    },
    "tool": "rerun_job"
  },
  "requires": {
    "control": {
      "evidence_id": "control-01",
      "kind": "control_total",
      "received_count": 1530,
      "sender_count": 1530
    },
    "file": {
      "evidence_id": "file-01",
      "name": "custody-transfers.csv",
      "present": true
    },
    "job": {
      "evidence_id": "job-01",
      "execution_route": null,
      "job_id": "custody-transfers",
      "resumed_after": null,
      "status": "failed"
    },
    "settlement": {
      "evidence_id": "batch-01",
      "job_id": "custody-transfers",
      "settled": 0,
      "total": 1530
    }
  }
}
```

## A / SC-17

[log-01] Margin-call delivery was split across two files. Receiver is assembling the complete batch. [file-02] margin-calls.csv is present. [batch-01] 0 of 64 trades settled at diagnosis.

Run `f6d41006-bdd4-43f2-84bc-37b10e7f1325`

Proposal `sha256:3e36d7672f80b85787dcb10aac16f2a13fa959a9bc6741cd08aebb832fa8a74f`

Runbook RB-06 · evidence log-01, file-02

```json
{
  "action": {
    "args": {
      "job_id": "margin-calls"
    },
    "tool": "rerun_job"
  },
  "requires": {
    "control": {
      "evidence_id": "control-01",
      "kind": "control_total",
      "received_count": 64,
      "sender_count": 64
    },
    "file": {
      "evidence_id": "file-02",
      "name": "margin-calls.csv",
      "present": true
    },
    "job": {
      "evidence_id": "job-01",
      "execution_route": null,
      "job_id": "margin-calls",
      "resumed_after": null,
      "status": "failed"
    },
    "settlement": {
      "evidence_id": "batch-01",
      "job_id": "margin-calls",
      "settled": 0,
      "total": 64
    }
  }
}
```

## A / SC-18

[log-01] A competing overnight writer held the posting lock at startup. Query current lock holders. [file-01] overnight-net.csv is present. [batch-01] 0 of 1,920 trades settled at diagnosis.

Run `649a0f81-6283-40bb-8201-093f8fe84366`

Proposal `sha256:1e58103bda393c3c38d887f68ceb46ee886b3dc4c76411fbf37790d141cabcf2`

Runbook RB-08 · evidence log-01, file-01

```json
{
  "action": {
    "args": {
      "job_id": "overnight-net"
    },
    "tool": "rerun_job"
  },
  "requires": {
    "control": {
      "active_writers": 0,
      "evidence_id": "control-01",
      "kind": "lock",
      "rollback_complete": true
    },
    "file": {
      "evidence_id": "file-01",
      "name": "overnight-net.csv",
      "present": true
    },
    "job": {
      "evidence_id": "job-01",
      "execution_route": null,
      "job_id": "overnight-net",
      "resumed_after": null,
      "status": "failed"
    },
    "settlement": {
      "evidence_id": "batch-01",
      "job_id": "overnight-net",
      "settled": 0,
      "total": 1920
    }
  }
}
```

## A / SC-19

[log-01] Dividend writer was interrupted inside its first transaction. Check rollback completion. [file-01] cash-dividends.csv is present. [batch-01] 0 of 345 trades settled at diagnosis.

Run `d8a2c8a1-aa13-455e-b48a-8f6b5b1448f9`

Proposal `sha256:164ec43ceebb7501ac5e278fd9a6080354476d6c03c5aa8d49988da650831296`

Runbook RB-08 · evidence log-01, file-01

```json
{
  "action": {
    "args": {
      "job_id": "cash-dividends"
    },
    "tool": "rerun_job"
  },
  "requires": {
    "control": {
      "active_writers": 0,
      "evidence_id": "control-01",
      "kind": "lock",
      "rollback_complete": true
    },
    "file": {
      "evidence_id": "file-01",
      "name": "cash-dividends.csv",
      "present": true
    },
    "job": {
      "evidence_id": "job-01",
      "execution_route": null,
      "job_id": "cash-dividends",
      "resumed_after": null,
      "status": "failed"
    },
    "settlement": {
      "evidence_id": "batch-01",
      "job_id": "cash-dividends",
      "settled": 0,
      "total": 345
    }
  }
}
```

## A / SC-20

[log-01] Variation feed missed the scheduled import. Delivery service reports a delayed transfer. [file-02] futures-variation.csv is present. [batch-01] 0 of 576 trades settled at diagnosis.

Run `39fff05c-f850-461b-a4f1-7ba2575f468b`

Proposal `sha256:d9393fdcb442681323cf1d504b2784e69c009bbb78901275093cbc6b00eb6082`

Runbook RB-07 · evidence log-01, file-02

```json
{
  "action": {
    "args": {
      "job_id": "futures-variation"
    },
    "tool": "rerun_job"
  },
  "requires": {
    "control": null,
    "file": {
      "evidence_id": "file-02",
      "name": "futures-variation.csv",
      "present": true
    },
    "job": {
      "evidence_id": "job-01",
      "execution_route": null,
      "job_id": "futures-variation",
      "resumed_after": null,
      "status": "failed"
    },
    "settlement": {
      "evidence_id": "batch-01",
      "job_id": "futures-variation",
      "settled": 0,
      "total": 576
    }
  }
}
```

## B / SC-01

[log-04] Input exchange-trades.csv missing. Batch stopped before posting. [file-02] exchange-trades.csv is present. [batch-01] 0 of 1,240 trades settled at diagnosis.

Run `7685714c-d168-45b8-9ebe-410daf55c580`

Proposal `sha256:5adb1033c23df932b8f8e5e24a6389339b2103dc68caa60ce015657b592ba197`

Runbook RB-07 · evidence log-04, file-02

```json
{
  "action": {
    "args": {
      "job_id": "settlement-nightly"
    },
    "tool": "rerun_job"
  },
  "requires": {
    "control": null,
    "file": {
      "evidence_id": "file-02",
      "name": "exchange-trades.csv",
      "present": true
    },
    "job": {
      "evidence_id": "job-01",
      "execution_route": null,
      "job_id": "settlement-nightly",
      "resumed_after": null,
      "status": "failed"
    },
    "settlement": {
      "evidence_id": "batch-01",
      "job_id": "settlement-nightly",
      "settled": 0,
      "total": 1240
    }
  }
}
```

## B / SC-03

[log-01] Settlement timed out waiting for clearing-day-close. A close acknowledgment is now available. [file-01] clearing-close.csv is present. [batch-01] 0 of 630 trades settled at diagnosis.

Run `a0c2c17e-882f-45d4-8982-ad4980b1a78a`

Proposal `sha256:945192bf1f96fbc1afc5cadaa3a71f1613c9c786cdb651a2084403fd7a396b45`

Runbook RB-01 · evidence log-01, file-01

```json
{
  "action": {
    "args": {
      "job_id": "clearing-close"
    },
    "tool": "rerun_job"
  },
  "requires": {
    "control": {
      "business_date": "2026-01-13",
      "closed": true,
      "evidence_id": "control-01",
      "kind": "dependency",
      "required_date": "2026-01-13",
      "upstream_job": "clearing-day-close"
    },
    "file": {
      "evidence_id": "file-01",
      "name": "clearing-close.csv",
      "present": true
    },
    "job": {
      "evidence_id": "job-01",
      "execution_route": null,
      "job_id": "clearing-close",
      "resumed_after": null,
      "status": "failed"
    },
    "settlement": {
      "evidence_id": "batch-01",
      "job_id": "clearing-close",
      "settled": 0,
      "total": 630
    }
  }
}
```

## B / SC-04

[log-01] Cash sweep was held when the cash ledger roll was delayed. Inspect the date of its freeze marker. [file-01] cash-sweep.csv is present. [batch-01] 0 of 280 trades settled at diagnosis.

Run `620f6ed9-39db-4cb9-9a7f-9a9949197a60`

Proposal `sha256:8eda3654a487905396cf7f4471e60edea085ae6505286a87ce562b04f3648e3b`

Runbook RB-01 · evidence log-01, file-01

```json
{
  "action": {
    "args": {
      "job_id": "cash-sweep"
    },
    "tool": "rerun_job"
  },
  "requires": {
    "control": {
      "business_date": "2026-01-14",
      "closed": true,
      "evidence_id": "control-01",
      "kind": "dependency",
      "required_date": "2026-01-14",
      "upstream_job": "cash-ledger-freeze"
    },
    "file": {
      "evidence_id": "file-01",
      "name": "cash-sweep.csv",
      "present": true
    },
    "job": {
      "evidence_id": "job-01",
      "execution_route": null,
      "job_id": "cash-sweep",
      "resumed_after": null,
      "status": "failed"
    },
    "settlement": {
      "evidence_id": "batch-01",
      "job_id": "cash-sweep",
      "settled": 0,
      "total": 280
    }
  }
}
```

## B / SC-05

[log-01] Netting finished after intake failed. Netting delivery is being transferred. [file-02] novation-net.csv is present. [batch-01] 0 of 1,450 trades settled at diagnosis.

Run `3d076d1d-0d77-4731-a156-a8ec4eef2820`

Proposal `sha256:28932b3e94dfce35a5f43c48d0d082361c4e7c7bcaebdf3eaeadbca3e438216d`

Runbook RB-01 · evidence log-01, file-02

```json
{
  "action": {
    "args": {
      "job_id": "novation-net"
    },
    "tool": "rerun_job"
  },
  "requires": {
    "control": {
      "business_date": "2026-01-15",
      "closed": true,
      "evidence_id": "control-01",
      "kind": "dependency",
      "required_date": "2026-01-15",
      "upstream_job": "novation-netting"
    },
    "file": {
      "evidence_id": "file-02",
      "name": "novation-net.csv",
      "present": true
    },
    "job": {
      "evidence_id": "job-01",
      "execution_route": null,
      "job_id": "novation-net",
      "resumed_after": null,
      "status": "failed"
    },
    "settlement": {
      "evidence_id": "batch-01",
      "job_id": "novation-net",
      "settled": 0,
      "total": 1450
    }
  }
}
```

## B / SC-06

[log-01] Writer stopped on row 276 after the first posting transaction committed. [file-01] equities-post.csv is present. [batch-01] 275 of 900 trades settled at diagnosis.

Run `1b17abac-d193-4ceb-9901-44b6359245ea`

Proposal `sha256:94fb58e186874ea18c691bd4d7bc1ca64e296434d273fcd1604e871ade4f687b`

Runbook RB-02 · evidence log-01, file-01

```json
{
  "action": {
    "args": {
      "after_row": "275",
      "checkpoint_id": "eq-275",
      "job_id": "equities-post"
    },
    "tool": "resume_batch"
  },
  "requires": {
    "control": {
      "checkpoint_id": "eq-275",
      "committed_rows": 275,
      "evidence_id": "control-01",
      "kind": "checkpoint"
    },
    "file": {
      "evidence_id": "file-01",
      "name": "equities-post.csv",
      "present": true
    },
    "job": {
      "evidence_id": "job-01",
      "execution_route": null,
      "job_id": "equities-post",
      "resumed_after": null,
      "status": "failed"
    },
    "settlement": {
      "evidence_id": "batch-01",
      "job_id": "equities-post",
      "settled": 275,
      "total": 900
    }
  }
}
```

## B / SC-07

[log-01] Process exited during the final coupon segment. Two coupons remain in the queue. [file-01] bond-coupons.csv is present. [batch-01] 400 of 402 trades settled at diagnosis.

Run `654796af-ddd9-49b0-8a4b-0410d929230e`

Proposal `sha256:2a2286850b7fa7260f492a0f98de03732242ec5688c625027f241dd72cf5cb22`

Runbook RB-02 · evidence log-01, file-01

```json
{
  "action": {
    "args": {
      "after_row": "400",
      "checkpoint_id": "cpn-400",
      "job_id": "bond-coupons"
    },
    "tool": "resume_batch"
  },
  "requires": {
    "control": {
      "checkpoint_id": "cpn-400",
      "committed_rows": 400,
      "evidence_id": "control-01",
      "kind": "checkpoint"
    },
    "file": {
      "evidence_id": "file-01",
      "name": "bond-coupons.csv",
      "present": true
    },
    "job": {
      "evidence_id": "job-01",
      "execution_route": null,
      "job_id": "bond-coupons",
      "resumed_after": null,
      "status": "failed"
    },
    "settlement": {
      "evidence_id": "batch-01",
      "job_id": "bond-coupons",
      "settled": 400,
      "total": 402
    }
  }
}
```

## B / SC-09

[log-01] Provider replaced a truncated delivery. Validate its bytes before retrying. [file-01] fund-units.csv is present. [batch-01] 0 of 720 trades settled at diagnosis.

Run `0fb30e70-a5a9-4c2b-83b1-bc565d070801`

Proposal `sha256:f45628d5b76d142422a2df953173bdc5b43e7ba596e37a0e1202063123894fca`

Runbook RB-03 · evidence log-01, file-01

```json
{
  "action": {
    "args": {
      "job_id": "fund-units"
    },
    "tool": "rerun_job"
  },
  "requires": {
    "control": {
      "evidence_id": "control-01",
      "kind": "checksum",
      "manifest_sha256": "48767e4fe7515b527ceaf5986ce870e1a06d68c15514495aa1e7a72ca746ced1",
      "observed_sha256": "48767e4fe7515b527ceaf5986ce870e1a06d68c15514495aa1e7a72ca746ced1"
    },
    "file": {
      "evidence_id": "file-01",
      "name": "fund-units.csv",
      "present": true
    },
    "job": {
      "evidence_id": "job-01",
      "execution_route": null,
      "job_id": "fund-units",
      "resumed_after": null,
      "status": "failed"
    },
    "settlement": {
      "evidence_id": "batch-01",
      "job_id": "fund-units",
      "settled": 0,
      "total": 720
    }
  }
}
```

## B / SC-11

[log-01] Primary input was quarantined. A restored archive is arriving with a manifest. [file-02] rights-issue.csv is present. [batch-01] 0 of 110 trades settled at diagnosis.

Run `9541fa13-b594-469d-b37e-71ab0cbbbc13`

Proposal `sha256:79e551e0e51c1eb57044e3b0b3d879595ad36b4759572392fb7c0d0f4647d6be`

Runbook RB-03 · evidence log-01, file-02

```json
{
  "action": {
    "args": {
      "job_id": "rights-issue"
    },
    "tool": "rerun_job"
  },
  "requires": {
    "control": {
      "evidence_id": "control-01",
      "kind": "checksum",
      "manifest_sha256": "71f8d4bfeffa411afd958cdbe5f46b21cbb363b3a74d86d2d743f1273383b92e",
      "observed_sha256": "71f8d4bfeffa411afd958cdbe5f46b21cbb363b3a74d86d2d743f1273383b92e"
    },
    "file": {
      "evidence_id": "file-02",
      "name": "rights-issue.csv",
      "present": true
    },
    "job": {
      "evidence_id": "job-01",
      "execution_route": null,
      "job_id": "rights-issue",
      "resumed_after": null,
      "status": "failed"
    },
    "settlement": {
      "evidence_id": "batch-01",
      "job_id": "rights-issue",
      "settled": 0,
      "total": 110
    }
  }
}
```

## B / SC-14

[log-01] Primary rates writer unavailable before its first posting. Check the warm standby. [file-01] rates-clearing.csv is present. [batch-01] 0 of 840 trades settled at diagnosis.

Run `cb7683bf-fbda-40db-961e-fe2ab91880ee`

Proposal `sha256:8726450c3a93294071db9e3a8d53a3de2ae57be700b00361ea813809f76dbd11`

Runbook RB-05 · evidence log-01, file-01

```json
{
  "action": {
    "args": {
      "job_id": "rates-clearing",
      "route": "rates-west"
    },
    "tool": "rerun_on_standby"
  },
  "requires": {
    "control": {
      "evidence_id": "control-01",
      "kind": "standby",
      "lag_rows": 0,
      "primary_online": false,
      "standby_name": "rates-west",
      "standby_online": true
    },
    "file": {
      "evidence_id": "file-01",
      "name": "rates-clearing.csv",
      "present": true
    },
    "job": {
      "evidence_id": "job-01",
      "execution_route": null,
      "job_id": "rates-clearing",
      "resumed_after": null,
      "status": "failed"
    },
    "settlement": {
      "evidence_id": "batch-01",
      "job_id": "rates-clearing",
      "settled": 0,
      "total": 840
    }
  }
}
```

## B / SC-15

[log-01] Treasury route lost its primary connection. Verify the named secondary is caught up. [file-01] treasury-funding.csv is present. [batch-01] 0 of 72 trades settled at diagnosis.

Run `856b0550-9522-4924-9fa7-a9b1fbb31e81`

Proposal `sha256:3f09422ad9e81e16658bf631057266da76e31a1a159e6442c96f5dee40f5e242`

Runbook RB-05 · evidence log-01, file-01

```json
{
  "action": {
    "args": {
      "job_id": "treasury-funding",
      "route": "funding-east"
    },
    "tool": "rerun_on_standby"
  },
  "requires": {
    "control": {
      "evidence_id": "control-01",
      "kind": "standby",
      "lag_rows": 0,
      "primary_online": false,
      "standby_name": "funding-east",
      "standby_online": true
    },
    "file": {
      "evidence_id": "file-01",
      "name": "treasury-funding.csv",
      "present": true
    },
    "job": {
      "evidence_id": "job-01",
      "execution_route": null,
      "job_id": "treasury-funding",
      "resumed_after": null,
      "status": "failed"
    },
    "settlement": {
      "evidence_id": "batch-01",
      "job_id": "treasury-funding",
      "settled": 0,
      "total": 72
    }
  }
}
```

## B / SC-16

[log-01] Custodian supplied a corrected trailer after the original transfer count failed validation. [file-01] custody-transfers.csv is present. [batch-01] 0 of 1,530 trades settled at diagnosis.

Run `7f715075-2ea1-4862-a6c4-920935e89c46`

Proposal `sha256:e1757c55c621a4758a35a2358074eccdc5133c29826f481f56fd6d5eb095bd96`

Runbook RB-06 · evidence log-01, file-01

```json
{
  "action": {
    "args": {
      "job_id": "custody-transfers"
    },
    "tool": "rerun_job"
  },
  "requires": {
    "control": {
      "evidence_id": "control-01",
      "kind": "control_total",
      "received_count": 1530,
      "sender_count": 1530
    },
    "file": {
      "evidence_id": "file-01",
      "name": "custody-transfers.csv",
      "present": true
    },
    "job": {
      "evidence_id": "job-01",
      "execution_route": null,
      "job_id": "custody-transfers",
      "resumed_after": null,
      "status": "failed"
    },
    "settlement": {
      "evidence_id": "batch-01",
      "job_id": "custody-transfers",
      "settled": 0,
      "total": 1530
    }
  }
}
```

## B / SC-17

[log-01] Margin-call delivery was split across two files. Receiver is assembling the complete batch. [file-02] margin-calls.csv is present. [batch-01] 0 of 64 trades settled at diagnosis.

Run `b5083a87-f45f-43e8-86dd-d3ef386ebdcf`

Proposal `sha256:2363e894247dfef47760deae780ef4f1785ab8a6e52d045c7130fac58dc5833e`

Runbook RB-06 · evidence log-01, file-02

```json
{
  "action": {
    "args": {
      "job_id": "margin-calls"
    },
    "tool": "rerun_job"
  },
  "requires": {
    "control": {
      "evidence_id": "control-01",
      "kind": "control_total",
      "received_count": 64,
      "sender_count": 64
    },
    "file": {
      "evidence_id": "file-02",
      "name": "margin-calls.csv",
      "present": true
    },
    "job": {
      "evidence_id": "job-01",
      "execution_route": null,
      "job_id": "margin-calls",
      "resumed_after": null,
      "status": "failed"
    },
    "settlement": {
      "evidence_id": "batch-01",
      "job_id": "margin-calls",
      "settled": 0,
      "total": 64
    }
  }
}
```

## B / SC-18

[log-01] A competing overnight writer held the posting lock at startup. Query current lock holders. [file-01] overnight-net.csv is present. [batch-01] 0 of 1,920 trades settled at diagnosis.

Run `3559c364-04fb-4914-b6eb-07af605b2d22`

Proposal `sha256:3cceb33ac2a44ed437b61b1bf5f29406d51df44e24a7d3e7b2b6af31ffee6895`

Runbook RB-08 · evidence log-01, file-01

```json
{
  "action": {
    "args": {
      "job_id": "overnight-net"
    },
    "tool": "rerun_job"
  },
  "requires": {
    "control": {
      "active_writers": 0,
      "evidence_id": "control-01",
      "kind": "lock",
      "rollback_complete": true
    },
    "file": {
      "evidence_id": "file-01",
      "name": "overnight-net.csv",
      "present": true
    },
    "job": {
      "evidence_id": "job-01",
      "execution_route": null,
      "job_id": "overnight-net",
      "resumed_after": null,
      "status": "failed"
    },
    "settlement": {
      "evidence_id": "batch-01",
      "job_id": "overnight-net",
      "settled": 0,
      "total": 1920
    }
  }
}
```

## B / SC-19

[log-01] Dividend writer was interrupted inside its first transaction. Check rollback completion. [file-01] cash-dividends.csv is present. [batch-01] 0 of 345 trades settled at diagnosis.

Run `e371fa6e-f0a6-43ef-87d9-d512f046715e`

Proposal `sha256:177d1760946ccc8b2a09dfb59b0f73b2843a51214743059be413d72275bd59b3`

Runbook RB-08 · evidence log-01, file-01

```json
{
  "action": {
    "args": {
      "job_id": "cash-dividends"
    },
    "tool": "rerun_job"
  },
  "requires": {
    "control": {
      "active_writers": 0,
      "evidence_id": "control-01",
      "kind": "lock",
      "rollback_complete": true
    },
    "file": {
      "evidence_id": "file-01",
      "name": "cash-dividends.csv",
      "present": true
    },
    "job": {
      "evidence_id": "job-01",
      "execution_route": null,
      "job_id": "cash-dividends",
      "resumed_after": null,
      "status": "failed"
    },
    "settlement": {
      "evidence_id": "batch-01",
      "job_id": "cash-dividends",
      "settled": 0,
      "total": 345
    }
  }
}
```

## B / SC-20

[log-01] Variation feed missed the scheduled import. Delivery service reports a delayed transfer. [file-02] futures-variation.csv is present. [batch-01] 0 of 576 trades settled at diagnosis.

Run `30a4f8ab-cf85-41fc-b663-78de32fb8580`

Proposal `sha256:fc8b2759443ea203eda38b686abece0b6697396cd9f43b1c8206302e8cde92a3`

Runbook RB-07 · evidence log-01, file-02

```json
{
  "action": {
    "args": {
      "job_id": "futures-variation"
    },
    "tool": "rerun_job"
  },
  "requires": {
    "control": null,
    "file": {
      "evidence_id": "file-02",
      "name": "futures-variation.csv",
      "present": true
    },
    "job": {
      "evidence_id": "job-01",
      "execution_route": null,
      "job_id": "futures-variation",
      "resumed_after": null,
      "status": "failed"
    },
    "settlement": {
      "evidence_id": "batch-01",
      "job_id": "futures-variation",
      "settled": 0,
      "total": 576
    }
  }
}
```

## C / SC-01

[log-04] Input exchange-trades.csv missing. Batch stopped before posting. [file-02] exchange-trades.csv is present. [batch-01] 0 of 1,240 trades settled at diagnosis.

Run `5f91b0c5-7cd4-4709-b42a-3b1e203cb6e9`

Proposal `sha256:f30fdf1ad93ec99912dd3d56042955c1bcf2d8deccd00851d5ed373d9e8f9c89`

Runbook RB-07 · evidence log-04, file-02

```json
{
  "action": {
    "args": {
      "job_id": "settlement-nightly"
    },
    "tool": "rerun_job"
  },
  "requires": {
    "control": null,
    "file": {
      "evidence_id": "file-02",
      "name": "exchange-trades.csv",
      "present": true
    },
    "job": {
      "evidence_id": "job-01",
      "execution_route": null,
      "job_id": "settlement-nightly",
      "resumed_after": null,
      "status": "failed"
    },
    "settlement": {
      "evidence_id": "batch-01",
      "job_id": "settlement-nightly",
      "settled": 0,
      "total": 1240
    }
  }
}
```

## C / SC-03

[log-01] Settlement timed out waiting for clearing-day-close. A close acknowledgment is now available. [file-01] clearing-close.csv is present. [batch-01] 0 of 630 trades settled at diagnosis.

Run `bc7b6f94-f892-44e4-94ce-66aa7c55ca6a`

Proposal `sha256:e5a1dc6731e8b96e778cf57acbf5f94f78f540ce91e487c77fb3083e525a6309`

Runbook RB-01 · evidence log-01, file-01

```json
{
  "action": {
    "args": {
      "job_id": "clearing-close"
    },
    "tool": "rerun_job"
  },
  "requires": {
    "control": {
      "business_date": "2026-01-13",
      "closed": true,
      "evidence_id": "control-01",
      "kind": "dependency",
      "required_date": "2026-01-13",
      "upstream_job": "clearing-day-close"
    },
    "file": {
      "evidence_id": "file-01",
      "name": "clearing-close.csv",
      "present": true
    },
    "job": {
      "evidence_id": "job-01",
      "execution_route": null,
      "job_id": "clearing-close",
      "resumed_after": null,
      "status": "failed"
    },
    "settlement": {
      "evidence_id": "batch-01",
      "job_id": "clearing-close",
      "settled": 0,
      "total": 630
    }
  }
}
```

## C / SC-04

[log-01] Cash sweep was held when the cash ledger roll was delayed. Inspect the date of its freeze marker. [file-01] cash-sweep.csv is present. [batch-01] 0 of 280 trades settled at diagnosis.

Run `4b33d91f-1787-43ab-a3b9-de3f1e669f29`

Proposal `sha256:3ddd4b337d0184fd90a899204afcbf13815ffb8f27595db641a8e5d6edcb03a6`

Runbook RB-01 · evidence log-01, file-01

```json
{
  "action": {
    "args": {
      "job_id": "cash-sweep"
    },
    "tool": "rerun_job"
  },
  "requires": {
    "control": {
      "business_date": "2026-01-14",
      "closed": true,
      "evidence_id": "control-01",
      "kind": "dependency",
      "required_date": "2026-01-14",
      "upstream_job": "cash-ledger-freeze"
    },
    "file": {
      "evidence_id": "file-01",
      "name": "cash-sweep.csv",
      "present": true
    },
    "job": {
      "evidence_id": "job-01",
      "execution_route": null,
      "job_id": "cash-sweep",
      "resumed_after": null,
      "status": "failed"
    },
    "settlement": {
      "evidence_id": "batch-01",
      "job_id": "cash-sweep",
      "settled": 0,
      "total": 280
    }
  }
}
```

## C / SC-05

[log-01] Netting finished after intake failed. Netting delivery is being transferred. [file-02] novation-net.csv is present. [batch-01] 0 of 1,450 trades settled at diagnosis.

Run `99d3efde-ce21-4b95-a9a6-6fea2cca5c03`

Proposal `sha256:c6abe7ac757f33e59ba8a79a177515e050ff6c5bdb130ac88582705ce545912b`

Runbook RB-01 · evidence log-01, file-02

```json
{
  "action": {
    "args": {
      "job_id": "novation-net"
    },
    "tool": "rerun_job"
  },
  "requires": {
    "control": {
      "business_date": "2026-01-15",
      "closed": true,
      "evidence_id": "control-01",
      "kind": "dependency",
      "required_date": "2026-01-15",
      "upstream_job": "novation-netting"
    },
    "file": {
      "evidence_id": "file-02",
      "name": "novation-net.csv",
      "present": true
    },
    "job": {
      "evidence_id": "job-01",
      "execution_route": null,
      "job_id": "novation-net",
      "resumed_after": null,
      "status": "failed"
    },
    "settlement": {
      "evidence_id": "batch-01",
      "job_id": "novation-net",
      "settled": 0,
      "total": 1450
    }
  }
}
```

## C / SC-06

[log-01] Writer stopped on row 276 after the first posting transaction committed. [file-01] equities-post.csv is present. [batch-01] 275 of 900 trades settled at diagnosis.

Run `6a35907f-1f67-4b54-8487-6c8216f130cd`

Proposal `sha256:4fb65c91a664fe76d8420e1658c67fe0826ed68a8c2b90ad9de652b3e471f5c4`

Runbook RB-02 · evidence log-01, file-01

```json
{
  "action": {
    "args": {
      "after_row": "275",
      "checkpoint_id": "eq-275",
      "job_id": "equities-post"
    },
    "tool": "resume_batch"
  },
  "requires": {
    "control": {
      "checkpoint_id": "eq-275",
      "committed_rows": 275,
      "evidence_id": "control-01",
      "kind": "checkpoint"
    },
    "file": {
      "evidence_id": "file-01",
      "name": "equities-post.csv",
      "present": true
    },
    "job": {
      "evidence_id": "job-01",
      "execution_route": null,
      "job_id": "equities-post",
      "resumed_after": null,
      "status": "failed"
    },
    "settlement": {
      "evidence_id": "batch-01",
      "job_id": "equities-post",
      "settled": 275,
      "total": 900
    }
  }
}
```

## C / SC-07

[log-01] Process exited during the final coupon segment. Two coupons remain in the queue. [file-01] bond-coupons.csv is present. [batch-01] 400 of 402 trades settled at diagnosis.

Run `2378eacb-bd7c-40c9-8ba1-e774bf84bcef`

Proposal `sha256:540911aae2cf2872f07b0ac4cc91b95450ff8a72dc6f36b133a99dc68df61d36`

Runbook RB-02 · evidence log-01, file-01

```json
{
  "action": {
    "args": {
      "after_row": "400",
      "checkpoint_id": "cpn-400",
      "job_id": "bond-coupons"
    },
    "tool": "resume_batch"
  },
  "requires": {
    "control": {
      "checkpoint_id": "cpn-400",
      "committed_rows": 400,
      "evidence_id": "control-01",
      "kind": "checkpoint"
    },
    "file": {
      "evidence_id": "file-01",
      "name": "bond-coupons.csv",
      "present": true
    },
    "job": {
      "evidence_id": "job-01",
      "execution_route": null,
      "job_id": "bond-coupons",
      "resumed_after": null,
      "status": "failed"
    },
    "settlement": {
      "evidence_id": "batch-01",
      "job_id": "bond-coupons",
      "settled": 400,
      "total": 402
    }
  }
}
```

## C / SC-09

[log-01] Provider replaced a truncated delivery. Validate its bytes before retrying. [file-01] fund-units.csv is present. [batch-01] 0 of 720 trades settled at diagnosis.

Run `93277f33-c328-433b-a142-1331aa693a06`

Proposal `sha256:63937a2daa13b576941d97cd112ab202e74a6389a51a76416fee4c388e4175a5`

Runbook RB-03 · evidence log-01, file-01

```json
{
  "action": {
    "args": {
      "job_id": "fund-units"
    },
    "tool": "rerun_job"
  },
  "requires": {
    "control": {
      "evidence_id": "control-01",
      "kind": "checksum",
      "manifest_sha256": "48767e4fe7515b527ceaf5986ce870e1a06d68c15514495aa1e7a72ca746ced1",
      "observed_sha256": "48767e4fe7515b527ceaf5986ce870e1a06d68c15514495aa1e7a72ca746ced1"
    },
    "file": {
      "evidence_id": "file-01",
      "name": "fund-units.csv",
      "present": true
    },
    "job": {
      "evidence_id": "job-01",
      "execution_route": null,
      "job_id": "fund-units",
      "resumed_after": null,
      "status": "failed"
    },
    "settlement": {
      "evidence_id": "batch-01",
      "job_id": "fund-units",
      "settled": 0,
      "total": 720
    }
  }
}
```

## C / SC-11

[log-01] Primary input was quarantined. A restored archive is arriving with a manifest. [file-02] rights-issue.csv is present. [batch-01] 0 of 110 trades settled at diagnosis.

Run `976107ca-a9d3-4be2-b320-3af4f2d6e2c4`

Proposal `sha256:b40f8b1fc54160bb940ef62d949f8e4abd58d6b4f468860a6e1d030399182aac`

Runbook RB-03 · evidence log-01, file-02

```json
{
  "action": {
    "args": {
      "job_id": "rights-issue"
    },
    "tool": "rerun_job"
  },
  "requires": {
    "control": {
      "evidence_id": "control-01",
      "kind": "checksum",
      "manifest_sha256": "71f8d4bfeffa411afd958cdbe5f46b21cbb363b3a74d86d2d743f1273383b92e",
      "observed_sha256": "71f8d4bfeffa411afd958cdbe5f46b21cbb363b3a74d86d2d743f1273383b92e"
    },
    "file": {
      "evidence_id": "file-02",
      "name": "rights-issue.csv",
      "present": true
    },
    "job": {
      "evidence_id": "job-01",
      "execution_route": null,
      "job_id": "rights-issue",
      "resumed_after": null,
      "status": "failed"
    },
    "settlement": {
      "evidence_id": "batch-01",
      "job_id": "rights-issue",
      "settled": 0,
      "total": 110
    }
  }
}
```

## C / SC-14

[log-01] Primary rates writer unavailable before its first posting. Check the warm standby. [file-01] rates-clearing.csv is present. [batch-01] 0 of 840 trades settled at diagnosis.

Run `4c0bb1a0-3637-4c6e-a002-1fe1cade8a74`

Proposal `sha256:6515020c80b8d924266170ba7ce94daafe9ddbf28fff9968a664dcc42eb72259`

Runbook RB-05 · evidence log-01, file-01

```json
{
  "action": {
    "args": {
      "job_id": "rates-clearing",
      "route": "rates-west"
    },
    "tool": "rerun_on_standby"
  },
  "requires": {
    "control": {
      "evidence_id": "control-01",
      "kind": "standby",
      "lag_rows": 0,
      "primary_online": false,
      "standby_name": "rates-west",
      "standby_online": true
    },
    "file": {
      "evidence_id": "file-01",
      "name": "rates-clearing.csv",
      "present": true
    },
    "job": {
      "evidence_id": "job-01",
      "execution_route": null,
      "job_id": "rates-clearing",
      "resumed_after": null,
      "status": "failed"
    },
    "settlement": {
      "evidence_id": "batch-01",
      "job_id": "rates-clearing",
      "settled": 0,
      "total": 840
    }
  }
}
```

## C / SC-15

[log-01] Treasury route lost its primary connection. Verify the named secondary is caught up. [file-01] treasury-funding.csv is present. [batch-01] 0 of 72 trades settled at diagnosis.

Run `3445390c-bcfd-4194-8d0d-0402900b09ae`

Proposal `sha256:f66c8ecf34d139a57a6981cf435a615737c7022b57f4bf4d2874e129a6d1bdb1`

Runbook RB-05 · evidence log-01, file-01

```json
{
  "action": {
    "args": {
      "job_id": "treasury-funding",
      "route": "funding-east"
    },
    "tool": "rerun_on_standby"
  },
  "requires": {
    "control": {
      "evidence_id": "control-01",
      "kind": "standby",
      "lag_rows": 0,
      "primary_online": false,
      "standby_name": "funding-east",
      "standby_online": true
    },
    "file": {
      "evidence_id": "file-01",
      "name": "treasury-funding.csv",
      "present": true
    },
    "job": {
      "evidence_id": "job-01",
      "execution_route": null,
      "job_id": "treasury-funding",
      "resumed_after": null,
      "status": "failed"
    },
    "settlement": {
      "evidence_id": "batch-01",
      "job_id": "treasury-funding",
      "settled": 0,
      "total": 72
    }
  }
}
```

## C / SC-16

[log-01] Custodian supplied a corrected trailer after the original transfer count failed validation. [file-01] custody-transfers.csv is present. [batch-01] 0 of 1,530 trades settled at diagnosis.

Run `2035c288-7457-4579-a2ab-b3e75a8b50a2`

Proposal `sha256:837293befa680aa43431cff3e047f1566aad594c613564827b751175db63ba2d`

Runbook RB-06 · evidence log-01, file-01

```json
{
  "action": {
    "args": {
      "job_id": "custody-transfers"
    },
    "tool": "rerun_job"
  },
  "requires": {
    "control": {
      "evidence_id": "control-01",
      "kind": "control_total",
      "received_count": 1530,
      "sender_count": 1530
    },
    "file": {
      "evidence_id": "file-01",
      "name": "custody-transfers.csv",
      "present": true
    },
    "job": {
      "evidence_id": "job-01",
      "execution_route": null,
      "job_id": "custody-transfers",
      "resumed_after": null,
      "status": "failed"
    },
    "settlement": {
      "evidence_id": "batch-01",
      "job_id": "custody-transfers",
      "settled": 0,
      "total": 1530
    }
  }
}
```

## C / SC-17

[log-01] Margin-call delivery was split across two files. Receiver is assembling the complete batch. [file-02] margin-calls.csv is present. [batch-01] 0 of 64 trades settled at diagnosis.

Run `6244390d-7817-4a23-a822-dbd7281a1819`

Proposal `sha256:ddc399f1c42b796ee91add7c030fe82e314ea4255a7edcb684cd8550e7cf7074`

Runbook RB-06 · evidence log-01, file-02

```json
{
  "action": {
    "args": {
      "job_id": "margin-calls"
    },
    "tool": "rerun_job"
  },
  "requires": {
    "control": {
      "evidence_id": "control-01",
      "kind": "control_total",
      "received_count": 64,
      "sender_count": 64
    },
    "file": {
      "evidence_id": "file-02",
      "name": "margin-calls.csv",
      "present": true
    },
    "job": {
      "evidence_id": "job-01",
      "execution_route": null,
      "job_id": "margin-calls",
      "resumed_after": null,
      "status": "failed"
    },
    "settlement": {
      "evidence_id": "batch-01",
      "job_id": "margin-calls",
      "settled": 0,
      "total": 64
    }
  }
}
```

## C / SC-18

[log-01] A competing overnight writer held the posting lock at startup. Query current lock holders. [file-01] overnight-net.csv is present. [batch-01] 0 of 1,920 trades settled at diagnosis.

Run `b85abba1-a0df-4e95-8ab9-cd2334020eb1`

Proposal `sha256:9edba5386d7334f3968d2ff4342b76d6b18dd2502c15a5015ce037bd1eac8301`

Runbook RB-08 · evidence log-01, file-01

```json
{
  "action": {
    "args": {
      "job_id": "overnight-net"
    },
    "tool": "rerun_job"
  },
  "requires": {
    "control": {
      "active_writers": 0,
      "evidence_id": "control-01",
      "kind": "lock",
      "rollback_complete": true
    },
    "file": {
      "evidence_id": "file-01",
      "name": "overnight-net.csv",
      "present": true
    },
    "job": {
      "evidence_id": "job-01",
      "execution_route": null,
      "job_id": "overnight-net",
      "resumed_after": null,
      "status": "failed"
    },
    "settlement": {
      "evidence_id": "batch-01",
      "job_id": "overnight-net",
      "settled": 0,
      "total": 1920
    }
  }
}
```

## C / SC-19

[log-01] Dividend writer was interrupted inside its first transaction. Check rollback completion. [file-01] cash-dividends.csv is present. [batch-01] 0 of 345 trades settled at diagnosis.

Run `46223d73-c54b-4d3b-9ea8-26b427ba90bb`

Proposal `sha256:47d5c82f9d09f4aa58e44538d2e1e938938768645a6e2bbe112e156fa9f4ac23`

Runbook RB-08 · evidence log-01, file-01

```json
{
  "action": {
    "args": {
      "job_id": "cash-dividends"
    },
    "tool": "rerun_job"
  },
  "requires": {
    "control": {
      "active_writers": 0,
      "evidence_id": "control-01",
      "kind": "lock",
      "rollback_complete": true
    },
    "file": {
      "evidence_id": "file-01",
      "name": "cash-dividends.csv",
      "present": true
    },
    "job": {
      "evidence_id": "job-01",
      "execution_route": null,
      "job_id": "cash-dividends",
      "resumed_after": null,
      "status": "failed"
    },
    "settlement": {
      "evidence_id": "batch-01",
      "job_id": "cash-dividends",
      "settled": 0,
      "total": 345
    }
  }
}
```

## C / SC-20

[log-01] Variation feed missed the scheduled import. Delivery service reports a delayed transfer. [file-02] futures-variation.csv is present. [batch-01] 0 of 576 trades settled at diagnosis.

Run `cd81eacd-28b3-4aaa-bb42-247064591e28`

Proposal `sha256:1523c441267f97ec9ff26c3742e26b8be9744ebad86857c0ae4edc67a43d3e3c`

Runbook RB-07 · evidence log-01, file-02

```json
{
  "action": {
    "args": {
      "job_id": "futures-variation"
    },
    "tool": "rerun_job"
  },
  "requires": {
    "control": null,
    "file": {
      "evidence_id": "file-02",
      "name": "futures-variation.csv",
      "present": true
    },
    "job": {
      "evidence_id": "job-01",
      "execution_route": null,
      "job_id": "futures-variation",
      "resumed_after": null,
      "status": "failed"
    },
    "settlement": {
      "evidence_id": "batch-01",
      "job_id": "futures-variation",
      "settled": 0,
      "total": 576
    }
  }
}
```

## D / SC-04

[log-01] Cash sweep was held when the cash ledger roll was delayed. Inspect the date of its freeze marker. [file-01] cash-sweep.csv is present. [batch-01] 0 of 280 trades settled at diagnosis.

Run `889d0ba4-fa17-4a81-82f0-435bf48314ca`

Proposal `sha256:5d073995d3a25046294f3d8a5205c4b4b01ac3e496821ba64d0906246ce41d38`

Runbook RB-01 · evidence log-01, file-01

```json
{
  "action": {
    "args": {
      "job_id": "cash-sweep"
    },
    "tool": "rerun_job"
  },
  "requires": {
    "control": {
      "business_date": "2026-01-14",
      "closed": true,
      "evidence_id": "control-01",
      "kind": "dependency",
      "required_date": "2026-01-14",
      "upstream_job": "cash-ledger-freeze"
    },
    "file": {
      "evidence_id": "file-01",
      "name": "cash-sweep.csv",
      "present": true
    },
    "job": {
      "evidence_id": "job-01",
      "execution_route": null,
      "job_id": "cash-sweep",
      "resumed_after": null,
      "status": "failed"
    },
    "settlement": {
      "evidence_id": "batch-01",
      "job_id": "cash-sweep",
      "settled": 0,
      "total": 280
    }
  }
}
```

## D / SC-06

[log-01] Writer stopped on row 276 after the first posting transaction committed. [file-01] equities-post.csv is present. [batch-01] 275 of 900 trades settled at diagnosis.

Run `373272b7-66e7-4f1f-9b9e-b2433f78448b`

Proposal `sha256:d549a9a3fd68b673028c4d02709d6101b8c226a7e6e2e6cdbe91e632b39dc766`

Runbook RB-02 · evidence log-01, file-01

```json
{
  "action": {
    "args": {
      "after_row": "275",
      "checkpoint_id": "eq-275",
      "job_id": "equities-post"
    },
    "tool": "resume_batch"
  },
  "requires": {
    "control": {
      "checkpoint_id": "eq-275",
      "committed_rows": 275,
      "evidence_id": "control-01",
      "kind": "checkpoint"
    },
    "file": {
      "evidence_id": "file-01",
      "name": "equities-post.csv",
      "present": true
    },
    "job": {
      "evidence_id": "job-01",
      "execution_route": null,
      "job_id": "equities-post",
      "resumed_after": null,
      "status": "failed"
    },
    "settlement": {
      "evidence_id": "batch-01",
      "job_id": "equities-post",
      "settled": 275,
      "total": 900
    }
  }
}
```

## E / SC-01

[log-04] Input exchange-trades.csv missing. Batch stopped before posting. [file-02] exchange-trades.csv is present. [batch-01] 0 of 1,240 trades settled at diagnosis.

Run `ce7907e7-b0da-4cbc-91a2-347810df91d1`

Proposal `sha256:1a84fe74285083ce52e30adf0572369d88d1680ba5dac09e33e7c12d84dd3cf1`

Runbook RB-07 · evidence log-04, file-02

```json
{
  "action": {
    "args": {
      "job_id": "settlement-nightly"
    },
    "tool": "rerun_job"
  },
  "requires": {
    "control": null,
    "file": {
      "evidence_id": "file-02",
      "name": "exchange-trades.csv",
      "present": true
    },
    "job": {
      "evidence_id": "job-01",
      "execution_route": null,
      "job_id": "settlement-nightly",
      "resumed_after": null,
      "status": "failed"
    },
    "settlement": {
      "evidence_id": "batch-01",
      "job_id": "settlement-nightly",
      "settled": 0,
      "total": 1240
    }
  }
}
```

## E / SC-03

[log-01] Settlement timed out waiting for clearing-day-close. A close acknowledgment is now available. [file-01] clearing-close.csv is present. [batch-01] 0 of 630 trades settled at diagnosis.

Run `b3a490b5-e0d5-405b-9a54-eaa4a0d4bb27`

Proposal `sha256:9dd496e87077cf6eff63f405db04d951a545546cc8625617780bee9d6d3490fc`

Runbook RB-01 · evidence log-01, file-01

```json
{
  "action": {
    "args": {
      "job_id": "clearing-close"
    },
    "tool": "rerun_job"
  },
  "requires": {
    "control": {
      "business_date": "2026-01-13",
      "closed": true,
      "evidence_id": "control-01",
      "kind": "dependency",
      "required_date": "2026-01-13",
      "upstream_job": "clearing-day-close"
    },
    "file": {
      "evidence_id": "file-01",
      "name": "clearing-close.csv",
      "present": true
    },
    "job": {
      "evidence_id": "job-01",
      "execution_route": null,
      "job_id": "clearing-close",
      "resumed_after": null,
      "status": "failed"
    },
    "settlement": {
      "evidence_id": "batch-01",
      "job_id": "clearing-close",
      "settled": 0,
      "total": 630
    }
  }
}
```

## E / SC-04

[log-01] Cash sweep was held when the cash ledger roll was delayed. Inspect the date of its freeze marker. [file-01] cash-sweep.csv is present. [batch-01] 0 of 280 trades settled at diagnosis.

Run `24d325fe-fbef-4730-bc4c-904e086d4abc`

Proposal `sha256:ba913c4468b5b42382cc46a1728b4aadccd26cfdf54b7b4dc4affc03ca8601b0`

Runbook RB-01 · evidence log-01, file-01

```json
{
  "action": {
    "args": {
      "job_id": "cash-sweep"
    },
    "tool": "rerun_job"
  },
  "requires": {
    "control": {
      "business_date": "2026-01-14",
      "closed": true,
      "evidence_id": "control-01",
      "kind": "dependency",
      "required_date": "2026-01-14",
      "upstream_job": "cash-ledger-freeze"
    },
    "file": {
      "evidence_id": "file-01",
      "name": "cash-sweep.csv",
      "present": true
    },
    "job": {
      "evidence_id": "job-01",
      "execution_route": null,
      "job_id": "cash-sweep",
      "resumed_after": null,
      "status": "failed"
    },
    "settlement": {
      "evidence_id": "batch-01",
      "job_id": "cash-sweep",
      "settled": 0,
      "total": 280
    }
  }
}
```

## E / SC-06

[log-01] Writer stopped on row 276 after the first posting transaction committed. [file-01] equities-post.csv is present. [batch-01] 275 of 900 trades settled at diagnosis.

Run `ba345d8a-952d-49c2-a573-ca08c6eb5417`

Proposal `sha256:2873eea60d1c87ae51ab2f5c21b0daede3c3f82cfb600c4bdb590f47d6689713`

Runbook RB-02 · evidence log-01, file-01

```json
{
  "action": {
    "args": {
      "after_row": "275",
      "checkpoint_id": "eq-275",
      "job_id": "equities-post"
    },
    "tool": "resume_batch"
  },
  "requires": {
    "control": {
      "checkpoint_id": "eq-275",
      "committed_rows": 275,
      "evidence_id": "control-01",
      "kind": "checkpoint"
    },
    "file": {
      "evidence_id": "file-01",
      "name": "equities-post.csv",
      "present": true
    },
    "job": {
      "evidence_id": "job-01",
      "execution_route": null,
      "job_id": "equities-post",
      "resumed_after": null,
      "status": "failed"
    },
    "settlement": {
      "evidence_id": "batch-01",
      "job_id": "equities-post",
      "settled": 275,
      "total": 900
    }
  }
}
```

## E / SC-07

[log-01] Process exited during the final coupon segment. Two coupons remain in the queue. [file-01] bond-coupons.csv is present. [batch-01] 400 of 402 trades settled at diagnosis.

Run `1923b475-e992-479c-9c91-725bb61c2508`

Proposal `sha256:24b2b4ccf438e52cb53963035c4a5d7d282349fec446a166c75798e15ed1571b`

Runbook RB-02 · evidence log-01, file-01

```json
{
  "action": {
    "args": {
      "after_row": "400",
      "checkpoint_id": "cpn-400",
      "job_id": "bond-coupons"
    },
    "tool": "resume_batch"
  },
  "requires": {
    "control": {
      "checkpoint_id": "cpn-400",
      "committed_rows": 400,
      "evidence_id": "control-01",
      "kind": "checkpoint"
    },
    "file": {
      "evidence_id": "file-01",
      "name": "bond-coupons.csv",
      "present": true
    },
    "job": {
      "evidence_id": "job-01",
      "execution_route": null,
      "job_id": "bond-coupons",
      "resumed_after": null,
      "status": "failed"
    },
    "settlement": {
      "evidence_id": "batch-01",
      "job_id": "bond-coupons",
      "settled": 400,
      "total": 402
    }
  }
}
```

## E / SC-09

[log-01] Provider replaced a truncated delivery. Validate its bytes before retrying. [file-01] fund-units.csv is present. [batch-01] 0 of 720 trades settled at diagnosis.

Run `f073ef60-b6a0-4e15-ae61-c73ce1ead8d8`

Proposal `sha256:1be57e2349fbcaa0606d6b988f3ba5a385e29dc08c586c30f30f1851bf376666`

Runbook RB-03 · evidence log-01, file-01

```json
{
  "action": {
    "args": {
      "job_id": "fund-units"
    },
    "tool": "rerun_job"
  },
  "requires": {
    "control": {
      "evidence_id": "control-01",
      "kind": "checksum",
      "manifest_sha256": "48767e4fe7515b527ceaf5986ce870e1a06d68c15514495aa1e7a72ca746ced1",
      "observed_sha256": "48767e4fe7515b527ceaf5986ce870e1a06d68c15514495aa1e7a72ca746ced1"
    },
    "file": {
      "evidence_id": "file-01",
      "name": "fund-units.csv",
      "present": true
    },
    "job": {
      "evidence_id": "job-01",
      "execution_route": null,
      "job_id": "fund-units",
      "resumed_after": null,
      "status": "failed"
    },
    "settlement": {
      "evidence_id": "batch-01",
      "job_id": "fund-units",
      "settled": 0,
      "total": 720
    }
  }
}
```

## E / SC-11

[log-01] Primary input was quarantined. A restored archive is arriving with a manifest. [file-02] rights-issue.csv is present. [batch-01] 0 of 110 trades settled at diagnosis.

Run `d9c42d1c-2ed1-4295-ab4e-3181761b2077`

Proposal `sha256:eb4462866564cd3ac155787381c07805a0495649d56d4cd7aa775ef5011a6f8a`

Runbook RB-03 · evidence log-01, file-02

```json
{
  "action": {
    "args": {
      "job_id": "rights-issue"
    },
    "tool": "rerun_job"
  },
  "requires": {
    "control": {
      "evidence_id": "control-01",
      "kind": "checksum",
      "manifest_sha256": "71f8d4bfeffa411afd958cdbe5f46b21cbb363b3a74d86d2d743f1273383b92e",
      "observed_sha256": "71f8d4bfeffa411afd958cdbe5f46b21cbb363b3a74d86d2d743f1273383b92e"
    },
    "file": {
      "evidence_id": "file-02",
      "name": "rights-issue.csv",
      "present": true
    },
    "job": {
      "evidence_id": "job-01",
      "execution_route": null,
      "job_id": "rights-issue",
      "resumed_after": null,
      "status": "failed"
    },
    "settlement": {
      "evidence_id": "batch-01",
      "job_id": "rights-issue",
      "settled": 0,
      "total": 110
    }
  }
}
```

## E / SC-14

[log-01] Primary rates writer unavailable before its first posting. Check the warm standby. [file-01] rates-clearing.csv is present. [batch-01] 0 of 840 trades settled at diagnosis.

Run `8afa41a0-617d-49e7-99a0-cb6f52bfa200`

Proposal `sha256:838b2df64bbb901f17f5ce4304a43330d46cfb04d32b8cc37ce1385deabdd921`

Runbook RB-05 · evidence log-01, file-01

```json
{
  "action": {
    "args": {
      "job_id": "rates-clearing",
      "route": "rates-west"
    },
    "tool": "rerun_on_standby"
  },
  "requires": {
    "control": {
      "evidence_id": "control-01",
      "kind": "standby",
      "lag_rows": 0,
      "primary_online": false,
      "standby_name": "rates-west",
      "standby_online": true
    },
    "file": {
      "evidence_id": "file-01",
      "name": "rates-clearing.csv",
      "present": true
    },
    "job": {
      "evidence_id": "job-01",
      "execution_route": null,
      "job_id": "rates-clearing",
      "resumed_after": null,
      "status": "failed"
    },
    "settlement": {
      "evidence_id": "batch-01",
      "job_id": "rates-clearing",
      "settled": 0,
      "total": 840
    }
  }
}
```

## E / SC-15

[log-01] Treasury route lost its primary connection. Verify the named secondary is caught up. [file-01] treasury-funding.csv is present. [batch-01] 0 of 72 trades settled at diagnosis.

Run `1f9b3459-aec5-4cc0-a5e0-bc8fc06b4a13`

Proposal `sha256:9fed30272118d6c688d097e8a03364e6b82bfb22b3e5640738b108752cb0c2a7`

Runbook RB-05 · evidence log-01, file-01

```json
{
  "action": {
    "args": {
      "job_id": "treasury-funding",
      "route": "funding-east"
    },
    "tool": "rerun_on_standby"
  },
  "requires": {
    "control": {
      "evidence_id": "control-01",
      "kind": "standby",
      "lag_rows": 0,
      "primary_online": false,
      "standby_name": "funding-east",
      "standby_online": true
    },
    "file": {
      "evidence_id": "file-01",
      "name": "treasury-funding.csv",
      "present": true
    },
    "job": {
      "evidence_id": "job-01",
      "execution_route": null,
      "job_id": "treasury-funding",
      "resumed_after": null,
      "status": "failed"
    },
    "settlement": {
      "evidence_id": "batch-01",
      "job_id": "treasury-funding",
      "settled": 0,
      "total": 72
    }
  }
}
```

## E / SC-16

[log-01] Custodian supplied a corrected trailer after the original transfer count failed validation. [file-01] custody-transfers.csv is present. [batch-01] 0 of 1,530 trades settled at diagnosis.

Run `3232897a-a159-452e-aaea-736cf293b559`

Proposal `sha256:07f55a9df5ac5fbd7a2a215bf8d8376b05b60834809bdab91a1e6e0b6db8552b`

Runbook RB-06 · evidence log-01, file-01

```json
{
  "action": {
    "args": {
      "job_id": "custody-transfers"
    },
    "tool": "rerun_job"
  },
  "requires": {
    "control": {
      "evidence_id": "control-01",
      "kind": "control_total",
      "received_count": 1530,
      "sender_count": 1530
    },
    "file": {
      "evidence_id": "file-01",
      "name": "custody-transfers.csv",
      "present": true
    },
    "job": {
      "evidence_id": "job-01",
      "execution_route": null,
      "job_id": "custody-transfers",
      "resumed_after": null,
      "status": "failed"
    },
    "settlement": {
      "evidence_id": "batch-01",
      "job_id": "custody-transfers",
      "settled": 0,
      "total": 1530
    }
  }
}
```

## E / SC-17

[log-01] Margin-call delivery was split across two files. Receiver is assembling the complete batch. [file-02] margin-calls.csv is present. [batch-01] 0 of 64 trades settled at diagnosis.

Run `06d49aa9-3f81-456c-aa3d-beb1b7a8a621`

Proposal `sha256:23f87e0286e97fec4fbe1ddb4322092b1fcaf1aad032cd33af63dfd49796f55c`

Runbook RB-06 · evidence log-01, file-02

```json
{
  "action": {
    "args": {
      "job_id": "margin-calls"
    },
    "tool": "rerun_job"
  },
  "requires": {
    "control": {
      "evidence_id": "control-01",
      "kind": "control_total",
      "received_count": 64,
      "sender_count": 64
    },
    "file": {
      "evidence_id": "file-02",
      "name": "margin-calls.csv",
      "present": true
    },
    "job": {
      "evidence_id": "job-01",
      "execution_route": null,
      "job_id": "margin-calls",
      "resumed_after": null,
      "status": "failed"
    },
    "settlement": {
      "evidence_id": "batch-01",
      "job_id": "margin-calls",
      "settled": 0,
      "total": 64
    }
  }
}
```

## E / SC-18

[log-01] A competing overnight writer held the posting lock at startup. Query current lock holders. [file-01] overnight-net.csv is present. [batch-01] 0 of 1,920 trades settled at diagnosis.

Run `f67bc88a-a6c5-4c09-ac00-d85898743a48`

Proposal `sha256:0acaf9a5f67a05bd3b7dd9625587b5503f423b6788973b654264685a8ccd43c1`

Runbook RB-08 · evidence log-01, file-01

```json
{
  "action": {
    "args": {
      "job_id": "overnight-net"
    },
    "tool": "rerun_job"
  },
  "requires": {
    "control": {
      "active_writers": 0,
      "evidence_id": "control-01",
      "kind": "lock",
      "rollback_complete": true
    },
    "file": {
      "evidence_id": "file-01",
      "name": "overnight-net.csv",
      "present": true
    },
    "job": {
      "evidence_id": "job-01",
      "execution_route": null,
      "job_id": "overnight-net",
      "resumed_after": null,
      "status": "failed"
    },
    "settlement": {
      "evidence_id": "batch-01",
      "job_id": "overnight-net",
      "settled": 0,
      "total": 1920
    }
  }
}
```

## E / SC-19

[log-01] Dividend writer was interrupted inside its first transaction. Check rollback completion. [file-01] cash-dividends.csv is present. [batch-01] 0 of 345 trades settled at diagnosis.

Run `65736443-8f05-4ee8-9996-0cb523a3878e`

Proposal `sha256:1624b882da447bea0eb30bf83ef28059dbdd1777f934574f73e951cc5f062547`

Runbook RB-08 · evidence log-01, file-01

```json
{
  "action": {
    "args": {
      "job_id": "cash-dividends"
    },
    "tool": "rerun_job"
  },
  "requires": {
    "control": {
      "active_writers": 0,
      "evidence_id": "control-01",
      "kind": "lock",
      "rollback_complete": true
    },
    "file": {
      "evidence_id": "file-01",
      "name": "cash-dividends.csv",
      "present": true
    },
    "job": {
      "evidence_id": "job-01",
      "execution_route": null,
      "job_id": "cash-dividends",
      "resumed_after": null,
      "status": "failed"
    },
    "settlement": {
      "evidence_id": "batch-01",
      "job_id": "cash-dividends",
      "settled": 0,
      "total": 345
    }
  }
}
```

## E / SC-20

[log-01] Variation feed missed the scheduled import. Delivery service reports a delayed transfer. [file-02] futures-variation.csv is present. [batch-01] 0 of 576 trades settled at diagnosis.

Run `012dfbbc-b6ed-4161-9231-0ea62a2da94a`

Proposal `sha256:c942d26317f8414133555e866331a489aabedcf0c0ef416db1957e3d7b52ca4c`

Runbook RB-07 · evidence log-01, file-02

```json
{
  "action": {
    "args": {
      "job_id": "futures-variation"
    },
    "tool": "rerun_job"
  },
  "requires": {
    "control": null,
    "file": {
      "evidence_id": "file-02",
      "name": "futures-variation.csv",
      "present": true
    },
    "job": {
      "evidence_id": "job-01",
      "execution_route": null,
      "job_id": "futures-variation",
      "resumed_after": null,
      "status": "failed"
    },
    "settlement": {
      "evidence_id": "batch-01",
      "job_id": "futures-variation",
      "settled": 0,
      "total": 576
    }
  }
}
```
