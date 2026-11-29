# HER Hack-Astron #8 ｜ EvidenceFirst · 维权材料核对台

> ⚠️ 命名说明：脚本控制台会打印历史名称「2026 法条零幻觉核对流程」。这里的"零"**仅指法条文本不经过模型生成**（法条零编造），不代表模型输出零错误——模型的跨运行波动见下方实测表。
> 
> 本地离线运行的维权材料结构化核对系统。在 RTX 5060 8 GB 上跑 4B 模型（Spark-X2.6-4B Q8_0，4.4 GB），把家暴维权文书拆成"要做的事 / 责任方 / 时限"三列可执行清单，并对 12 项法定红线指标做客观核验。**模型只回答"原文有没有写这件事"，法律后果由确定性代码静态映射到现行法条。**

---

## 为什么必须本地

家暴维权材料包含伤情描述、报警回执、法院补正通知书——最高敏感度的个人隐私，**不能上传任何公有云模型**。本方案全程离线：模型、技能、法条表、HTML 工作台都在本机磁盘，断网可完整复现。

## 为什么 4B 够用：神经符号双层

| 层 | 职责 | 边界 |
|---|---|---|
| **模型层**（`Spark-X2.6-4B:q8_0`） | 只做受控事实抽取：对照带行号原文，输出结构化动作与 `YES/NO/UNKNOWN` 指标，强制绑定 `source_line` + 逐字 `source_quote` | **禁止**任何法律定性、罪名判断、量刑预测 |
| **规则层**（Python 确定性引擎） | 逐字比对引文、拦截主语补全/历史日期误用/无鉴定推断轻伤；仅当 `YES` 且校验通过才映射法条 | 法条文本**不经过模型生成** |

---

## 快速开始

前置：Windows + Python 3.12+ + [Ollama](https://ollama.com/download/windows) + 已拉取模型

```powershell
# 1. 启动服务（或直接开桌面版 Ollama）
& "$env:LOCALAPPDATA\Programs\Ollama\ollama.exe" serve

# 2. 确认模型存在
& "$env:LOCALAPPDATA\Programs\Ollama\ollama.exe" list
#   应有：SparkLLM/Spark-X2.6-4B:q8_0    2d3a7d5f159f    4.4 GB

# 3. 一键运行（自动检查服务、设置 UTF-8、跑完汇总）
powershell -ExecutionPolicy Bypass -NoProfile -File .\run_auditor.ps1
```

跑完打开 `evidence_outputs/audit_workbench.html` 查看交互式核对台。

> 直接跑 `python spark_legal_auditor.py` 也可以，但 Windows 控制台默认 GBK 会让中文报 `UnicodeEncodeError`，需先设
> `$env:PYTHONUTF8='1'; $env:PYTHONIOENCODING='utf-8'`。`run_auditor.ps1` 已内置这一步。

---

## 目录结构

```
her-hack-astron-8/
├── spark_legal_auditor.py          # 主程序：双轨提取 + 确定性审计 + HTML 生成
├── run_auditor.ps1                 # 一键运行入口（服务自检 / UTF-8 / 结果汇总）
├── make_summary.py                 # 从 JSON 生成 run_summary.html 总结报告
├── qa_verify_workbench.mjs         # 核对台页面的自动化校验脚本
├── acceptance_criteria.json        # 运行前冻结的 9 条验收预测（预注册）
├── check_acceptance.py             # 逐条比对预测与实际结果
├── FREEZE.sha256                   # 冻结哈希清单
├── AI_DISCLOSURE.md                # 贡献者与 AI 使用披露（中英）
├── HF_DISCUSSION.md                # HF 投稿正文（按官方模板）
├── demo_evidence.ps1               # 4 秒证据屏（技能+模型+参数一屏）
├── datasets/                       # 两个测试样本（带行号）
│   ├── sample_01_anti_dv_law.txt   #   真实公开法条（反家暴法第四章）
│   └── sample_02_protection_case.txt # 脱敏模拟案情（含 5 类诱捕陷阱）
├── evidence_outputs/               # 运行产物
│   ├── evidence_run_report.json    #   完整证据（参数、逐条结论、法条映射）
│   ├── audit_workbench.html        #   交互式核对台（点击联动高亮）
│   ├── run_summary.html            #   一页式运行总结报告（可打印 PDF）
│   └── acceptance_report.json      #   9 条预注册验收项的比对结果
├── SUBMISSION_INTRO.md             # 提交材料开头介绍
├── REPRODUCE.md                    # 复现步骤与预期输出
├── STATUTES.md                     # 法条来源与核验状态
├── DEMO_SCRIPT.md                  # 演示视频分镜脚本
├── CHECKLIST.md                    # 提交清单
└── .gitignore
```

---

## 实测结果

| 轮次 | 时间（UTC） | 样本1 | 样本2 清单 | 样本2 指标 | 总耗时 |
|---|---|---|---|---|---|
| #1 | 2026-11-27 14:50 | 8/8 | 3/5，拦截 2 | 12/12，证据 4/5 | 94.0 s |
| #2 | 2026-11-27 15:19 | 7/8，拦截 1 | 3/5，拦截 2 | 12/12，证据 4/5 | 121.6 s |

**稳定复现的三个证据点**：
- 样本 2 的 L7 / L8 主语补全被拦截（模型给无主语原句填了"申请人"）
- `V3_FORENSIC_LIGHT = UNKNOWN`（原文仅有"缝 5 针、尚未鉴定"，成功防住越权推断）
- 12 项指标全部核对通过，证据齐备度 4/5

> ⚠️ **如实声明**：`temperature=0` + `seed=42` 固定采样参数，但**不保证跨运行输出逐字一致**（实测两轮样本1 分别为 8/8 与 7/8）；**确定性校验层本身完全可复现**。请勿宣称"完全确定性输出"。

---

## 边界声明

本工具不构成法律意见，不预测司法量刑。所有结论均为"原文是否记载某事实"的客观核验；处罚与量刑区间为法条原文的静态引用，供当事人在正式咨询律师前做材料准备与证据自查。
