# 09. Silver Reconciliation

## Bronze-to-Silver Orders Reconciliation

| Stage / Bucket | Row Count |
|---|---:|
| Bronze `orders` input rows | 340,249 |
| Unknown city quarantined | 0 |
| Invalid timestamp quarantined | 0 |
| Stage A exact duplicates removed | 1,133 |
| Stage B normalized duplicates removed | 2,569 |
| Stage C conflicting `order_id` rows quarantined | 0 |
| Silver base `orders` (`DELIVERED` + `CANCELLED`, incl. test) | 326,542 |
| Silver `refunds` (linked `REFUNDED`) | 10,005 |
| Orphan `REFUNDED` quarantined | 0 |
| **Accounted Total** (`0 + 0 + 1,133 + 2,569 + 0 + 326,542 + 10,005 + 0`) | **340,249** |
| **Balance Check** | **PASSED** |

## Test & Non-Test Status Reconciliation

- Raw test rows in Bronze (`is_test == True`): `917`
- Deduplicated test records: `900` (`DELIVERED`: `870`, `CANCELLED`: `30`, `REFUNDED`: `0`)
- Deduplicated non-test records (`is_test == False`): `335,647`
  - `DELIVERED`: `316,981`
  - `REFUNDED`: `10,005`
  - `CANCELLED`: `8,661`
  - Sum: `316,981 + 10,005 + 8,661 = 335,647` (exact match to target).

## Dimension & Cost Table Reconciliation

- `customers`: `42,000` -> `42,000`
- `stores`: `28` -> `28`
- `riders`: `240` -> `240`
- `experiment_assignment`: `42,000` -> `42,000`
- `cost_rider_by_hour`: `24` -> `24`
- `cost_sheet`: `1` -> `1`
