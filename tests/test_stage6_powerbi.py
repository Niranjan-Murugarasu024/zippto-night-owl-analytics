"""
Stage 6 Validation Suite: Power BI Prep Layer, PBIP/TMDL Structure,
Visual Bindings, and All 24 Financial & Experiment Reconciliation Anchors.
"""

import json
from pathlib import Path
import re
import pandas as pd
import pytest


ROOT = Path(r"e:\Accio")
GOLD_DIR = ROOT / "data" / "gold"
PREP_DIR = ROOT / "data" / "powerbi_prep"
PBIP_DIR = ROOT / "powerbi" / "Zippto_Night_Owl"


def test_prep_layer_enhancements_and_gold_immutability():
    gold_feuw = pd.read_parquet(GOLD_DIR / "facts" / "FactExperimentUserWeek.parquet")
    prep_feuw = pd.read_parquet(PREP_DIR / "FactExperimentUserWeek.parquet")
    assert "customer_key" not in gold_feuw.columns  # Gold untouched
    assert "customer_key" in prep_feuw.columns
    assert len(prep_feuw) == 336000
    assert prep_feuw["customer_key"].isna().sum() == 0

    prep_feu = pd.read_parquet(PREP_DIR / "FactExperimentUsers.parquet")
    assert len(prep_feu) == 42000
    assert "has_any_post_assignment_order" in prep_feu.columns
    assert "has_any_post_assignment_delivered_order" in prep_feu.columns
    assert (prep_feu["has_any_post_assignment_delivered_order"] == (prep_feu["post_assignment_total_orders"] > 0)).all()
    assert int((~prep_feu["has_any_post_assignment_delivered_order"]).sum()) == 4420
    assert int((~prep_feu["has_any_post_assignment_order"]).sum()) == 4272
    assert int((prep_feu["has_any_post_assignment_order"] & ~prep_feu["has_any_post_assignment_delivered_order"]).sum()) == 148


def test_all_24_reconciliation_anchors():
    fo = pd.read_parquet(GOLD_DIR / "facts" / "FactOrders.parquet")
    fsnc = pd.read_parquet(GOLD_DIR / "facts" / "FactStoreNightCosts.parquet")
    feu = pd.read_parquet(PREP_DIR / "FactExperimentUsers.parquet")
    s5_prim = pd.read_parquet(PREP_DIR / "Stage5PrimaryResult.parquet").iloc[0]
    s5_econ = pd.read_parquet(PREP_DIR / "Stage5EconomicResults.parquet").set_index("metric_column")

    since = fo[fo["is_since_launch"]]
    night = since[since["is_night_order"]]
    day = since[~since["is_night_order"]]

    # 12 Operational & Financial Anchors
    assert len(fo) == 316981
    assert len(night) / len(since) * 100.0 == pytest.approx(16.8904, abs=1e-4)
    assert night["gmv"].mean() == pytest.approx(475.08, abs=0.01)
    assert day["gmv"].mean() == pytest.approx(575.30, abs=0.01)
    assert night["on_time_flag"].mean() * 100.0 == pytest.approx(80.31, abs=0.01)
    assert day["on_time_flag"].mean() * 100.0 == pytest.approx(66.58, abs=0.01)

    fixed_cost = float(fsnc["fixed_store_night_cost"].sum())
    night_op_cm = float(night["variable_contribution_margin"].sum()) - fixed_cost
    assert night_op_cm == pytest.approx(-714893.05, abs=0.01)
    assert night_op_cm / len(night) == pytest.approx(-24.36, abs=0.01)
    assert day["variable_contribution_margin"].mean() == pytest.approx(94.88, abs=0.01)

    cust_night_cnt = night.groupby("customer_id").size()
    repeat_rate = (cust_night_cnt >= 2).sum() / len(cust_night_cnt) * 100.0
    assert repeat_rate == pytest.approx(85.72, abs=0.01)
    assert night["refund_amount"].sum() / night["gmv"].sum() * 100.0 == pytest.approx(2.72, abs=0.01)
    assert day["refund_amount"].sum() / day["gmv"].sum() * 100.0 == pytest.approx(1.81, abs=0.01)

    # 12 Experiment Anchors
    t = feu[feu["experiment_group"] == "free_delivery"]
    c = feu[feu["experiment_group"] == "control"]
    assert len(t) == 21098
    assert len(c) == 20902
    assert int(t["post_assignment_night_orders"].sum()) == 15754
    assert int(c["post_assignment_night_orders"].sum()) == 13589
    assert t["post_assignment_night_orders"].mean() == pytest.approx(0.746706, abs=1e-6)
    assert c["post_assignment_night_orders"].mean() == pytest.approx(0.650129, abs=1e-6)
    assert s5_prim["relative_lift_pct"] == pytest.approx(14.85, abs=0.01)
    assert s5_prim["ate_absolute_diff"] == pytest.approx(0.0966, abs=1e-4)
    assert s5_prim["bootstrap_abs_ci_low"] == pytest.approx(0.0671, abs=1e-4)
    assert s5_prim["bootstrap_abs_ci_high"] == pytest.approx(0.1265, abs=1e-4)
    assert s5_econ.loc["post_assignment_total_net_revenue", "per_user_ate"] == pytest.approx(-0.1078, abs=1e-4)
    assert s5_econ.loc["post_assignment_total_variable_cm", "per_user_ate"] == pytest.approx(-7.7527, abs=1e-4)
    assert s5_econ.loc["post_assignment_night_variable_cm", "per_user_ate"] == pytest.approx(-12.73, abs=0.01)


def test_pbip_tmdl_and_report_visual_bindings():
    assert (PBIP_DIR / "Zippto_Night_Owl.pbip").is_file()
    sm_def = PBIP_DIR / "Zippto_Night_Owl.SemanticModel" / "definition"
    assert (sm_def / "model.tmdl").is_file()
    assert (sm_def / "relationships.tmdl").is_file()

    # Verify no bidirectional or Stage5 relationships, and validate all 26 relationships
    rels_txt = (sm_def / "relationships.tmdl").read_text(encoding="utf-8")
    assert "crossFilteringBehavior: bothDirections" not in rels_txt
    assert "Stage5" not in rels_txt

    # Collect all defined columns & measures from TMDL
    defined_refs = set()
    defined_tables = set()
    for tmdl_path in (sm_def / "tables").glob("*.tmdl"):
        tname = tmdl_path.stem
        defined_tables.add(tname)
        txt = tmdl_path.read_text(encoding="utf-8")
        for m1, m2 in re.findall(r"^\tmeasure (?:'([^']+)'|([^\s=]+))\s*=", txt, flags=re.MULTILINE):
            defined_refs.add(f"{tname}.{m1 or m2}")
        cols_lower = set()
        for c1, c2 in re.findall(r"^\tcolumn (?:'([^']+)'|([^\s]+))", txt, flags=re.MULTILINE):
            c = c1 or c2
            assert c.lower() not in cols_lower, f"Case-insensitive duplicate column {c} in {tname}"
            cols_lower.add(c.lower())
            defined_refs.add(f"{tname}.{c}")

    # Validate relationship endpoints against defined tables/columns
    rel_blocks = [b for b in re.split(r"(?m)^relationship ", rels_txt) if b.strip()]
    assert len(rel_blocks) == 26, f"Expected 26 relationships, found {len(rel_blocks)}"
    for block in rel_blocks:
        from_m = re.search(r"fromColumn:\s*([A-Za-z0-9_]+)\.([A-Za-z0-9_]+)", block)
        to_m = re.search(r"toColumn:\s*([A-Za-z0-9_]+)\.([A-Za-z0-9_]+)", block)
        assert from_m and to_m, f"Malformed relationship block:\n{block}"
        assert f"{from_m.group(1)}.{from_m.group(2)}" in defined_refs
        assert f"{to_m.group(1)}.{to_m.group(2)}" in defined_refs

    # Validate all Table[Column] references in _Measures.tmdl
    measures_txt = (sm_def / "tables" / "_Measures.tmdl").read_text(encoding="utf-8")
    for tbl, col in re.findall(r"\b([A-Za-z0-9_]+)\[([^\]]+)\]", measures_txt):
        assert tbl in defined_tables, f"Unknown table {tbl} in _Measures.tmdl"
        assert f"{tbl}.{col}" in defined_refs, f"Unknown reference {tbl}[{col}] in _Measures.tmdl"

    # Verify all 6 pages and visual definitions (Enhanced PBIR or PBIR-Legacy)
    rep_dir = PBIP_DIR / "Zippto_Night_Owl.Report"
    pages_json_path = rep_dir / "definition" / "pages" / "pages.json"
    if pages_json_path.is_file():
        pages_meta = json.loads(pages_json_path.read_text(encoding="utf-8"))
        page_ids = pages_meta.get("pageOrder", [])
        assert len(page_ids) == 6, f"Expected 6 pages in pages.json, found {len(page_ids)}"
        seen_visual_ids = set()
        non_textbox_count = 0
        for pid in page_ids:
            pdir = rep_dir / "definition" / "pages" / pid
            assert (pdir / "page.json").is_file(), f"Missing page.json for {pid}"
            vfiles = list((pdir / "visuals").glob("*/visual.json"))
            assert len(vfiles) > 0, f"Empty visuals folder for page {pid}"
            for vf in vfiles:
                vobj = json.loads(vf.read_text(encoding="utf-8"))
                vid = vobj.get("name")
                assert vid and vid not in seen_visual_ids, f"Missing or duplicate visual ID: {vid}"
                seen_visual_ids.add(vid)
                vtype = vobj.get("visual", {}).get("visualType")
                if vtype != "textbox":
                    non_textbox_count += 1
        assert non_textbox_count >= 50, f"Expected >= 50 data/slicer visuals, found {non_textbox_count}"
        return

    rep = json.loads((rep_dir / "report.json").read_text(encoding="utf-8"))
    assert len(rep["sections"]) == 6
    seen_visual_ids = set()
    non_textbox_count = 0
    for sec in rep["sections"]:
        assert len(sec["visualContainers"]) > 0, f"Empty page: {sec.get('displayName')}"
        for vc in sec["visualContainers"]:
            cfg = json.loads(vc["config"])
            vid = cfg.get("name")
            assert vid and vid not in seen_visual_ids, f"Missing or duplicate visual ID: {vid}"
            seen_visual_ids.add(vid)
            sv = cfg["singleVisual"]
            vtype = sv["visualType"]
            if vtype == "textbox":
                assert "general" in sv.get("objects", {}), f"Textbox {vid} missing text content"
                continue
            non_textbox_count += 1
            projs = sv.get("projections", {})
            assert projs, f"Visual {vid} ({vtype}) has empty projections"
            pq = sv.get("prototypeQuery")
            assert pq and pq.get("Version") == 2, f"Visual {vid} ({vtype}) missing prototypeQuery v2"
            assert pq.get("From"), f"Visual {vid} ({vtype}) has empty prototypeQuery.From"
            select_names = {s.get("Name") for s in pq.get("Select", []) if s.get("Name")}
            assert select_names, f"Visual {vid} ({vtype}) has empty prototypeQuery.Select"
            for items in projs.values():
                for it in items:
                    qref = it["queryRef"]
                    assert qref in defined_refs, f"Unresolved queryRef: {qref}"
                    assert qref in select_names, f"Visual {vid} ({vtype}) queryRef {qref} missing from prototypeQuery.Select"
            if vid == "p1_trend":
                assert set(projs.keys()) == {"Category", "Y", "Y2"}, f"p1_trend must use Category/Y/Y2, got {projs.keys()}"
            if vid == "p3_city_cm":
                assert pq.get("OrderBy") and pq["OrderBy"][0]["Direction"] == 1, "p3_city_cm must sort ascending (Worst to Best)"
            if vtype == "slicer":
                assert sv.get("objects", {}).get("header", [{}])[0].get("properties", {}).get("show", {}).get("expr", {}).get("Literal", {}).get("Value") == "false"
            if vtype == "card":
                assert sv.get("objects", {}).get("categoryLabels", [{}])[0].get("properties", {}).get("show", {}).get("expr", {}).get("Literal", {}).get("Value") == "false"
    assert non_textbox_count >= 50, f"Expected >= 50 data/slicer visuals, found {non_textbox_count}"
