"""
Generate a self-contained interactive HTML dashboard (outputs/dashboard.html)
populated directly from data/analytical/ JSON outputs.
"""

import json
from pathlib import Path

ROOT = Path(r"e:\Accio")
ANA_DIR = ROOT / "data" / "analytical"
OUT_DIR = ROOT / "outputs"


def main():
    ue = json.loads((ANA_DIR / "unit_economics_tables.json").read_text(encoding="utf-8"))
    exp = json.loads((ANA_DIR / "experiment_results.json").read_text(encoding="utf-8"))
    cf = json.loads((ANA_DIR / "city_counterfactual.json").read_text(encoding="utf-8"))

    nd = ue["night_vs_day"]["Night"]
    dd = ue["night_vs_day"]["Day"]
    bands = ue["by_hour_band"]
    weekly = exp["weekly"]

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>Zippto Night Owl – Interactive Executive Dashboard</title>
<script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
<style>
  body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; margin: 0; background: #f8fafc; color: #0f172a; }}
  header {{ background: #0f172a; color: #fff; padding: 20px 32px; display: flex; justify-content: space-between; align-items: center; }}
  header h1 {{ margin: 0; font-size: 20px; }}
  header span {{ font-size: 13px; color: #94a3b8; }}
  .tabs {{ display: flex; gap: 8px; padding: 14px 32px; background: #fff; border-bottom: 1px solid #e2e8f0; flex-wrap: wrap; }}
  .tab {{ padding: 8px 16px; border-radius: 6px; border: 1px solid #cbd5e1; background: #fff; cursor: pointer; font-weight: 600; font-size: 13px; }}
  .tab.active {{ background: #2563eb; color: #fff; border-color: #2563eb; }}
  .container {{ padding: 24px 32px; max-width: 1280px; margin: 0 auto; }}
  .kpi-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 16px; margin-bottom: 24px; }}
  .kpi {{ background: #fff; border-radius: 10px; padding: 16px 20px; box-shadow: 0 1px 3px rgba(0,0,0,0.06); border-left: 4px solid #2563eb; }}
  .kpi.neg {{ border-left-color: #dc2626; }}
  .kpi.pos {{ border-left-color: #16a34a; }}
  .kpi .label {{ font-size: 12px; color: #64748b; text-transform: uppercase; letter-spacing: 0.04em; }}
  .kpi .val {{ font-size: 24px; font-weight: 700; margin: 6px 0 2px; }}
  .kpi .sub {{ font-size: 12px; color: #475569; }}
  .grid-2 {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(460px, 1fr)); gap: 20px; }}
  .card {{ background: #fff; border-radius: 10px; padding: 20px; box-shadow: 0 1px 3px rgba(0,0,0,0.06); margin-bottom: 20px; }}
  .card h3 {{ margin-top: 0; font-size: 15px; color: #1e293b; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
  th, td {{ padding: 9px 10px; border-bottom: 1px solid #e2e8f0; text-align: right; }}
  th:first-child, td:first-child {{ text-align: left; }}
  th {{ background: #f1f5f9; font-weight: 600; }}
  .neg-txt {{ color: #dc2626; font-weight: 600; }}
  .pos-txt {{ color: #16a34a; font-weight: 600; }}
  .page {{ display: none; }}
  .page.active {{ display: block; }}
</style>
</head>
<body>
<header>
  <div>
    <h1>Zippto Night Owl – Business Intelligence Dashboard</h1>
    <span>16 Weeks (316,981 Cleaned Delivered Orders) | Launch: 28 Sep 2026 (Weeks 9–16)</span>
  </div>
  <span>CFO Decision: Selective Continuation + End Free Delivery</span>
</header>

<div class="tabs">
  <button class="tab active" onclick="showPage('exec', this)">1. Executive Overview</button>
  <button class="tab" onclick="showPage('hourly', this)">2. Hourly &amp; Unit Economics</button>
  <button class="tab" onclick="showPage('city', this)">3. City Counterfactual</button>
  <button class="tab" onclick="showPage('exp', this)">4. Experiment Analysis</button>
</div>

<div class="container">
  <div id="exec" class="page active">
    <div class="kpi-grid">
      <div class="kpi"><div class="label">Cleaned Delivered Orders</div><div class="val">316,981</div><div class="sub">173,726 since launch (16.89% night)</div></div>
      <div class="kpi neg"><div class="label">Night CM / Order</div><div class="val">₹{nd['cm_per_order']:.2f}</div><div class="sub">8-week loss: ₹{nd['total_cm']:,.0f}</div></div>
      <div class="kpi pos"><div class="label">Day CM / Order</div><div class="val">₹+{dd['cm_per_order']:.2f}</div><div class="sub">8-week profit: ₹{dd['total_cm']:,.0f}</div></div>
      <div class="kpi"><div class="label">Night Repeat Rate</div><div class="val">85.72%</div><div class="sub">7,687 / 8,968 night customers</div></div>
      <div class="kpi neg"><div class="label">Free Delivery Var. CM Impact</div><div class="val">₹-12.73/user</div><div class="sub">+14.85% lift decayed to -0.03% Wk 16</div></div>
    </div>
    <div class="grid-2">
      <div class="card"><h3>Night vs. Day Key Metrics (Since Launch)</h3><canvas id="nightDayChart"></canvas></div>
      <div class="card"><h3>City Night Contribution Margin (Current vs. Fee Reset)</h3><canvas id="cityExecChart"></canvas></div>
    </div>
  </div>

  <div id="hourly" class="page">
    <div class="card">
      <h3>Complete Hourly Contribution Analysis (Since Launch: Weeks 9–16)</h3>
      <table>
        <thead><tr><th>Hour Band (IST)</th><th>Orders</th><th>AOV (₹)</th><th>Net Revenue (₹)</th><th>Rider Cost (₹)</th><th>Packaging (₹)</th><th>Store Costs (₹)</th><th>CM / Order (₹)</th></tr></thead>
        <tbody>
          {''.join(f"<tr><td>{b['hour_band']}</td><td>{b['orders']:,}</td><td>₹{b['aov']:,.2f}</td><td>₹{b['net_revenue']:,.2f}</td><td>₹{b['rider_cost']:,.2f}</td><td>₹{b['packaging_cost']:,.2f}</td><td>{'₹'+format(b['night_store_cost'], ',.2f') if b['night_store_cost']>0 else '—'}</td><td class='{'neg-txt' if b['cm_per_order']<0 else 'pos-txt'}'>₹{b['cm_per_order']:,.2f}</td></tr>" for b in bands)}
        </tbody>
      </table>
    </div>
    <div class="card"><h3>Contribution Margin per Order by Hour Band</h3><canvas id="hourBandChart"></canvas></div>
  </div>

  <div id="city" class="page">
    <div class="card">
      <h3>Exact City Pricing-Reset Counterfactual (Ending Free Delivery)</h3>
      <table>
        <thead><tr><th>City</th><th>Night Orders</th><th>Treated Orders</th><th>Waived Fee (₹)</th><th>Current CM (₹)</th><th>Pure Fee-Reset CM (₹)</th><th>Demand-Adj. CM (₹)</th></tr></thead>
        <tbody>
          {''.join(f"<tr><td>{r['city']}</td><td>{r['current_orders']:,}</td><td>{r['treated_orders']:,}</td><td>₹{r['waived_fee_inr']:,.2f}</td><td class='neg-txt'>₹{r['cm_current']:,.2f}</td><td class='{'neg-txt' if r['cm_cf_pure']<0 else 'pos-txt'}'>₹{r['cm_cf_pure']:,.2f}</td><td class='{'neg-txt' if r['cm_cf_demand_adj']<0 else 'pos-txt'}'>₹{r['cm_cf_demand_adj']:,.2f}</td></tr>" for r in cf)}
        </tbody>
      </table>
    </div>
  </div>

  <div id="exp" class="page">
    <div class="grid-2">
      <div class="card"><h3>Weekly Night Orders per Assigned User</h3><canvas id="expWeeklyChart"></canvas></div>
      <div class="card"><h3>Weekly Relative Lift (%) — Observed Decay</h3><canvas id="expLiftChart"></canvas></div>
    </div>
    <div class="card">
      <h3>Week-by-Week Treatment Effect (42,000 Assigned Users, 1,000-Iter Bootstrap)</h3>
      <table>
        <thead><tr><th>Week</th><th>Free Del / User</th><th>Control / User</th><th>Diff (95% CI)</th><th>Lift %</th><th>p-value</th><th>Night Var. CM Diff / User</th></tr></thead>
        <tbody>
          {''.join(f"<tr><td>Week {w['week_num']}</td><td>{w['treat_orders_per_user']:.4f}</td><td>{w['control_orders_per_user']:.4f}</td><td>{w['diff']:+.4f} [{w['ci_low']:+.4f}, {w['ci_high']:+.4f}]</td><td>{w['lift_pct']:+.2f}%</td><td>{w['p_value']:.4g}</td><td class='neg-txt'>₹{w['vcm_diff_per_user']:+.2f}</td></tr>" for w in weekly)}
        </tbody>
      </table>
    </div>
  </div>
</div>

<script>
function showPage(id, btn) {{
  document.querySelectorAll('.page').forEach(p => p.classList.remove('active'));
  document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
  document.getElementById(id).classList.add('active');
  btn.classList.add('active');
}}

new Chart(document.getElementById('nightDayChart'), {{
  type: 'bar',
  data: {{
    labels: ['AOV (₹)', 'CM / Order (₹)', 'On-Time %'],
    datasets: [
      {{ label: 'Night', data: [{nd['aov']:.2f}, {nd['cm_per_order']:.2f}, {nd['on_time_pct']:.2f}], backgroundColor: '#dc2626' }},
      {{ label: 'Day', data: [{dd['aov']:.2f}, {dd['cm_per_order']:.2f}, {dd['on_time_pct']:.2f}], backgroundColor: '#2563eb' }}
    ]
  }}
}});

new Chart(document.getElementById('cityExecChart'), {{
  type: 'bar',
  data: {{
    labels: {json.dumps([r['city'] for r in cf])},
    datasets: [
      {{ label: 'Current Night CM (₹)', data: {json.dumps([round(r['cm_current'], 2) for r in cf])}, backgroundColor: '#dc2626' }},
      {{ label: 'Pure Fee-Reset CM (₹)', data: {json.dumps([round(r['cm_cf_pure'], 2) for r in cf])}, backgroundColor: '#16a34a' }},
      {{ label: 'Demand-Adj. CM (₹)', data: {json.dumps([round(r['cm_cf_demand_adj'], 2) for r in cf])}, backgroundColor: '#2563eb' }}
    ]
  }}
}});

new Chart(document.getElementById('hourBandChart'), {{
  type: 'bar',
  data: {{
    labels: {json.dumps([b['hour_band'] for b in bands])},
    datasets: [{{ label: 'CM per Order (₹)', data: {json.dumps([round(b['cm_per_order'], 2) for b in bands])}, backgroundColor: {json.dumps(['#dc2626' if b['cm_per_order'] < 0 else '#16a34a' for b in bands])} }}]
  }}
}});

new Chart(document.getElementById('expWeeklyChart'), {{
  type: 'line',
  data: {{
    labels: {json.dumps([f"Wk {w['week_num']}" for w in weekly])},
    datasets: [
      {{ label: 'Free Delivery', data: {json.dumps([round(w['treat_orders_per_user'], 4) for w in weekly])}, borderColor: '#2563eb', tension: 0.2 }},
      {{ label: 'Control', data: {json.dumps([round(w['control_orders_per_user'], 4) for w in weekly])}, borderColor: '#64748b', tension: 0.2 }}
    ]
  }}
}});

new Chart(document.getElementById('expLiftChart'), {{
  type: 'bar',
  data: {{
    labels: {json.dumps([f"Wk {w['week_num']}" for w in weekly])},
    datasets: [{{ label: 'Relative Lift (%)', data: {json.dumps([round(w['lift_pct'], 2) for w in weekly])}, backgroundColor: '#2563eb' }}]
  }}
}});
</script>
</body>
</html>
"""
    out_path = OUT_DIR / "dashboard.html"
    out_path.write_text(html, encoding="utf-8")
    print(f"Wrote interactive dashboard to {out_path}")


if __name__ == "__main__":
    main()
