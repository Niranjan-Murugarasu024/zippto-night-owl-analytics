# 04. Database Migrations

- Tracked in `control.schema_migrations` (`version`, `migration_name`, `checksum`, `applied_at_utc`, `execution_status`).
- Numbered scripts in `sql/stage4/05_migrations/` (`001_initial_warehouse.sql`, `002_scd_dimensions.sql`).
- Checksum verification refuses to silently rerun any migration whose file contents changed after application.
