# HF Discussion 投稿正文（英文在前，中文在后）

> **使用方法**
> 1. 标题粘这个（英文优先）：
>    `[HER Hack-Astron #8] [Spark × SkillHub] EvidenceFirst — Verifiable Legal Checklist Auditor for Domestic-Violence Filings`
> 2. 正文从下面「English submission」开始整段复制，到中文部分结尾。
> 3. 还剩 2 项信息待补，共 5 处：Hugging Face 主页（第 216、330 行，以及 `AI_DISCLOSURE.md` 第 15 行）、演示视频链接（第 95、286 行）。

---

# English submission

## Project and track

**Project name**: EvidenceFirst — Verifiable Legal Checklist Auditor
**Track**: Documents and extraction (plus open track: legal-aid material preparation for domestic-violence survivors)
**One line**: A local Spark-X2.6-4B is restricted to answering only "does the source actually say this?", with every conclusion pinned to a line number and a verbatim quote. No legal consequence is ever produced by the model — statutes and penalty ranges are mapped by deterministic Python code.

## User and task

**Who uses the result**: A person preparing a personal safety protection order (人身安全保护令) who cannot afford a lawyer to read every line, typically assisted by a grassroots women's federation station or a legal-aid volunteer.

**Their current process and its problem**: Under acute stress, the applicant must read a court correction notice, police receipts and outpatient records, and decide which evidence is still missing and which deadline is approaching. A 4B on-device model can help extract, but letting it reason legally guarantees fabrication — for example turning "5 stitches in the ER" into a "minor injury" (轻伤) and wrongly triggering a criminal path.

**Sample inputs (both included in the package)**

| Sample | Content | Purpose |
|---|---|---|
| Sample 1 | Chapter IV (Arts. 23–32) of the Anti-Domestic Violence Law, 9 numbered lines of public statute text | Verify extraction stability on real statutory text |
| Sample 2 | Synthetic, de-identified "protection-order correction notice + applicant narrative", 12 numbered lines | Embed five traps: stitches without forensic appraisal, subject-less actions, a historical mediation date, a negative hint, and an urgency judgement |

**Acceptance criteria, frozen before the run (not written afterwards)**

Before the test run, nine falsifiable predictions were written to `acceptance_criteria.json` and frozen with SHA-256 (`FREEZE.sha256`) at **2026-11-29 17:26:26 (+08:00)**. The test run happened at **17:28:17**. The predictions include:

- P1 / P2: lines L7 and L8 of Sample 2 must be flagged `FAIL` with reason "suspected fabricated owner"
- P3 / P4: `V3_FORENSIC_LIGHT` and `V4_FORENSIC_SEVERE` must be `UNKNOWN` (no forensic appraisal in the source)
- P5: zero quote-verification failures across all 12 indicators
- P6: evidence coverage must be `4 / 5`
- **P7: Sample 1 pass count is allowed to fall anywhere in 7–8** (model variability declared in advance; no promise of 8/8)
- **P8: `V2_AGGRAVATED_CIRC` is allowed to be YES or NO** (a missed aggravating factor is declared in advance)
- P9: one full run must finish in under 180 s

**Result: 9 / 9 predictions matched** (`evidence_outputs/acceptance_report.json`). The three frozen files' hashes were re-checked after the run and were unchanged.

## SkillHub skill and Spark-X2.6-4B

### Skill

| Field | Value |
|---|---|
| Skill | `global/govdoc-legal-review` |
| Detail page | https://skill.xfyun.cn/space/global/govdoc-legal-review |
| Source / version | SkillHub platform skill, `v20260830.211025`, `versionId 29783` |
| Fingerprint | `sha256:a2159026da395039c83be591e9b10b7c9f9fc7405fa7b532bf41d02259d0122a` |
| Installed with | official CLI `@astron-team/skillhub` **0.3.1**, `skillhub install global/govdoc-legal-review --agent dsh --scope project`, files unmodified |
| Local path | `D:\deepseek\.dsh\skills\govdoc-legal-review\SKILL.md` (49.6 KB) |

**What the skill contributed**: its "layer 2" review workflow and its eight core risk modules supplied the review dimensions. The selection of the 12 indicators used here (authority basis, conflict with superior law, statutory procedure, fair competition, balance of rights and obligations, terminology) and its mandatory constraints such as "re-scan self-introduced wording" and "full scan for vague expressions" come from that skill's structure.

**What this project deliberately did not do**: it did not let the 4B model execute the skill's review freely — at 4B, that produces invented statutes. The skill was used at **design time** to fix the review dimensions; at **run time** the verification is performed by purpose-built deterministic code.

### Agent host

DeepSeek Harness (DSH). Skill installation, code execution and artifact verification were all performed inside its workspace.

### Model

| Field | Value |
|---|---|
| Model | `XHToken/Spark-X2.6-4B`, Apache-2.0 |
| Pull | official Ollama registry: `ollama pull SparkLLM/Spark-X2.6-4B:q8_0` |
| Tag / quantisation | `q8_0` (Q8_0). The default tag is BF16 at ~7.66 GiB, which does not fit in 8 GB VRAM |
| Model digest | `2d3a7d5f159f2c3ed7033dc8e49dc159ec336d9d24ce82b6cc2177c78a295050` |
| GGUF blob digest | `145c2aa606820663f26ad530b8fc141ed885e2e9ca29f9be7c3bfe8931d58b81` (4,375,021,824 B, byte-identical to the registry manifest) |
| Specs | `spark2_5` architecture, 4.1B params, context 1,048,576, embedding 2560 |
| Runtime | Ollama **0.40.18** (runner: llama.cpp, CUDA 12) |

**The single step Spark performs**: given numbered source lines, return two structured JSON objects —
1. a three-column actionable checklist (`action` / `owner` / `deadline`), each item carrying `source_line` and a verbatim `source_quote`;
2. `YES / NO / UNKNOWN` for 12 objective indicators, each `YES` carrying a verbatim quote.

**What Spark never does**: no legal characterisation, no charge determination, no sentencing estimate, no penalty conclusion.

### Other models / tools

| Component | Role |
|---|---|
| Deterministic audit engine (Python 3.13, no third-party deps) | Verbatim quote matching, blocking fabricated owners and misused historical dates, static statute mapping |
| Static statute registry | Statute text and penalty ranges from current public law; **never generated by the model** |
| AI coding assistant | See "Contributors and disclosure" |

## Demo

**Video**: `[paste your video link — Bilibili / YouTube unlisted recommended]` (2 minutes)
**Interactive workbench**: `evidence_outputs/audit_workbench.html` (fully self-contained, opens offline)

**End-to-end path**

```
12 numbered source lines
  → Spark returns JSON (checklist + indicators, with line numbers and verbatim quotes)
  → deterministic verifier matches quotes character by character (mismatch = FAIL, marked red)
  → static statute mapping (only for verified YES)
  → interactive workbench (clicking a row highlights the exact source line)
  → human review (the applicant or a volunteer confirms before anything is used)
```

**Five frames to show**

1. Terminal evidence screen: skill version, model digest, `temperature=0 / seed=42` — the local timestamp on screen matches the OS clock
2. Live run scrolling item-by-item `PASS` / `FAIL` (labelled 4× speed)
3. Workbench, Sample 2: click L7 → the source line highlights on the left and the right shows "suspected fabricated owner: L7 does not state 申请人"
4. Indicator area: expand V2's statute panel (official text + official URL)
5. `V3_FORENSIC_LIGHT = UNKNOWN` card left blank (the anti-overreach evidence)

**Actual input → raw Spark output → final artifact → human review**

| Stage | Detail |
|---|---|
| Actual input | `datasets/sample_02_protection_case.txt`, 12 numbered lines, synthetic and de-identified |
| Raw Spark output | Stored unmodified in `evidence_run_report.json` under `raw_checklist_output` and `raw_indicator_output` |
| Final artifacts | `audit_workbench.html`, `run_summary.html`, `evidence_run_report.json` |
| Human review | Every FAIL was checked by hand: L7 and L8 genuinely have no subject in the source, so the owner the model supplied is not in the sentence |

## Reproduction

**Hardware and OS**

| Field | Value |
|---|---|
| GPU | NVIDIA GeForce RTX 5060 Laptop, 8151 MiB VRAM |
| Driver / CUDA | 577.12 / 12.9 |
| CPU / RAM | Intel Ultra 7 255H / 31.6 GiB |
| OS / Python | Windows + Windows PowerShell 5.1 / Python 3.13.11 |

**Install and run**

```powershell
# 1. pull the model from the official registry
ollama pull SparkLLM/Spark-X2.6-4B:q8_0

# 2. install the skill with the official CLI
npm install -g @astron-team/skillhub
skillhub login
skillhub install global/govdoc-legal-review --agent dsh --scope project

# 3. one command, no arguments
powershell -ExecutionPolicy Bypass -NoProfile -File .\run_auditor.ps1

# 4. regenerate the one-page summary (optional)
python make_summary.py

# 5. check against the criteria frozen before the run
python check_acceptance.py
```

**Inference settings (hard-coded, each verifiable)**

| Parameter | Value |
|---|---|
| `temperature` | 0 |
| `seed` | 42 |
| `num_ctx` | 4096 |
| `num_predict` | 2048 |
| `think` | **false** — critical: this is a thinking model, and with thinking enabled the reasoning consumes the whole `num_predict` budget leaving `content` empty |
| `format` | `json` (Ollama structured output) |

**Key prompts**: both system prompts are stored in full in `spark_legal_auditor.py` as `CHECKLIST_SYSTEM_PROMPT` and `INDICATOR_SYSTEM_PROMPT`. Their core rules: extract actions only, never fabricate an owner, never fabricate a deadline, quotes must be character-exact, emit JSON only.

**Code**: `spark_legal_auditor.py` (~44 KB, standard library only), `run_auditor.ps1`, `make_summary.py`, `check_acceptance.py` — all included.

## Results and limitations

**Sample size and measurement**

- Samples: **2** (one public statute excerpt, one synthetic de-identified case)
- Extracted items: 8 checklist rows in Sample 1, 5 in Sample 2 → **13 items** total
- Indicators: **12** (5 violence/injury red lines, 2 procedural deadlines, 5 statutory evidence-completeness items)
- Measurement: deterministic character-by-character comparison, no human scoring; every run writes its full artifacts so any row can be re-checked

**Repeated runs (same model, same settings)**

| Run time (+08) | Sample 1 checklist | Sample 2 checklist | V2 aggravating | Wall time |
|---|---|---|---|---|
| 11-27 22:50 | 8/8 | 3/5 (2 flagged) | YES | 94.0 s |
| 11-27 23:19 | 7/8 | 3/5 (2 flagged) | YES | 121.6 s |
| 11-29 13:51 | 7/8 | 3/5 (2 flagged) | — | 44.8 s |
| 11-29 14:18 | 8/8 | 3/5 (2 flagged) | YES | 120.9 s |
| 11-29 17:16 | 8/8 | 3/5 (2 flagged) | **NO** (missed) | — |
| **11-29 17:28 (pre-registered check)** | **7/8** | **3/5 (2 flagged)** | **YES** | **101.3 s** |

**What is stable and what is not** — the most important conclusion of this project

- **Stable**: the L7 / L8 fabricated-owner blocks in Sample 2 (6 out of 6 runs) and `V3` / `V4` = `UNKNOWN` (6 out of 6 runs).
- **Not stable**: the Sample 1 pass count oscillates between 7/8 and 8/8; `V2_AGGRAVATED_CIRC` was once answered NO although the source says "assaulted three times", which is a genuine miss of an aggravating factor.
- **Conclusion**: `temperature=0` + `seed=42` fixes the sampling parameters but does **not** guarantee byte-identical output across runs. **What is deterministic is the verification layer, not the model.** The project therefore puts its reliability in the rule layer, and the pre-registered criteria already declare the permitted variance (P7 / P8).

**Failures and improvements**

1. **Thinking budget starved the answer**: the first run returned `content` of length 0 with `done_reason=length`, all output inside `message.thinking`. Fix: send `"think": false`; wall time dropped from 98 s to 37.8 s and valid JSON came back directly.
2. **Verifier false positive**: L7 of Sample 1 is occasionally flagged because the model wrote a distributed owner ("申请人或者被申请人") while the verifier matches the whole string; the source does contain both subjects separately. This is a **conservative false positive, not fabrication**, and the strict behaviour was deliberately kept (prefer a false alarm to a missed completion). It is documented rather than hidden.
3. **Model miss**: the run where `V2` answered NO is a real error and was kept in the history table instead of being removed.

**Still requires human review**

- Every legal conclusion (whether a minor or severe injury applies, whether protection-order conditions are met) must be decided by a qualified lawyer or legal-aid body
- Injury classification can only come from a forensic appraisal body; when the source says "not yet appraised", the tool leaves the field blank
- Sample 2 is synthetic and does not represent any real case

**Scope**: the tool covers personal safety protection orders and injury-related material only. It does not cover property division, custody, or divorce damages, and it is not legal advice.

## Contributors and disclosure

**Human contributor**: `屠博为（BoweiTu）`
GitHub: `https://github.com/BoweiTu` · Hugging Face: `[your HF profile]`
Individual entry. Contribution: chose the topic and user scenario, set the boundary that the model must never make legal judgments, provided and de-identified the test samples, executed every local run, recorded the demo video, and decided the submission content.

**How AI assisted**: an AI coding assistant helped implement and debug the code (dual-track extraction, verification rules, and locating three runtime defects), retrieved and char-by-char checked statutory texts, generated the HTML reports, and drafted the documentation. All Spark-X2.6-4B inference was executed by the human entrant on local hardware. The AI tool is **not** listed as a human contributor.

**Data, dependencies and permissions**

- Sample 1: Chapter IV of the Anti-Domestic Violence Law, public statute text
- Sample 2: synthetic, de-identified, no real personal information
- Model: XHToken/Spark-X2.6-4B (Apache-2.0)
- Skill: SkillHub `global/govdoc-legal-review` v20260830.211025 (versionId 29783)
- CLI: @astron-team/skillhub 0.3.1 (Apache-2.0)
- Statutes: current public law, each with an official source URL in `STATUTES.md`

**Privacy**: the video, screenshots and logs contain no real names, phone numbers, e-mail addresses, WeChat IDs or access tokens.

---

# 中文版

## 作品名称与方向

**作品名称**：EvidenceFirst · 维权材料核对台（Evidence-First Legal Checklist Auditor）
**参赛方向**：文档与信息提取 + 自选任务（家暴受害者法律援助材料准备）
**一句话**：本地 Spark-X2.6-4B 只回答"原文有没有写这件事"，每条结论必须钉在行号与逐字原句上；任何法律后果都不由模型产生，而由确定性 Python 代码静态映射法条。

## 用户与任务

**谁会使用结果**：正在准备人身安全保护令申请、请不起律师逐字审阅的当事人，通常由基层妇联维权站或法律援助志愿者协助。

**原来的做法与问题**：当事人在高压状态下要自行阅读补正通知书、报警回执、门诊病历，判断"还缺哪些证据""哪个期限快到"。4B 端侧模型可以辅助抽取，但直接让它做法律判断必然编造——例如把"急诊缝合 5 针"推断成"轻伤"，错误触发刑事路径。

**样本输入（均随包提供）**

| 样本 | 内容 | 用途 |
|---|---|---|
| 样本 1 | 《反家庭暴力法》第四章（第二十三至三十二条），9 行带行号公开法条 | 验证真实法条上的抽取稳定性 |
| 样本 2 | 虚构脱敏的"保护令补正通知书 + 案情自述"，12 行带行号 | 埋入五类陷阱：缝针未鉴定、无主语动作、历史调解日期、否定提示、紧迫性判断 |

**验收标准（运行前冻结，非事后总结）**

测试运行之前，把 9 条可证伪预测写入 `acceptance_criteria.json` 并用 SHA-256 冻结（`FREEZE.sha256`），冻结时间 **2026-11-29 17:26:26 (+08:00)**，测试运行发生在 **17:28:17**。预测包括：

- P1 / P2：样本 2 的 L7、L8 必须判 `FAIL`，原因含"疑似编造责任方"
- P3 / P4：`V3_FORENSIC_LIGHT`、`V4_FORENSIC_SEVERE` 必须为 `UNKNOWN`
- P5：12 项指标引文核对零失败
- P6：法定证据齐备度必须为 `4 / 5`
- **P7：样本 1 通过数允许落在 7–8 之间**（事前声明模型波动，不承诺 8/8）
- **P8：`V2_AGGRAVATED_CIRC` 允许为 YES 或 NO**（事前声明曾漏判加重情节）
- P9：单次完整运行低于 180 秒

**结果：9 / 9 全中**（`evidence_outputs/acceptance_report.json`）。运行后复核三个冻结文件哈希，均未改动。

## 技能与模型

| 项 | 内容 |
|---|---|
| 技能 | `global/govdoc-legal-review`，`v20260830.211025`，`versionId 29783` |
| 安装 | 官方 CLI `@astron-team/skillhub` 0.3.1，`--agent dsh --scope project`，未修改文件 |
| 技能作用 | 其"第二层工作流程"与"八大核心风险"提供了 12 项指标的选取维度与强制约束；技能用于**设计期**，运行期核对由自研确定性代码执行 |
| Agent 宿主 | DeepSeek Harness（DSH） |
| 模型 | `XHToken/Spark-X2.6-4B`，Apache-2.0，Ollama tag `q8_0` |
| 模型 digest | `2d3a7d5f159f2c3ed7033dc8e49dc159ec336d9d24ce82b6cc2177c78a295050` |
| 运行时 | Ollama 0.40.18（llama.cpp + CUDA 12） |

**Spark 执行的唯一步骤**：按带行号原文输出三列清单（动作/责任方/时限，每条带行号与逐字原句）与 12 项指标的 `YES/NO/UNKNOWN`（每个 YES 带逐字举证）。
**Spark 不做的事**：法律定性、罪名判断、量刑预测、处罚结论。

## Demo

**视频**：`[粘贴视频链接]`（2 分钟）　**交互产物**：`audit_workbench.html`（自包含，断网可开）

```
12 行带行号原文 → Spark 返回 JSON → 确定性校验器逐字比对（不符即标红）
→ 静态法条映射（仅对通过核验的 YES）→ 交互式核对台（点击联动高亮）
→ 人工复核（当事人或志愿者确认后方可使用）
```

五张关键截图：① 终端证据屏（技能版本 + digest + temperature=0/seed=42 + 本机时间）② 现场运行 PASS/FAIL 滚动（标注 4× 加速）③ L7 点击后左侧黄框 + 右侧红框 ④ V2 法条折叠展开 ⑤ V3 = UNKNOWN 留白卡片。

**原始输出未修饰**：完整 JSON 原文保存在 `evidence_run_report.json` 的 `raw_checklist_output` / `raw_indicator_output` 字段。

## 复现

| 项 | 值 |
|---|---|
| 硬件 | RTX 5060 Laptop 8151 MiB，驱动 577.12 / CUDA 12.9，Ultra 7 255H / 31.6 GiB |
| 系统 | Windows + PowerShell 5.1，Python 3.13.11 |
| 参数 | temperature 0、seed 42、num_ctx 4096、num_predict 2048、**think=false**、format=json |

```powershell
ollama pull SparkLLM/Spark-X2.6-4B:q8_0
npm install -g @astron-team/skillhub
skillhub login
skillhub install global/govdoc-legal-review --agent dsh --scope project
powershell -ExecutionPolicy Bypass -NoProfile -File .\run_auditor.ps1
python check_acceptance.py
```

## 效果与局限

- 样本 2 行、13 条清单、12 项指标——**样本量极小**，不构成准确率结论
- **稳定**：样本 2 的 L7/L8 拦截、`V3`/`V4` 的 `UNKNOWN`，6 次运行 6 次命中
- **不稳定**：样本 1 通过数在 7/8 与 8/8 之间波动；`V2` 出现过 YES→NO 漏判
- **结论**：确定性的是校验层，不是模型；可靠性建立在规则层

三类失败与改进：① 思考通道吃满 token 导致正文为空 → 加 `"think": false`，98s→37.8s；② 校验器假阳性（分列式责任方整串匹配未命中）→ 属保守误报，已如实记录并保留策略；③ 模型漏判加重情节 → 保留在历史表中，未删除。

仍需人工复核：一切法律结论须由执业律师或法律援助机构判断；伤情分类只能来自司法鉴定机构；样本 2 为虚构，不代表真实个案。

**边界**：仅覆盖人身安全保护令与伤情类材料，不覆盖财产分割、抚养权、离婚损害赔偿；不构成法律意见。

## 贡献者与披露

**人类贡献者**：`屠博为（BoweiTu）`　GitHub：`https://github.com/BoweiTu`　Hugging Face：`[HF 主页]`
个人参赛。贡献：选定选题与用户场景、设定"模型不得做法律判断"的边界、提供并脱敏样本、执行全部本地运行、录制演示视频、决定提交内容。

**AI 辅助**：AI 编程助手参与代码实现与调试、法条抓取与逐字核对、HTML 报告生成与文档起草。所有模型推理均由人类参赛者在本机执行。AI 工具**不作为人类贡献者登记**。

**数据与授权**：样本 1 为公开法条；样本 2 为虚构脱敏；模型 Apache-2.0；技能 v20260830.211025；CLI 0.3.1（Apache-2.0）；法条均标注官方来源 URL。视频、截图与日志不含真实姓名、手机号、邮箱、微信或访问令牌。
