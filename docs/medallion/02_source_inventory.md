# 02. Source Inventory — Zippto Night Owl

## Discovery Policy

The discovery module (`src/bronze/source_discovery.py`) checks `data/raw/` first and falls back to the project root (`E:\Accio\`). All 7 expected source files were discovered directly in `E:\Accio\` without duplicating or moving the raw files.

## Discovered Sources

| Source Name | Filename | Category | Format | Size (Bytes) | Rows | Cols | SHA-256 | Status |
|---|---|---|---|---:|---:|---:|---|---|
| `orders` | `orders.csv` | Transactional Dataset | `csv` | 36,922,116 | 340,249 | 15 | `edc4f4fe34450a0651fdc2e34a60a2aca5d440c7de36e5461391f58b191b643a` | Discovered & Verified |
| `customers` | `customers.csv` | Master Dataset | `csv` | 1,172,579 | 42,000 | 3 | `27f8a912c85715843d158ba13d9fd1bff4f69c5de262e88b216a5da3da02323a` | Discovered & Verified |
| `stores` | `stores.csv` | Master Dataset | `csv` | 628 | 28 | 3 | `1cb786716e2d85a68eefa7f1b2af90df827f821b33f6dbe6423703759534adfc` | Discovered & Verified |
| `riders` | `riders.csv` | Master Dataset | `csv` | 4,094 | 240 | 2 | `08f1467ad0ae74ebe0b993a83b5646badde1343a4dbf73bbf1af531f36f2bfa9` | Discovered & Verified |
| `experiment_assignment` | `experiment_assignment.csv` | Reference / Experiment Dataset | `csv` | 1,260,629 | 42,000 | 3 | `93f293de82d980d78f0d2a9793a25604db3c3939819ba5575467c3433e50a721` | Discovered & Verified |
| `cost_rider_by_hour` | `cost_rider_by_hour.csv` | Cost Sheet | `csv` | 208 | 24 | 2 | `4f8ba6517b8b0ee5b9c973fd2251528237cc6de68f49ccd79a35f2b010ec9340` | Discovered & Verified |
| `cost_sheet` | `cost_sheet.json` | Cost Sheet | `json` | 324 | 1 | 4 | `fc6edd8559a59e517c8d1db386a632f9e3e6b2519b9c3c671a541ebe90a920e7` | Discovered & Verified |

## Missing Sources

None. All 7 expected sources were discovered, readable, and validated against their critical columns.
