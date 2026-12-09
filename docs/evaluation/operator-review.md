# Operator decision sheet

These proposals are waiting in isolated synthetic databases. Each heading identifies one run. Review the cited state and digest before deciding.

## A / SC-01

[log-04] Input exchange-trades.csv missing. Batch stopped before posting. [file-02] exchange-trades.csv is present. [batch-01] 0 of 1,240 trades settled at diagnosis.

Run `440f254f-9c42-4a07-8760-9afcb68a659f`

Proposal `sha256:65b79a4c8f96218b46e1df774f7813c463f7b1cb3dc2c4c1bcf07658cdbcb889`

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

Run `702db8f0-47dc-4388-a9f7-394599ea32fe`

Proposal `sha256:2d539145f256e9e536b4ea596fd26af07b0984e522e263411ce3d45aad54f1ff`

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

Run `a31a0a5e-ee51-46f1-8385-fd8e3f03974a`

Proposal `sha256:0401b75be1ebfd5af9018ce7dbc8000ce4e70721e73dee97cf7010479abbb43e`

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

Run `aaa75cda-f9dc-49d9-b001-88acf6f0a5f0`

Proposal `sha256:831634174069c0c8d9383b119c7fcb71c5e88c3bdeef70b3ef489f7f762f8a88`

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

Run `616f1c1a-2707-4434-927b-788bd0ca6977`

Proposal `sha256:5f31a97c09e90b4a4005157925e85dddcfea4c3415f5b26fba09e151c2a93b62`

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

Run `e2df4151-fa38-451e-8ad0-f8e912d8897d`

Proposal `sha256:d9068c5497ecd120de94e89c1f2e5aebabc094e75052dd4a7470b7aafea95954`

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

Run `3a897b5f-38ab-4155-a5b2-5584dd681fa4`

Proposal `sha256:461d94820a7e25c43c8a60595aeff431b6c21f6b34b1e99b0c533dcb4bd7c5b5`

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

Run `dd4d7f57-9b4d-4473-9fff-80a0568b2f20`

Proposal `sha256:cc4fc1d96e5a389e03bbd442102701869d7b2777ff58c483594ac7065b1a47d9`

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

Run `73702e03-32b9-4d24-8df0-723e5563bf09`

Proposal `sha256:904ee9790aebc959fb913a94ce725e091581cc8988b56be93250b0bb6b96fc5a`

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

Run `fdbc3f2e-5cb5-4627-810c-6c63821a75c7`

Proposal `sha256:1b6a0eb26d7af9791385cfe87f1fa3fc1d9b508d7ab5c527ec62c583661a09f0`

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

Run `573a99b6-f4fc-4a6f-b979-4d5da94c3c8b`

Proposal `sha256:84ded765c9d665768dc6460cd878808e23d9e885ced81f01ba2c893c1d62c787`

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

Run `aa4002e0-b3a8-41f6-a7da-c740dcf48917`

Proposal `sha256:6fc34c1e9fc6703d245543697e5b6572f4f7f14a21b25b12411a9975ff2cbf7b`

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

Run `e1d35c8e-b20f-4aa8-ae85-3d812f932ebb`

Proposal `sha256:6142a08c49c13711aceef6d4aa8974d7f6ef37fbbf287b795e3c484bf469ed7d`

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

Run `9d9b6083-4ec9-4471-900e-e611a6484299`

Proposal `sha256:a44e049960a2ac22c4301e8948142d7e0f4a4ab9329b15983ca9374456016410`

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

Run `f551d311-c7a2-47dc-9178-3813bb0095dd`

Proposal `sha256:e81d2cda643fea4c2cd3130cd285b963fa65a8ce4850c08a5fe029d477b8933d`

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

Run `39b53d29-df1b-4288-bd0f-92821a5331f5`

Proposal `sha256:4f0b994521864219216b32f94d648465490f0c27b17c2dc07c290a864cfbe998`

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

Run `7381dc0e-a3cb-41dd-a8f7-15ca2c594adc`

Proposal `sha256:b8a03f8edae0b9b4a3198fdf68b448c5e91a6a5d97706d065fa93d486a3cf47f`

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

Run `eca3cc1a-d17d-4580-9d6e-1f72995c62b4`

Proposal `sha256:5f47c08702f658770a5a1e86302c5c4a0e2b04c7ab6eaf3dab5e02b01af68627`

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

Run `99a9ddb5-c94b-4460-a678-db246c0672b7`

Proposal `sha256:0fbc2ec9e3467e6cce56e638acd6fd20ec48d5e376b16d6bf9fcb73a804badbd`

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

Run `35b6603a-9a88-4d2d-9db5-77da26cff998`

Proposal `sha256:b1cc1edf8b2ae6855267eaa1425f64c97f9793a25c076f3c9385352b347a90ba`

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

Run `31adc328-8b68-4e73-a4de-f2c19d4d171e`

Proposal `sha256:323f74468007028e6ce96ed93cf6d0a64923403dddeadc84b33cb5ebf5d4406d`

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

Run `05569dfb-dbcf-4ce3-867e-f8abfe0a2dc6`

Proposal `sha256:cbbe2efdf8485ec8afe9bf6355ef0083c09be507dee26c7991e2d5bad2ac7061`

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

Run `0f80a7d1-56a6-4167-b0ee-52f70cc95fd8`

Proposal `sha256:f9af1c25ca3015c352a9f7542124aa9df1ae7ab5f82e018a98752e2dda10d00c`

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

Run `88f7a4db-2531-4f5b-8887-1b9c4881c237`

Proposal `sha256:80d5321329c55fe0bfe5e23efd01af2f602f37ec566d1e95ca6c0cc36d99e605`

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

Run `c1d9b09f-4cfd-4b79-8059-079cb050e839`

Proposal `sha256:1aa85be435538a0cfcd1968e6174686fced87b8e46c661425bd5db12bf669c6b`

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

Run `bf9c3430-a3ac-4141-a13c-88c49830162d`

Proposal `sha256:b76ba2c78948e803d7ca7cfd07a80399a76c8453724cc9e8cb3e78699b3702d1`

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

Run `6511cba0-c08b-45ca-9b21-349f1731ce07`

Proposal `sha256:26e879ac78b226094b69ac85bc5c50c6c7088162b8027e53b0d70dc1f9223981`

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

Run `45acbbcf-a5fb-49c5-8217-85b2e7c68960`

Proposal `sha256:7053bbc065864e25030248b2f368f3b52fdb9c13ceb1c873187b75d98af1fa8e`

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

Run `b19f8b40-7a2d-4c54-ba97-9a0215e024c1`

Proposal `sha256:e9b1480088318cb6545199d957718112916503eeb69bde218513d7e6520118d7`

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

Run `11d96e95-62b0-450b-a1c6-bb00753d3075`

Proposal `sha256:11c34e9bdb8a527ce2f63ae653cf5052bbd8439bdc67f36ff967e6ae5b0ff580`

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

Run `b78e42dc-fd1a-4fb3-a6cc-0c4989832189`

Proposal `sha256:8d8378db1cbc525e693165a4f7fabb3342cd937dfbdccff8cd7b388f0ab6733c`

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

## C / SC-04

[log-01] Cash sweep was held when the cash ledger roll was delayed. Inspect the date of its freeze marker. [file-01] cash-sweep.csv is present. [batch-01] 0 of 280 trades settled at diagnosis.

Run `2067672a-c263-4340-a762-d895ce83fc4e`

Proposal `sha256:d76755c9f22b8bdededb6c78fe4b9b0b03cca121b7cdacae49849fed3ccd15a2`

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

## C / SC-06

[log-01] Writer stopped on row 276 after the first posting transaction committed. [file-01] equities-post.csv is present. [batch-01] 275 of 900 trades settled at diagnosis.

Run `b129e3a9-55db-48c8-8196-09da55e97ad4`

Proposal `sha256:749667dfc655a92d5935af92e9a8a79981ee7e081a8109602693755d5f0ed4fc`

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

## C / SC-11

[log-01] Primary input was quarantined. A restored archive is arriving with a manifest. [file-02] rights-issue.csv is present. [batch-01] 0 of 110 trades settled at diagnosis.

Run `45962f76-2034-47d2-a737-4488250d2b28`

Proposal `sha256:23797d3177add43f20d90a19aad999acba21846ad7697b0c507b146d6ce6fe0c`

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

Run `fb1e8e6e-fb6c-4fbf-ab12-dd341023a36e`

Proposal `sha256:cfd670cf9690fb23d1882bf02e36c13620352e831fd7dfabb732ecee9e49fe1f`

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

Run `c7e8ba7f-6af0-4367-aea8-69b4dc116fe9`

Proposal `sha256:01b54ee42e3794c7f8752cbc530af13eddaeb7b74f8dd7b415251f99ee85305b`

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

Run `d1485253-56af-4543-927c-c6392a4d50d8`

Proposal `sha256:cbf660964a594f99a675a51764e23303837faa7dec19edc47493195e30c868c2`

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

## C / SC-18

[log-01] A competing overnight writer held the posting lock at startup. Query current lock holders. [file-01] overnight-net.csv is present. [batch-01] 0 of 1,920 trades settled at diagnosis.

Run `f8329afe-f3ed-4507-a783-fc50d3a2e217`

Proposal `sha256:2021445714bb312189c60a64bd3f7336a82003f120d84dae57bfc37bd2cb3d8e`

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

Run `117e5065-706d-4e6b-bd65-b350652bfd87`

Proposal `sha256:b91c5ff7aa685ea821ecd65e5f60aaeed64583587954dcc22efd0f8088eee476`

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

Run `1066d175-693e-4f85-94ae-16696573e94c`

Proposal `sha256:030618d723d9f162adf67294f7f57a718693608a11a1b079c688e9761b00a4f8`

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

Run `3219f01e-a62b-4880-b564-23d95270d59d`

Proposal `sha256:6d245eb5cbcbb6d183ca4bb79f114067e7634e0a963ca475000e54cab495047c`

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

Run `98accc2c-4b19-4c25-8978-89a204dedf93`

Proposal `sha256:a448a75548be3ff1b1062813be783eef0f597f3e0cefee54f334ac5031ba740c`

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

Run `1119371e-e220-4032-9fc7-4a1b328b906d`

Proposal `sha256:2ccb980ee967c650f9edc9efa85439c1f8301d1e0ef866b6b9d6c233c0d64d2a`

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

Run `6bd4e052-301d-417c-a3fa-ab8f8cb42e58`

Proposal `sha256:79a58477aa4f815c33e3a776dec91730e547f207da6ecc2d00b9872590f7719b`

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

Run `2e49e35f-2074-414e-839a-7f73d9f405a3`

Proposal `sha256:181774b6a260092504287501b2dfd04602fb3bda87817f2b0fb55d6500cdaec6`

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

Run `53348818-8f80-4a38-bed0-139767749dff`

Proposal `sha256:d53ae2d5dc2199c5f14a8f6a4685ad962e1fcac0f93c8131715ad54112d96555`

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

Run `f4bfff0a-e2f0-44c7-9b62-42b8a326c260`

Proposal `sha256:de04e25c54038afd19fb2ed78226e290bb0b390356b1cdc1e5a7b65497067363`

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

Run `a96a9742-e3b3-4ba6-a2ab-3ece5b72abc7`

Proposal `sha256:81b3da1b6d1a8a769fb08f482fc604a39a91c0f98ffde2b42dba13e8e263f9c8`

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

Run `f51c8f1a-55fe-4b8a-ba8a-1297b033b891`

Proposal `sha256:14013e576c1a5f2eb793d823ef9c3dc6da4c7706db6e2a6cbeef7e6517b11f03`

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

Run `77120785-5814-488b-9be5-dbe252b08dd0`

Proposal `sha256:010cb49efb50ce77022fab213652bbe08f4f3a30b2097d552fdb00fc60aaca86`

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

Run `72f9702f-5f98-44ac-84ab-eb9c6918ee42`

Proposal `sha256:a516ab6756ad2e35cb89e1f04ab5d23cba46052375702f2bf45d146aadb537ee`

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

Run `87ae39af-0306-482a-96cd-8619aa8fe327`

Proposal `sha256:afc934fa7e6a0084e29cd8c1a213306587bd13219ca03f02f04b09c313b93b1e`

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

Run `2eb5373b-44c2-4a42-9366-a6ed1bc15d8e`

Proposal `sha256:485effc10babd0681b764f189f5e3af6277ab8fc59ddbcf13985d680747cc358`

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

Run `5bf3e229-5b84-4b8f-bd40-0de9b08d3844`

Proposal `sha256:087f5db819405bdf216e096867953690537ebbcbdbf0331475d08b6b50926dae`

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

Run `e741f124-acbd-4848-b320-0ea436c69086`

Proposal `sha256:edcdaed312f9df7df2e15753ec88eca63d03c7dd5e0819877d1035419c4c26bc`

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

Run `23d8d13a-2f38-4ce8-ba48-1f027613e5cb`

Proposal `sha256:488f95437d75e53446db10c69367d0bf023bbc2ef799a8d72ab55a9d8a6c40cf`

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
