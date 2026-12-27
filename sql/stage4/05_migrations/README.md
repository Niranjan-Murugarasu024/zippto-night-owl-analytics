# Stage 4 Database Migrations (`sql/stage4/05_migrations/`)

Numbered, checksum-verified migrations tracked in `control.schema_migrations`:
- `001_initial_warehouse.sql`: Initializes `src_gold`, `dw`, `mart`, `audit`, `control`.
- `002_scd_dimensions.sql`: Creates persistent sequences and `dw.dim_customer_scd1` / `dw.dim_store_scd2`.

Applied migrations are never modified; any checksum mismatch raises an error.
