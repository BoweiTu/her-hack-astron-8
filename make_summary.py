#!/usr/bin/env python3
"""
从 evidence_outputs/evidence_run_report.json 生成一页式运行总结报告 run_summary.html。

用法：python make_summary.py
产物：evidence_outputs/run_summary.html（自包含，CSS 内联，断网可开，可直接打印成 PDF）

设计原则：
  1. 所有数字都从本次 JSON 实时读取，不写死——重跑后重新生成即可；
  2. 明确区分"本次结果"与"跨轮稳定性"，避免把单次结果说成确定结论；
  3. 拦截明细逐条列出，评委可复核原文。
"""

import html
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
JSON_PATH = BASE_DIR / "evidence_outputs" / "evidence_run_report.json"
OUT_PATH = BASE_DIR / "evidence_outputs" / "run_summary.html"

MODEL_DIGEST = "2d3a7d5f159f2c3ed7033dc8e49dc159ec336d9d24ce82b6cc2177c78a295050"
BLOCK_SIZE = 4375021943

# 跨轮观测记录（人工维护：每次正式运行后追加一行）
RUN_HISTORY = [
    ("2026-11-27 22:50", "8/8", "3/5", "YES", "94.0"),
    ("2026-11-27 23:19", "7/8", "3/5", "YES", "121.6"),
    ("2026-11-29 13:51", "7/8", "3/5", "YES", "44.8"),
    ("2026-11-29 14:18", "8/8", "3/5", "YES", "120.9"),
]

CSS = """
:root{--ink:#1f2937;--mute:#6b7280;--line:#e5e7eb;--bg:#f3f4f6;
--purple:#6d28d9;--purple-d:#3b0764;--ok:#059669;--warn:#dc2626;--amber:#92400e}
*{box-sizing:border-box}
body{margin:0;padding:24px;background:var(--bg);color:var(--ink);
font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif;
line-height:1.6;font-size:14px}
.wrap{max-width:1080px;margin:0 auto}
.banner{background:linear-gradient(135deg,var(--purple-d),var(--purple));color:#fff;
padding:22px 26px;border-radius:14px;margin-bottom:18px}
.banner h1{margin:0;font-size:21px;letter-spacing:.5px}
.banner .sub{font-size:12.5px;opacity:.92;margin-top:7px;font-family:Consolas,monospace}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px;margin-bottom:18px}
.kpi{background:#fff;border-radius:10px;padding:14px 16px;box-shadow:0 1px 4px rgba(0,0,0,.06)}
.kpi .k{font-size:11.5px;color:var(--mute);letter-spacing:.4px}
.kpi .v{font-size:25px;font-weight:700;margin-top:4px;font-family:Consolas,monospace}
.kpi.ok .v{color:var(--ok)} .kpi.warn .v{color:var(--warn)} .kpi.plain .v{color:var(--ink)}
.card{background:#fff;border-radius:12px;box-shadow:0 1px 6px rgba(0,0,0,.06);
margin-bottom:18px;overflow:hidden}
.card h2{margin:0;padding:15px 20px;font-size:15.5px;border-bottom:1px solid var(--line);
background:#fafafa}
.card .body{padding:16px 20px}
table{width:100%;border-collapse:collapse;font-size:13px}
th{text-align:left;padding:8px 10px;background:#f9fafb;border-bottom:2px solid var(--line);
font-size:12px;color:#374151}
td{padding:8px 10px;border-bottom:1px solid #f1f5f9;vertical-align:top}
code{font-family:Consolas,monospace;background:#f3f4f6;padding:1px 5px;border-radius:4px;font-size:12px}
.pill{display:inline-block;padding:2px 8px;border-radius:6px;font-size:11.5px;font-weight:700}
.p-yes{background:#d1fae5;color:#065f46}
.p-no{background:#e5e7eb;color:#374151}
.p-unk{background:#f3f4f6;color:#9ca3af}
.p-fail{background:#fee2e2;color:#991b1b}
.p-pass{background:#d1fae5;color:#065f46}
.hit{border-left:4px solid var(--warn);background:#fef2f2;border-radius:8px;
padding:12px 14px;margin-bottom:10px}
.hit .t{font-weight:700;margin-bottom:4px}
.hit .m{font-size:12.5px;color:#7f1d1d}
.note{border-left:4px solid #f59e0b;background:#fffbeb;color:var(--amber);
padding:12px 14px;border-radius:8px;font-size:13px}
.ok-note{border-left:4px solid var(--ok);background:#f0fdf4;color:#166534;
padding:12px 14px;border-radius:8px;font-size:13px}
.mut{color:var(--mute);font-size:12.5px}
.foot{color:var(--mute);font-size:12px;text-align:center;padding:14px 0 4px}
a{color:#2563eb;text-decoration:none}
@media print{body{background:#fff;padding:0}.card{box-shadow:none;border:1px solid #e5e7eb}}
"""


def esc(s):
    return html.escape(str(s))


def pill_for_yes_no(ans):
    cls = {"YES": "p-yes", "NO": "p-no", "UNKNOWN": "p-unk"}.get(ans, "p-unk")
    return '<span class="pill %s">%s</span>' % (cls, esc(ans))


def main():
    data = json.loads(JSON_PATH.read_text(encoding="utf-8"))
    results = data["results"]
    opts = data["inference_options"]

    s1 = results.get("sample_01_anti_dv_law", {})
    s2 = results.get("sample_02_protection_case", {})
    c1 = s1.get("checklist_audit", {})
    c2 = s2.get("checklist_audit", {})
    i2 = s2.get("indicator_audit") or {}

    total_blocked = len([x for x in s1.get("checklist_audit", {}).get("items", []) if x["status"] != "PASS"]) \
        + len([x for x in s2.get("checklist_audit", {}).get("items", []) if x["status"] != "PASS"]) \
        + len([x for x in i2.get("items", []) if x.get("status") != "PASS"])

    # ---------- 拦截明细 ----------
    hits = []
    for key, label in (("sample_01_anti_dv_law", "样本 1"), ("sample_02_protection_case", "样本 2")):
        r = results.get(key, {})
        for it in r.get("checklist_audit", {}).get("items", []):
            if it["status"] != "PASS":
                hits.append("""
<div class="hit">
  <div class="t">%s · <code>%s</code> %s</div>
  <div class="m">模型给出：责任方=<code>%s</code>｜时限=<code>%s</code></div>
  <div class="m">%s</div>
</div>""" % (esc(label), esc(it["source_line"]), esc(it["action"][:44]),
             esc(it["owner"]), esc(it["deadline"]),
             "<br>".join("⚠️ " + esc(x) for x in it["issues"])))
        for ind in (r.get("indicator_audit") or {}).get("items", []):
            if ind.get("status") != "PASS":
                hits.append("""
<div class="hit">
  <div class="t">%s · <code>%s</code> %s</div>
  <div class="m">%s</div>
</div>""" % (esc(label), esc(ind["id"]), esc(ind["label"]),
             "<br>".join("🚨 " + esc(x) for x in ind["issues"])))
    hits_html = "".join(hits) if hits else '<div class="ok-note">本次运行未产生任何拦截。</div>'

    # ---------- 12 项指标表 ----------
    ind_rows = []
    for ind in i2.get("items", []):
        law = ""
        if ind.get("triggered_statute"):
            law = '%s<br><span class="mut">%s</span>' % (
                esc(ind["law_title"]), esc(ind["penalty_range"]))
        src = "%s<br><span class=\"mut\">「%s」</span>" % (
            esc(ind["source_line"]) or "—", esc(ind["source_quote"]) or "（留白）")
        ind_rows.append("""<tr>
<td><code>%s</code></td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>""" % (
            esc(ind["id"]), esc(ind["label"]), pill_for_yes_no(ind["answer"]), src, law))
    ind_table = ("<table><thead><tr><th>指标</th><th>核对项</th>"
                 "<th>答案</th><th>原文出处</th>"
                 "<th>法条映射</th></tr></thead><tbody>%s</tbody></table>"
                 % "".join(ind_rows))

    # ---------- 跨轮历史 ----------
    hist_rows = "".join("""<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>"""
                        % (esc(a), pill_for_yes_no("YES" if b == "8/8" else "NO") + " " + esc(b),
                           esc(c), esc(d), esc(e))
                        for a, b, c, d, e in RUN_HISTORY)
    hist_rows += """<tr style="background:#f5f3ff;font-weight:700">
<td>%s（本次）</td><td>%s %s</td><td>%s</td><td>%s</td><td>%s</td></tr>""" % (
        esc(data.get("timestamp_local", "")),
        pill_for_yes_no("YES" if "%d/%d" % (c1.get("passed_items", 0), c1.get("total_items", 0)) == "8/8" else "NO"),
        esc("%d/%d" % (c1.get("passed_items", 0), c1.get("total_items", 0))),
        esc("%d/%d" % (c2.get("passed_items", 0), c2.get("total_items", 0))),
        esc(next((x["answer"] for x in i2.get("items", []) if x["id"] == "V2_AGGRAVATED_CIRC"), "-")),
        esc("%.1f" % (float(s1.get("total_elapsed_sec", 0)) + float(s2.get("total_elapsed_sec", 0)))))

    page = """<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="UTF-8">
<title>运行总结报告 ｜ HER Hack-Astron #8</title>
<style>%s</style></head><body><div class="wrap">

<div class="banner">
  <h1>HER Hack-Astron #8 ｜ 运行总结报告</h1>
  <div class="sub">运行时间（本机）：%s ｜ UTC %s</div>
  <div class="sub">模型：%s ｜ 参数：temperature=%s, seed=%s, num_ctx=%s, num_predict=%s</div>
  <div class="sub">模型 digest：%s ｜ 体积：%.1f GB ｜ 全程离线，未联网</div>
</div>

<div class="kpis">
  <div class="kpi %s"><div class="k">样本1 清单通过</div><div class="v">%d/%d</div></div>
  <div class="kpi %s"><div class="k">样本2 清单通过</div><div class="v">%d/%d</div></div>
  <div class="kpi ok"><div class="k">12 项指标核对</div><div class="v">%d/%d</div></div>
  <div class="kpi plain"><div class="k">法定证据齐备度</div><div class="v">%s</div></div>
  <div class="kpi %s"><div class="k">拦截条目</div><div class="v">%d</div></div>
</div>

<div class="card"><h2>一、本次运行拦截明细（确定性校验器判定）</h2>
<div class="body">%s
<p class="mut" style="margin-top:12px">说明：上述拦截均为<strong>原文逐字比对</strong>结果——模型给出的责任方在对应原文行中不存在。这是本方案防止 4B 模型"隐含主语补全"的核心机制。</p>
</div></div>

<div class="card"><h2>二、12 项法定量化指标核对表（模型仅答 YES / NO / UNKNOWN）</h2>
<div class="body">%s
<p class="mut" style="margin-top:12px">只有答 <strong>YES</strong> 且逐字引文核验通过的指标，才由代码静态映射法条；答 UNKNOWN 表示原文未记载，<strong>保持留白、不推断</strong>。</p>
</div></div>

<div class="card"><h2>三、跨轮运行记录与稳定性</h2>
<div class="body">
<table><thead><tr><th>运行时间</th><th>样本1 清单</th>
<th>样本2 清单</th><th>V2 加重情节</th><th>总耗时(s)</th></tr></thead>
<tbody>%s</tbody></table>
<div class="note" style="margin-top:14px">
<strong>必须如实说明的波动：</strong>在固定 temperature=0、seed=42 下，模型措辞仍存在波动，因此
样本1 的清单通过数会在 8/8 与 7/8 之间变化，<code>V2_AGGRAVATED_CIRC</code> 也出现过 YES→NO 的跳动
（原文"先后 3 次殴打"应属多次殴打加重情节，NO 属漏判）。<br>
<strong>但确定性校验层本身完全可复现</strong>——样本2 的 L7 / L8 主语补全拦截、以及 V3 / V4 的
UNKNOWN，在各轮中稳定出现。<br>
结论：本方案的可靠性来自<strong>规则层</strong>，不应对外宣称模型输出"完全确定性"。
</div>
</div></div>

<div class="card"><h2>四、产物与复现</h2>
<div class="body">
<table><thead><tr><th>文件</th><th>作用</th></tr></thead><tbody>
<tr><td><code>evidence_run_report.json</code></td><td>完整证据：模型指纹、推理参数、逐条结论、逐字引文、法条映射</td></tr>
<tr><td><code>audit_workbench.html</code></td><td>交互式核对台：点击清单行联动高亮原文对应行，红绿灯 + 法条折叠</td></tr>
<tr><td><code>run_summary.html</code></td><td>本页：一页式运行总结</td></tr>
<tr><td><code>spark_legal_auditor.py</code></td><td>主程序：双轨提取 + 确定性审计 + HTML 生成</td></tr>
<tr><td><code>run_auditor.ps1</code></td><td>一键运行：服务自检 / UTF-8 / 结果汇总</td></tr>
</tbody></table>
<p class="mut" style="margin-top:12px">复现命令：<code>powershell -ExecutionPolicy Bypass -NoProfile -File run_auditor.ps1</code>（无需任何参数）
→ 再运行 <code>python make_summary.py</code> 重新生成本页。</p>
</div></div>

<div class="card"><h2>五、边界声明</h2><div class="body">
<div class="note">本工具不构成法律意见，不预测司法量刑。所有结论均为"原文是否记载某事实"的客观核验；
处罚与量刑区间为法条原文的静态引用，供当事人在正式咨询律师前做材料准备与自查。</div>
</div></div>

<div class="foot">本页由 make_summary.py 依据 evidence_run_report.json 自动生成 · 数据未离开本机</div>
</div></body></html>""" % (
        CSS,
        esc(data.get("timestamp_local", "-")), esc(data.get("timestamp_utc", "-")),
        esc(data.get("model", "-")),
        opts.get("temperature"), opts.get("seed"), opts.get("num_ctx"), opts.get("num_predict"),
        MODEL_DIGEST, BLOCK_SIZE / (1024 ** 3),
        "ok" if c1.get("failed_items", 1) == 0 else "warn", c1.get("passed_items", 0), c1.get("total_items", 0),
        "ok" if c2.get("failed_items", 1) == 0 else "warn", c2.get("passed_items", 0), c2.get("total_items", 0),
        i2.get("passed", 0), i2.get("total", 0),
        esc(i2.get("evidence_score", "-")),
        "warn" if total_blocked else "ok", total_blocked,
        hits_html, ind_table, hist_rows,
    )

    OUT_PATH.write_text(page, encoding="utf-8")
    print("已生成: %s" % OUT_PATH)
    print("  运行时间 : %s" % data.get("timestamp_local"))
    print("  样本1    : %d/%d" % (c1.get("passed_items", 0), c1.get("total_items", 0)))
    print("  样本2    : %d/%d（抓错 %d）" % (c2.get("passed_items", 0), c2.get("total_items", 0), c2.get("failed_items", 0)))
    print("  指标     : %d/%d，证据 %s" % (i2.get("passed", 0), i2.get("total", 0), i2.get("evidence_score", "-")))
    print("  拦截合计 : %d" % total_blocked)


if __name__ == "__main__":
    main()
