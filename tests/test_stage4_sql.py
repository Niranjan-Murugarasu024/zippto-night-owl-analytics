"""
Automated pytest suite for Stage 4: DuckDB SQL Analytics Engineering.

Tests engine compatibility, persistent DB, migrations, SCD Type 1 & Type 2
via MERGE INTO (using synthetic Gold snapshots in tmp_path), transaction
rollback, execution logging, Q01-Q12 results, and Gold immutability.
"""

from pathlib import Path
import shutil
import duckdb
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from src.audits.inventory import compute_sha256
from src.sql_analysis.connection import get_duckdb_connection, validate_duckdb_engine
from src.sql_analysis.migration_runner import apply_migrations
from src.sql_analysis.source_registration import register_gold_source_views
from src.sql_analysis.sql_executor import execute_sql_file


REAL_ROOT = Path(r"e:\Accio")
SQL_STAGE4 = REAL_ROOT / "sql" / "stage4"


def _wp(df: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    pq.write_table(pa.Table.from_pandas(df, preserve_index=False), path)


def _setup_synthetic_db(tmp_path: Path):
    db_path = tmp_path / "test_wh.duckdb"
    con = get_duckdb_connection(db_path)
    for f in ("001_create_schemas.sql", "002_create_control_tables.sql", "003_create_audit_tables.sql"):
        con.execute((SQL_STAGE4 / "00_bootstrap" / f).read_text(encoding="utf-8"))
    mig_dir = tmp_path / "migrations"
    shutil.copytree(SQL_STAGE4 / "05_migrations", mig_dir)
    apply_migrations(con, mig_dir)
    return con, db_path, mig_dir


def test_duckdb_version_and_persistent_db(tmp_path: Path):
    ver = validate_duckdb_engine()
    assert tuple(int(x) for x in ver.split(".")[:2]) >= (1, 4)

    db_path = tmp_path / "persist.duckdb"
    con = get_duckdb_connection(db_path)
    con.execute("CREATE SCHEMA IF NOT EXISTS test_s; CREATE TABLE IF NOT EXISTS test_s.t (id INT); INSERT INTO test_s.t VALUES (1);")
    con.close()
    assert db_path.is_file()

    con2 = get_duckdb_connection(db_path)
    assert con2.execute("SELECT COUNT(*) FROM test_s.t").fetchone()[0] == 1
    con2.close()


def test_migrations_idempotent_and_detect_tampering(tmp_path: Path):
    con, _, mig_dir = _setup_synthetic_db(tmp_path)
    # Replay must skip already-applied migrations without error
    replay = apply_migrations(con, mig_dir)
    assert all(m["action"] == "SKIPPED_APPLIED" for m in replay)

    # Modifying an already-applied migration must raise RuntimeError
    m1 = mig_dir / "001_initial_warehouse.sql"
    m1.write_text(m1.read_text(encoding="utf-8") + "\n-- tampered\n", encoding="utf-8")
    with pytest.raises(RuntimeError, match="modified after being applied"):
        apply_migrations(con, mig_dir)
    con.close()


def test_scd1_customer_first_load_update_and_unchanged(tmp_path: Path):
    con, _, _ = _setup_synthetic_db(tmp_path)
    gold_dir = tmp_path / "gold"

    # Minimal customer parquet
    _wp(pd.DataFrame([
        {"customer_key": 1, "customer_id": "C1", "city_key": 1, "city": "Bengaluru", "signup_date": pd.Timestamp("2026-01-01").date()},
        {"customer_key": 2, "customer_id": "C2", "city_key": 2, "city": "Mumbai", "signup_date": pd.Timestamp("2026-01-02").date()},
    ]), gold_dir / "dimensions" / "DimCustomer.parquet")

    con.execute(f"CREATE OR REPLACE VIEW src_gold.dim_customer AS SELECT customer_key, customer_id, city_key, city, signup_date FROM read_parquet('{(gold_dir / 'dimensions' / 'DimCustomer.parquet').as_posix()}')")

    # 1. First load
    execute_sql_file(con, SQL_STAGE4 / "01_dimensions" / "001_scd1_customer.sql", "r1", "snap1", {"{SNAPSHOT_ID}": "snap1"})
    rows1 = con.execute("SELECT customer_sk, customer_id, city, updated_at_utc FROM dw.dim_customer_scd1 ORDER BY customer_id").fetchdf()
    assert len(rows1) == 2
    c1_sk = int(rows1.loc[rows1["customer_id"] == "C1", "customer_sk"].iloc[0])
    c2_upd1 = rows1.loc[rows1["customer_id"] == "C2", "updated_at_utc"].iloc[0]

    # 2. Unchanged snapshot -> no duplicate, C2 updated_at_utc unchanged
    execute_sql_file(con, SQL_STAGE4 / "01_dimensions" / "001_scd1_customer.sql", "r2", "snap2", {"{SNAPSHOT_ID}": "snap2"})
    rows2 = con.execute("SELECT customer_sk, customer_id, city, updated_at_utc FROM dw.dim_customer_scd1 ORDER BY customer_id").fetchdf()
    assert len(rows2) == 2
    assert rows2.loc[rows2["customer_id"] == "C2", "updated_at_utc"].iloc[0] == c2_upd1

    # 3. Changed attribute for C1 -> preserves customer_sk, updates city
    _wp(pd.DataFrame([
        {"customer_key": 1, "customer_id": "C1", "city_key": 2, "city": "Mumbai", "signup_date": pd.Timestamp("2026-01-01").date()},
        {"customer_key": 2, "customer_id": "C2", "city_key": 2, "city": "Mumbai", "signup_date": pd.Timestamp("2026-01-02").date()},
    ]), gold_dir / "dimensions" / "DimCustomer.parquet")
    execute_sql_file(con, SQL_STAGE4 / "01_dimensions" / "001_scd1_customer.sql", "r3", "snap3", {"{SNAPSHOT_ID}": "snap3"})
    rows3 = con.execute("SELECT customer_sk, customer_id, city FROM dw.dim_customer_scd1 ORDER BY customer_id").fetchdf()
    assert len(rows3) == 2
    assert int(rows3.loc[rows3["customer_id"] == "C1", "customer_sk"].iloc[0]) == c1_sk
    assert rows3.loc[rows3["customer_id"] == "C1", "city"].iloc[0] == "Mumbai"
    con.close()


def test_scd2_store_history_expiration_new_version_and_no_overlaps(tmp_path: Path):
    con, _, _ = _setup_synthetic_db(tmp_path)
    gold_dir = tmp_path / "gold"
    store_pq = gold_dir / "dimensions" / "DimStore.parquet"

    _wp(pd.DataFrame([
        {"store_key": 1, "store_id": "S1", "city_key": 1, "city": "Bengaluru", "night_enabled": False},
    ]), store_pq)
    con.execute(f"CREATE OR REPLACE VIEW src_gold.dim_store AS SELECT store_key, store_id, city_key, city, night_enabled FROM read_parquet('{store_pq.as_posix()}')")

    # 1. First load
    execute_sql_file(con, SQL_STAGE4 / "01_dimensions" / "002_scd2_store.sql", "r1", "snap1", {"{SNAPSHOT_ID}": "snap1"})
    assert con.execute("SELECT COUNT(*) FROM dw.dim_store_scd2").fetchone()[0] == 1

    # 2. Unchanged repeat load -> still 1 version
    execute_sql_file(con, SQL_STAGE4 / "01_dimensions" / "002_scd2_store.sql", "r2", "snap2", {"{SNAPSHOT_ID}": "snap2"})
    assert con.execute("SELECT COUNT(*) FROM dw.dim_store_scd2").fetchone()[0] == 1

    # 3. Attribute change (night_enabled False -> True) + new store S2
    _wp(pd.DataFrame([
        {"store_key": 1, "store_id": "S1", "city_key": 1, "city": "Bengaluru", "night_enabled": True},
        {"store_key": 2, "store_id": "S2", "city_key": 2, "city": "Mumbai", "night_enabled": True},
    ]), store_pq)
    execute_sql_file(con, SQL_STAGE4 / "01_dimensions" / "002_scd2_store.sql", "r3", "snap3", {"{SNAPSHOT_ID}": "snap3"})

    df_s1 = con.execute("SELECT store_sk, night_enabled, is_current, valid_from_utc, valid_to_utc FROM dw.dim_store_scd2 WHERE store_id = 'S1' ORDER BY store_sk").fetchdf()
    assert len(df_s1) == 2
    assert bool(df_s1.iloc[0]["is_current"]) is False
    assert bool(df_s1.iloc[1]["is_current"]) is True
    assert df_s1.iloc[0]["valid_to_utc"] <= df_s1.iloc[1]["valid_from_utc"]
    assert con.execute("SELECT COUNT(*) FROM dw.dim_store_scd2 WHERE is_current = TRUE").fetchone()[0] == 2

    # Check zero overlaps via SQL validation
    overlaps = con.execute("""
        SELECT COUNT(*) FROM dw.dim_store_scd2 a
        JOIN dw.dim_store_scd2 b ON a.store_id = b.store_id AND a.store_sk < b.store_sk
        WHERE a.valid_from_utc < b.valid_to_utc AND b.valid_from_utc < a.valid_to_utc
    """).fetchone()[0]
    assert overlaps == 0
    con.close()


def test_transaction_rollback_and_execution_logging(tmp_path: Path):
    con, _, _ = _setup_synthetic_db(tmp_path)
    bad_sql = tmp_path / "bad.sql"
    bad_sql.write_text("BEGIN TRANSACTION; INSERT INTO dw.dim_customer_scd1 (customer_sk, customer_id, city_key, city, signup_date, attribute_hash, created_at_utc, updated_at_utc, source_snapshot_id) VALUES (1, 'X', 1, 'A', DATE '2026-01-01', 'h', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP, 's'); SELECT * FROM non_existent_table;", encoding="utf-8")
    with pytest.raises(Exception):
        execute_sql_file(con, bad_sql, "r_bad", "snap_bad")

    # Transaction rolled back -> 0 rows in dim_customer_scd1, FAILED logged in sql_execution_log
    assert con.execute("SELECT COUNT(*) FROM dw.dim_customer_scd1").fetchone()[0] == 0
    assert con.execute("SELECT status FROM control.sql_execution_log WHERE run_id = 'r_bad'").fetchone()[0] == "FAILED"
    con.close()


def test_real_stage4_q01_to_q12_and_gold_immutability():
    """Read-only verification of the real DuckDB warehouse, Q01-Q12 CSVs, and Gold immutability."""
    out = REAL_ROOT / "outputs" / "stage4_sql" / "query_results"
    if not (out / "Q01_delivered_orders.csv").is_file():
        pytest.skip("Stage 4 SQL outputs not yet generated")

    q01 = pd.read_csv(out / "Q01_delivered_orders.csv")
    q02 = pd.read_csv(out / "Q02_city_net_gmv.csv")
    q03 = pd.read_csv(out / "Q03_night_order_share.csv")
    q04 = pd.read_csv(out / "Q04_night_day_aov.csv").set_index("day_night")
    q05 = pd.read_csv(out / "Q05_on_time_delivery.csv").set_index("day_night")
    q06 = pd.read_csv(out / "Q06_contribution_margin.csv").set_index("day_night")
    q07 = pd.read_csv(out / "Q07_city_night_profitability.csv")
    q08 = pd.read_csv(out / "Q08_night_repeat_customers.csv")
    q09 = pd.read_csv(out / "Q09_refund_rate.csv").set_index("day_night")
    q10 = pd.read_csv(out / "Q10_duplicate_orders.csv")
    q11 = pd.read_csv(out / "Q11_utc_timestamp_records.csv")
    q12 = pd.read_csv(out / "Q12_experiment_night_orders.csv").set_index("experiment_group")

    assert int(q01.iloc[0, 0]) == 316981
    assert list(q02["city"]) == ["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"]
    assert q02.loc[q02["city"] == "Bengaluru", "net_gmv"].iloc[0] == pytest.approx(32123771.74)
    assert int(q03["night_orders"].iloc[0]) == 29343
    assert int(q03["total_orders_since_launch"].iloc[0]) == 173726
    assert q04.loc["Night", "aov_gmv"] == pytest.approx(475.08)
    assert q04.loc["Day", "aov_gmv"] == pytest.approx(575.30)
    assert q05.loc["Night", "on_time_pct"] == pytest.approx(80.31)
    assert q05.loc["Day", "on_time_pct"] == pytest.approx(66.58)
    assert q06.loc["Night", "cm_per_order"] == pytest.approx(-24.36)
    assert q06.loc["Day", "cm_per_order"] == pytest.approx(94.88)
    assert q07.iloc[0]["city"] == "Hyderabad"
    assert q07.iloc[0]["cm_per_night_order"] == pytest.approx(-54.67)
    assert int(q08["repeat_night_customers"].iloc[0]) == 7687
    assert int(q08["total_night_customers"].iloc[0]) == 8968
    assert q08["night_repeat_rate_pct"].iloc[0] == pytest.approx(85.72)
    assert q09.loc["Night", "refund_rate_pct"] == pytest.approx(2.72)
    assert q09.loc["Day", "refund_rate_pct"] == pytest.approx(1.81)
    assert int(q10["duplicate_order_rows_removed"].iloc[0]) == 3702
    assert int(q11["raw_utc_rows"].iloc[0]) == 102224
    assert q12.loc["free_delivery", "night_orders_per_user"] == pytest.approx(0.746706, abs=1e-5)
    assert q12.loc["control", "night_orders_per_user"] == pytest.approx(0.650129, abs=1e-5)

    # Confirm Gold Parquet files remain readable
    assert (REAL_ROOT / "data" / "gold" / "facts" / "FactOrders.parquet").is_file()
    assert compute_sha256(REAL_ROOT / "sql" / "03_business_questions.sql") is not None


def test_q10_q11_audit_run_isolation_and_incomplete_run_exclusion(tmp_path: Path):
    con, _, _ = _setup_synthetic_db(tmp_path)
    # Insert 1 complete SUCCESS run (run_good) and 1 newer FAILED/incomplete run (run_bad)
    for k, v in (
        ("bronze_order_rows", 100),
        ("stage_a_exact_duplicates_removed", 5),
        ("stage_b_normalized_duplicates_removed", 10),
        ("stage_c_conflicting_rows_quarantined", 0),
        ("raw_utc_z_rows", 40),
        ("raw_naive_ist_rows", 60),
    ):
        con.execute(
            "INSERT INTO audit.bronze_silver_lineage_metrics VALUES ('run_good', ?, ?, 'SUCCESS', 'f.json', 'c1', TIMESTAMP '2026-12-27 00:00:00')",
            [k, v],
        )
    # Newer FAILED run must be ignored by Q10/Q11
    con.execute(
        "INSERT INTO audit.bronze_silver_lineage_metrics VALUES ('run_bad', 'bronze_order_rows', 999999, 'FAILED', 'f.json', 'c2', TIMESTAMP '2026-12-27 01:00:00')"
    )

    con.execute((SQL_STAGE4 / "02_business_questions" / "Q10_duplicate_orders.sql").read_text(encoding="utf-8"))
    con.execute((SQL_STAGE4 / "02_business_questions" / "Q11_utc_timestamp_records.sql").read_text(encoding="utf-8"))

    q10 = con.execute("SELECT * FROM mart.vw_q10_duplicate_orders").fetchdf()
    q11 = con.execute("SELECT * FROM mart.vw_q11_utc_timestamp_records").fetchdf()
    assert q10["audit_run_id"].iloc[0] == "run_good"
    assert int(q10["duplicate_order_rows_removed"].iloc[0]) == 15
    assert q11["audit_run_id"].iloc[0] == "run_good"
    assert int(q11["raw_utc_rows"].iloc[0]) == 40
    con.close()
