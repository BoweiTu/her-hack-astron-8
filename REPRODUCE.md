# 复现指南

> 目标：任何人拿到这个目录，能在 30 分钟内跑出与 `evidence_run_report.json` 同量级的结果。

---

## 1. 环境要求

| 项 | 要求 | 本项目实测值 |
|---|---|---|
| 操作系统 | Windows 10/11 | Windows（PowerShell 5.1） |
| GPU | NVIDIA，≥ 8 GB 显存 | RTX 5060 Laptop，8151 MiB |
| 显卡驱动 | 支持 CUDA 12.x | 577.12 / CUDA 12.9 |
| Python | **3.12+**（f-string 内层同引号嵌套需 PEP 701） | 3.13.11 |
| Ollama | ≥ 0.40 | 0.40.18 |
| 模型 | `SparkLLM/Spark-X2.6-4B:q8_0`（4,375,021,824 B） | digest `2d3a7d5f159f…295050` |

**Python 依赖：无。** 仅用标准库（`urllib`、`json`、`re`、`hashlib`、`html`、`pathlib`）。

---

## 2. 准备模型

```powershell
# 安装 Ollama 后
& "$env:LOCALAPPDATA\Programs\Ollama\ollama.exe" pull SparkLLM/Spark-X2.6-4B:q8_0
& "$env:LOCALAPPDATA\Programs\Ollama\ollama.exe" list
```

预期输出：

```
NAME                           ID              SIZE      MODIFIED
SparkLLM/Spark-X2.6-4B:q8_0    2d3a7d5f159f    4.4 GB    ...
```

> 若 `ollama list` 为空但 blob 文件已存在：检查 `~/.ollama/models/manifests/registry.ollama.ai/SparkLLM/Spark-X2.6-4B/q8_0` 是否存在。

---

## 3. 运行

**方式 A（推荐）**

```powershell
powershell -ExecutionPolicy Bypass -NoProfile -File .\run_auditor.ps1
```

**方式 B（手动，等价）**

```powershell
$env:PYTHONUTF8='1'
$env:PYTHONIOENCODING='utf-8'
& "$env:LOCALAPPDATA\Programs\Ollama\ollama.exe" serve    # 另开一个窗口
python spark_legal_auditor.py
```

---

## 4. 预期输出

控制台（节选）：

```
▶ 正在处理: 样本1（真实公开法规）：《中华人民共和国反家庭暴力法》第四章节选
  [三列清单] 耗时 ~38-56s | prompt_tokens=714 | eval_tokens=~800 | 通过 7-8/8 | 抓错 0-1
▶ 正在处理: 样本2（离线隐私模拟）：人身安全保护令补正通知与案情自述（含5类4B诱捕陷阱）
  [三列清单] 耗时 ~25s | prompt_tokens=799 | eval_tokens=475 | 通过 3/5 | 抓错 2
  [12项量化指标] 耗时 ~34-40s | prompt_tokens=1178 | eval_tokens=679 | 证据齐备度: 4 / 5 | 通过 12/12 | 越权/幻觉拦截 0
```

产物：

```
evidence_outputs/evidence_run_report.json     # 完整证据
evidence_outputs/audit_workbench.html         # 交互式核对台
```

---

## 5. 结果可能有的波动（正常，不是 bug）

| 现象 | 原因 | 说明 |
|---|---|---|
| 样本1 通过数在 7/8 与 8/8 之间浮动 | `seed` 只固定采样，Ollama 的批处理与上下文排布仍影响 logits | 模型措辞有波动；**确定性校验层不受影响** |
| 单次耗时 38–122 秒 | 首次请求含模型冷启动（约 8 秒）；不同轮次生成 token 数不同 | 冷启动后第二轮通常更快 |
| 样本1 的 L7 偶发被判红 | 模型把责任方写成分列式（如"申请人或者被申请人"），校验器做**整串**匹配未命中 | 属**校验器假阳性**，非模型编造。原文确实包含这两个主体 |

> 已确认的**稳定**现象：样本2 的 L7/L8 必被拦截；`V3/V4 = UNKNOWN` 必现。

---

## 6. 故障排查

| 现象 | 原因 | 处理 |
|---|---|---|
| `RuntimeError: 无法连接本地 Ollama` | 服务未启动 | `ollama serve`，或开桌面版 Ollama |
| `UnicodeEncodeError: 'gbk' codec can't encode` | 控制台 GBK 编码 | 设 `PYTHONUTF8=1`，或用 `run_auditor.ps1` |
| `json.decoder.JSONDecodeError` | 模型输出为空（思考通道吃满 token） | 脚本已用 `"think": False` 关闭思考通道；若仍出现，调大 `num_predict` |
| `bind: Only one usage of each socket address` | 11434 已被桌面版占用 | 直接复用桌面版服务，或先退出桌面版 |
| 页面数字与终端不一致 | HTML 是上一次运行的产物 | 跑完脚本后按 `F5` 刷新页面 |
| 页面点击不亮黄框 | 点到了链接或折叠栏 | 点表格行的空白区域 |

---

## 7. 复现验证清单

- [ ] `ollama list` 中模型 digest 为 `2d3a7d5f159f…`
- [ ] 脚本退出码 0
- [ ] `evidence_outputs/` 下两个文件时间戳为本次运行
- [ ] JSON 中 `inference_options` 为 `temperature=0, seed=42, num_ctx=4096, num_predict=2048`
- [ ] 样本2 的 L7/L8 状态为 `FAIL`，且 `issues` 含"疑似编造责任方"
- [ ] `V3_FORENSIC_LIGHT` 与 `V4_FORENSIC_SEVERE` 的 `answer` 为 `UNKNOWN`
- [ ] HTML 中可点击行联动高亮，法条折叠栏含官方链接
