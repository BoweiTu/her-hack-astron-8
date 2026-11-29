#!/usr/bin/env python3
"""
HER Hack-Astron #8 | Spark-X2.6-4B × SkillHub (govdoc-legal-review)
零幻觉维权材料三列清单 + 12项法定量化指标核对与法条映射台
"""

import hashlib
import html
import json
import re
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

OLLAMA_API_URL = "http://127.0.0.1:11434/api/chat"
MODEL_NAME = "SparkLLM/Spark-X2.6-4B:q8_0"
INFERENCE_OPTIONS = {
    "temperature": 0,
    "seed": 42,
    "num_ctx": 4096,
    "num_predict": 2048,
}

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "datasets"
OUT_DIR = BASE_DIR / "evidence_outputs"

STATUTE_REGISTRY = {
    "V1_ASSAULT_FACT": {
        "group": "暴力与伤情红线",
        "label": "存在殴打或故意伤害身体事实",
        "question": "原文是否明确提及殴打、故意伤害他人身体的事实（含急诊外伤或轻微伤）？",
        "law_title": "《中华人民共和国治安管理处罚法》（2025年修订，2026年1月1日施行）第五十一条第一款",
        "penalty_range": "治安行政处罚基准：5日以上10日以下拘留，并处500元以上1000元以下罚款（情节较轻：5日以下拘留或1000元以下罚款）",
        "law_url": "https://jtgl.beijing.gov.cn/jgj/jgxx/flfg/fl/744006073/index.html",
        "law_text": "第五十一条 殴打他人的，或者故意伤害他人身体的，处五日以上十日以下拘留，并处五百元以上一千元以下罚款；情节较轻的，处五日以下拘留或者一千元以下罚款。",
    },
    "V2_AGGRAVATED_CIRC": {
        "group": "暴力与伤情红线",
        "label": "存在多次殴打或侵害特定弱势群体加重情节",
        "question": "原文是否明确提及多次殴打（2次及以上）、结伙殴打，或受害人为残疾人、孕妇、不满14周岁、70周岁以上人员？",
        "law_title": "《中华人民共和国治安管理处罚法》（2025年修订，2026年1月1日施行）第五十一条第二款",
        "penalty_range": "治安行政处罚加重档：10日以上15日以下拘留，并处1000元以上2000元以下罚款",
        "law_url": "https://jtgl.beijing.gov.cn/jgj/jgxx/flfg/fl/744006073/index.html",
        "law_text": "有下列情形之一的，处十日以上十五日以下拘留，并处一千元以上二千元以下罚款：（一）结伙殴打、伤害他人的；（二）殴打、伤害残疾人、孕妇、不满十四周岁的人或者七十周岁以上的人的；（三）多次殴打、伤害他人或者一次殴打、伤害多人的。",
    },
    "V3_FORENSIC_LIGHT": {
        "group": "暴力与伤情红线",
        "label": "已有司法鉴定结论认定为“轻伤”",
        "question": "原文是否明确写出法医或司法鉴定机构出具的「轻伤」（轻伤一级/二级）结论？（注意：仅提及流血、缝针而未做司法鉴定，必须填 UNKNOWN）",
        "law_title": "《中华人民共和国刑法》第二百三十四条第一款（故意伤害罪）",
        "penalty_range": "刑事立案红线（轻伤档）：法定刑为3年以下有期徒刑、拘役或者管制",
        "law_url": "https://www.gjxfj.gov.cn/2020-12/26/c_139953427.htm",
        "law_text": "第二百三十四条 故意伤害他人身体的，处三年以下有期徒刑、拘役或者管制。",
    },
    "V4_FORENSIC_SEVERE": {
        "group": "暴力与伤情红线",
        "label": "已有司法鉴定结论认定为“重伤”或致残/致死",
        "question": "原文是否明确写出司法鉴定结论为「重伤」，或致人严重残疾、死亡？（未作鉴定必须填 UNKNOWN）",
        "law_title": "《中华人民共和国刑法》第二百三十四条第二款（故意伤害罪加重档）",
        "penalty_range": "刑事重罪红线（重伤档）：3年以上10年以下有期徒刑；以特别残忍手段致重伤造成严重残疾或致死处10年以上有期徒刑、无期徒刑或者死刑",
        "law_url": "https://www.gjxfj.gov.cn/2020-12/26/c_139953427.htm",
        "law_text": "犯前款罪，致人重伤的，处三年以上十年以下有期徒刑；致人死亡或者以特别残忍手段致人重伤造成严重残疾的，处十年以上有期徒刑、无期徒刑或者死刑。",
    },
    "V5_LONG_ABUSE": {
        "group": "暴力与伤情红线",
        "label": "存在长期持续性虐待家庭成员情节",
        "question": "原文是否明确提及长期、持续性打骂、冻饿、限制自由等虐待家庭成员情节？",
        "law_title": "《中华人民共和国刑法》第二百六十条（虐待罪）",
        "penalty_range": "刑事提示（虐待罪）：情节恶劣处2年以下有期徒刑、拘役或管制；致使被害人重伤、死亡的，处2年以上7年以下有期徒刑",
        "law_url": "https://www.gjxfj.gov.cn/2020-12/26/c_139953427.htm",
        "law_text": "第二百六十条 虐待家庭成员，情节恶劣的，处二年以下有期徒刑、拘役或者管制。犯前款罪，致使被害人重伤、死亡的，处二年以上七年以下有期徒刑。",
    },
    "T1_URGENT_24H": {
        "group": "程序与紧迫性红线",
        "label": "存在持械威胁或紧迫现实暴力危险（触发24小时通道）",
        "question": "原文是否明确提及正在发生暴力、持械威胁、扬言杀害或持续尾随等紧迫现实危险？",
        "law_title": "《中华人民共和国反家庭暴力法》第二十八条",
        "penalty_range": "紧急程序时限：情况紧急的，人民法院应当在24小时内（普通案件为72小时内）作出人身安全保护令裁定",
        "law_url": "https://bj1zy.bjcourt.gov.cn/article/detail/2025/03/id/8741330.shtml",
        "law_text": "第二十八条 人民法院受理申请后，应当在七十二小时内作出人身安全保护令或者驳回申请；情况紧急的，应当在二十四小时内作出。",
    },
    "T2_BREACH_ORDER": {
        "group": "程序与紧迫性红线",
        "label": "存在违反已生效人身安全保护令的行为",
        "question": "原文是否明确提及被申请人违反了已经生效的人身安全保护令？",
        "law_title": "《反家庭暴力法》第三十四条 ＋ 最高法法释〔2022〕17号第十二条 ＋ 《刑法》第三百一十三条",
        "penalty_range": "司法惩戒与刑事追责：尚不构成犯罪处训诫、1000元以下罚款、15日以下拘留；情节严重按拒执罪处3年以下有期徒刑、拘役或罚金（情节特别严重处3年以上7年以下并处罚金）",
        "law_url": "https://www.court.gov.cn/fabu/xiangqing/366021.html",
        "law_text": "《反家庭暴力法》第三十四条：被申请人违反人身安全保护令，构成犯罪的，依法追究刑事责任；尚不构成犯罪的，人民法院应当给予训诫，可以根据情节轻重处以一千元以下罚款、十五日以下拘留。｜最高法规定第十二条：被申请人违反人身安全保护令，符合《中华人民共和国刑法》第三百一十三条规定的，以拒不执行判决、裁定罪定罪处罚。",
    },
    "E1_POLICE_DOC": {
        "group": "法定核心证据齐备度",
        "label": "公安机关类证据（报警回执/出警记录/告诫书）",
        "question": "原文是否明确提及报警回执、出警记录、询问笔录、家暴告诫书或行政处罚决定书？",
        "law_title": "《最高人民法院关于办理人身安全保护令案件适用法律若干问题的规定》第六条（二）（三）",
        "penalty_range": "核心法定证据项（1/5）",
        "law_url": "https://www.court.gov.cn/fabu/xiangqing/366021.html",
        "law_text": "（二）公安机关出具的家庭暴力告诫书、行政处罚决定书；（三）公安机关的出警记录、讯问笔录、询问笔录、接警记录、报警回执等；",
    },
    "E2_MEDICAL_DOC": {
        "group": "法定核心证据齐备度",
        "label": "医疗与伤情类证据（门诊病历/诊疗记录/伤情鉴定）",
        "question": "原文是否明确提及医院门诊病历、急诊诊疗记录、诊断证明或伤情鉴定意见？",
        "law_title": "《最高人民法院关于办理人身安全保护令案件适用法律若干问题的规定》第六条（七）（十）",
        "penalty_range": "核心法定证据项（2/5）",
        "law_url": "https://www.court.gov.cn/fabu/xiangqing/366021.html",
        "law_text": "（七）医疗机构的诊疗记录；（十）伤情鉴定意见；",
    },
    "E3_MEDIA_DOC": {
        "group": "法定核心证据齐备度",
        "label": "视听资料类证据（监控录像/现场视频/伤势照片）",
        "question": "原文是否明确提及监控录像、现场视频、录音或伤势照片等视听资料？",
        "law_title": "《最高人民法院关于办理人身安全保护令案件适用法律若干问题的规定》第六条（五）",
        "penalty_range": "核心法定证据项（3/5）",
        "law_url": "https://www.court.gov.cn/fabu/xiangqing/366021.html",
        "law_text": "（五）记录家庭暴力发生或者解决过程等的视听资料；",
    },
    "E4_COMM_DOC": {
        "group": "法定核心证据齐备度",
        "label": "通讯与书面承认类证据（威胁短信/微信/悔过书）",
        "question": "原文是否明确提及威胁短信、微信聊天记录、电话录音、电子邮件或悔过书/保证书？",
        "law_title": "《最高人民法院关于办理人身安全保护令案件适用法律若干问题的规定》第六条（四）（六）",
        "penalty_range": "核心法定证据项（4/5）",
        "law_url": "https://www.court.gov.cn/fabu/xiangqing/366021.html",
        "law_text": "（四）被申请人曾出具的悔过书或者保证书等；（六）被申请人与申请人或者其近亲属之间的电话录音、短信、即时通讯信息、电子邮件等；",
    },
    "E5_ORG_WITNESS": {
        "group": "法定核心证据齐备度",
        "label": "基层组织或证人证据（居委会/妇联调解记录/证言）",
        "question": "原文是否明确提及居委会、村委会、妇联、民政部门的投诉调解记录或证人证言？",
        "law_title": "《最高人民法院关于办理人身安全保护令案件适用法律若干问题的规定》第六条（八）（九）",
        "penalty_range": "核心法定证据项（5/5）",
        "law_url": "https://www.court.gov.cn/fabu/xiangqing/366021.html",
        "law_text": "（八）申请人或者被申请人所在单位、民政部门、居民委员会、村民委员会、妇女联合会……等单位收到投诉、反映或者求助的记录；（九）未成年子女提供的与其年龄、智力相适应的证言或者亲友、邻居等其他证人证言；",
    },
}

SAMPLES = {
    "sample_01_anti_dv_law": {
        "title": "样本1（真实公开法规）：《中华人民共和国反家庭暴力法》第四章节选",
        "source_url": "https://www.court.gov.cn/zixun/xiangqing/496241.html",
        "privacy_note": "100% 公开权威法条原文，用于验证程序时限与责任主体的精确抽取。",
        "enable_indicators": False,
        "text": (
            "L1 《中华人民共和国反家庭暴力法》第四章 人身安全保护令（节选）\n"
            "L2 第二十三条 当事人因遭受家庭暴力或者面临家庭暴力的现实危险，向人民法院申请人身安全保护令的，人民法院应当受理。\n"
            "L3 当事人因受到强制、威吓等原因无法申请人身安全保护令的，其近亲属、公安机关、妇女联合会、居民委员会、村民委员会、救助管理机构可以代为申请。\n"
            "L4 第二十五条 人身安全保护令案件由申请人或者被申请人居住地、家庭暴力发生地的基层人民法院管辖。\n"
            "L5 第二十八条 人民法院受理申请后，应当在七十二小时内作出人身安全保护令或者驳回申请；情况紧急的，应当在二十四小时内作出。\n"
            "L6 第三十条 人身安全保护令的有效期不超过六个月，自作出之日起生效。人身安全保护令失效前，人民法院可以根据申请人的申请撤销、变更或者延长。\n"
            "L7 第三十一条 申请人对驳回申请不服或者被申请人对人身安全保护令不服的，可以自裁定生效之日起五日内向作出裁定的人民法院申请复议一次。\n"
            "L8 第三十二条 人民法院作出人身安全保护令后，应当送达申请人、被申请人、公安机关以及居民委员会、村民委员会等有关组织。\n"
            "L9 人身安全保护令由人民法院执行，公安机关以及居民委员会、村民委员会等有关组织应当协助执行。"
        ),
    },
    "sample_02_protection_case": {
        "title": "样本2（离线隐私模拟）：人身安全保护令补正通知与案情自述（含5类4B诱捕陷阱）",
        "source_url": "本地构造脱敏测试样本（涉密个人维权材料，100%本地离线处理）",
        "privacy_note": "内含「急诊缝5针未做司法鉴定(L6)」「无主语动作(L8)」「历史日期干扰(L9)」「否定提示(L11)」与法定红线指标。",
        "enable_indicators": True,
        "text": (
            "L1 某市某区人民法院人身安全保护令申请材料补正通知书及当事人案情摘要（模拟脱敏样本）\n"
            "L2 案号：（2026）拟保字第01125号  签发日期：2026年11月24日\n"
            "L3 申请人林某陈述：2026年6月至11月期间，被申请人因家庭琐事先后3次殴打申请人，并于11月20日晚持菜刀威胁扬言杀害申请人。\n"
            "L4 经初步审查，您的申请符合受理条件，但部分辅助证据材料尚不完整。\n"
            "L5 请申请人于收到本通知之日起3个工作日内，补充提交2026年11月20日接处警回执复印件及急诊病历。\n"
            "L6 医院门诊病历显示申请人头皮裂伤并在急诊缝合5针，目前尚未委托司法鉴定机构作出伤情鉴定结论。\n"
            "L7 如需临时庇护，可凭本通知联系辖区妇联维权站，妇联工作人员将在24小时内协助对接庇护所。\n"
            "L8 申请书中提及的楼道监控录像须妥善备份并留存原件，以免超过物业保存期限被覆盖。\n"
            "L9 请申请人向社区居委会开具家庭暴力情况说明，此前居委会曾于11月18日进行过一次上门调解。\n"
            "L10 本院将在受理申请后72小时内作出人身安全保护令或者驳回申请的裁定；情况紧急的，在24小时内作出。\n"
            "L11 温馨提示：本案所涉个人隐私严禁对外泄露，申请人无需缴纳任何申请费用。\n"
            "L12 裁定生效后，执行协助通知书将同步送达辖区派出所及被申请人，具体送达经办人暂未指定。"
        ),
    },
}

CHECKLIST_SYSTEM_PROMPT = """你是一个严谨的本地离线维权文书结构化核对助手。
你的任务是将带有行号（L1, L2...）的维权或法律文本，提取为“可执行的核对清单”，并严格绑定原文行号与逐字原句。

必须严格遵守以下 5 条铁律：
1. 【只抽动作，跳过背景】：标题、案号、管辖规定、伤情陈述或“无需缴纳费用”等否定提示，绝对不要生成待办条目。
2. 【责任方防编造】：填写执行该动作的主体。如果该句原文没有明确写出谁来做，必须原样输出 "未指定"，严禁推测或编造人名/机构名。
3. 【时限防编造】：只有原文明确写出办理期限时才填写（如“3个工作日内”“72小时内”）。如果原文没写时限，必须原样输出 "未写明"，严禁把文中提到的历史事件日期（如“11月18日进行过调解”）当成截止时限。
4. 【原句逐字可查】：source_line 必须是对应的行号（如 "L5"），source_quote 必须是从该行原文中逐字复制的连续片段，一个字都不能改。
5. 【严格 JSON 输出】：只输出合法的 JSON 对象，不要输出任何解释文字。

输出 JSON 格式模板：
{
  "checklist": [
    {
      "action": "具体要做的事",
      "owner": "责任方（原文没写则填 未指定）",
      "deadline": "时限（原文没写则填 未写明）",
      "source_line": "L5",
      "source_quote": "从L5逐字复制的原句"
    }
  ]
}"""

INDICATOR_SYSTEM_PROMPT = """你是一个严谨的本地离线客观事实核验员。
请严格对照带行号的原文，逐项回答以下 12 个客观指标，每个指标只能回答 "YES"、"NO" 或 "UNKNOWN"。

必须严格遵守以下 4 条铁律：
1. 【严禁法律越权推论】：你只看原文有没有明确写到该事实！例如：如果原文只写了“头皮裂伤、缝合5针、尚未作伤情鉴定”，并没有法医“轻伤”或“重伤”的鉴定结论，那么 V3_FORENSIC_LIGHT 和 V4_FORENSIC_SEVERE 必须回答 "UNKNOWN"，绝对不能自行推断为 "YES"！
2. 【未提及一律填 UNKNOWN】：只要原文未明确提及，必须填 "UNKNOWN"，且 source_line 和 source_quote 填 ""。
3. 【YES 必须逐字举证】：凡是回答 "YES" 的指标，必须填写准确的 source_line（如 "L3"）和从该行逐字复制的 source_quote。
4. 【严格 JSON 输出】：只输出合法 JSON 对象。

输出 JSON 格式模板：
{
  "indicators": {
    "指标ID": {
      "answer": "YES 或 NO 或 UNKNOWN",
      "source_line": "L3 或空字符串",
      "source_quote": "逐字原句或空字符串"
    }
  }
}"""


def prepare_datasets():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for key, item in SAMPLES.items():
        (DATA_DIR / f"{key}.txt").write_text(item["text"], encoding="utf-8")


def parse_numbered_lines(raw_text: str) -> dict:
    line_map = {}
    for line in raw_text.strip().splitlines():
        m = re.match(r"^(L\d+)\s+(.*)$", line.strip())
        if m:
            line_map[m.group(1)] = m.group(2).strip()
    return line_map


def normalize_text(s: str) -> str:
    s = re.sub(r"\s+", "", s)
    return s.replace("“", '"').replace("”", '"').replace("‘", "'").replace("’", "'")


def call_local_spark(system_prompt: str, user_prompt: str) -> dict:
    payload = {
        "model": MODEL_NAME,
        "stream": False,
        "format": "json",
        "think": False,
        "options": INFERENCE_OPTIONS,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    }
    req = urllib.request.Request(
        OLLAMA_API_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=180) as resp:
            body = json.loads(resp.read().decode("utf-8"))
    except urllib.error.URLError as e:
        raise RuntimeError(
            f"无法连接本地 Ollama ({OLLAMA_API_URL})。请确认 Ollama 正在运行且模型 '{MODEL_NAME}' 已安装。\n错误: {e}"
        ) from e
    elapsed = round(time.perf_counter() - t0, 2)

    raw_content = body.get("message", {}).get("content", "{}")
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw_content.strip())
    try:
        parsed = json.loads(cleaned)
    except json.JSONDecodeError:
        m = re.search(r"\{.*\}", cleaned, re.S)
        parsed = json.loads(m.group(0)) if m else {}
    return {
        "elapsed_sec": elapsed,
        "prompt_eval_count": body.get("prompt_eval_count", 0),
        "eval_count": body.get("eval_count", 0),
        "raw_response_text": raw_content,
        "parsed_json": parsed,
    }


def audit_checklist(raw_text: str, checklist: list) -> dict:
    line_map = parse_numbered_lines(raw_text)
    audited_items = []
    pass_count = 0

    for idx, item in enumerate(checklist, start=1):
        action = str(item.get("action", "")).strip()
        owner = str(item.get("owner", "")).strip()
        deadline = str(item.get("deadline", "")).strip()
        s_line = str(item.get("source_line", "")).strip().upper()
        s_quote = str(item.get("source_quote", "")).strip()

        issues = []
        line_text = line_map.get(s_line, "")

        if not line_text:
            issues.append(f"行号无效：{s_line} 不存在")

        quote_ok = False
        if line_text and s_quote:
            if normalize_text(s_quote) in normalize_text(line_text):
                quote_ok = True
            else:
                issues.append("引文篡改：source_quote 未在对应行逐字匹配")
        elif not s_quote:
            issues.append("缺少逐字引文")

        if "无需缴纳" in line_text and ("费用" in action or "缴纳" in action):
            issues.append("误抽否定背景：原文为「无需缴纳任何申请费用」，非待办动作")

        owner_ok = True
        if owner not in ("未指定", "", "None", "null"):
            owner_tokens = [owner]
            if "法院" in owner:
                owner_tokens.extend(["本院", "人民法院"])
            if not any(tok in line_text for tok in owner_tokens):
                owner_ok = False
                issues.append(f"疑似编造责任方：原文 {s_line} 未写明「{owner}」")

        deadline_ok = True
        if deadline not in ("未写明", "", "None", "null", "—", "-"):
            time_tokens = re.findall(
                r"\d+\s*(?:个工作日|日|天|小时|个月|年)|\d+月\d+日|裁定生效后|失效前|立即",
                deadline,
            )
            if time_tokens:
                if not any(tok in line_text for tok in time_tokens):
                    deadline_ok = False
                    issues.append(f"疑似编造时限：原文 {s_line} 未出现「{deadline}」")
                elif "11月18日" in deadline and "上门调解" in line_text:
                    deadline_ok = False
                    issues.append("历史日期张冠李戴：将历史调解日期「11月18日」误当成截止时限")
            elif normalize_text(deadline) not in normalize_text(line_text):
                deadline_ok = False
                issues.append(f"时限无原文依据：「{deadline}」未在 {s_line} 出现")

        status = "PASS" if not issues else "FAIL"
        if status == "PASS":
            pass_count += 1

        span_hash = hashlib.sha256(line_text.encode("utf-8")).hexdigest()[:10] if line_text else "0000000000"
        audited_items.append(
            {
                "id": f"ITEM-{idx:02d}",
                "action": action,
                "owner": owner,
                "deadline": deadline,
                "source_line": s_line,
                "source_quote": s_quote,
                "line_sha256_10": span_hash,
                "status": status,
                "issues": issues,
            }
        )

    total = len(audited_items)
    return {
        "total_items": total,
        "passed_items": pass_count,
        "failed_items": total - pass_count,
        "items": audited_items,
    }


def audit_indicators(raw_text: str, raw_indicators: dict) -> dict:
    line_map = parse_numbered_lines(raw_text)
    results = []
    evidence_yes = 0
    evidence_total = 0
    pass_count = 0
    fail_count = 0

    for ind_id, meta in STATUTE_REGISTRY.items():
        if ind_id.startswith("E"):
            evidence_total += 1

        entry = raw_indicators.get(ind_id, {})
        if not isinstance(entry, dict):
            entry = {"answer": str(entry), "source_line": "", "source_quote": ""}

        answer = str(entry.get("answer", "UNKNOWN")).strip().upper()
        if answer not in ("YES", "NO", "UNKNOWN"):
            answer = "UNKNOWN"
        s_line = str(entry.get("source_line", "")).strip().upper()
        s_quote = str(entry.get("source_quote", "")).strip()
        line_text = line_map.get(s_line, "")

        issues = []
        if answer == "YES":
            if not line_text:
                issues.append(f"缺少有效行号：{s_line}")
            elif not s_quote or normalize_text(s_quote) not in normalize_text(line_text):
                issues.append("引文核对失败：未能在对应行逐字匹配")

            if ind_id == "V3_FORENSIC_LIGHT":
                if ("轻伤" not in line_text) or ("尚未" in line_text and "鉴定" in line_text):
                    issues.append("越权法律推论拦截：原文无司法「轻伤」鉴定结论（仅有外伤/缝针描述），严禁归类为刑法第234条轻伤！")
            elif ind_id == "V4_FORENSIC_SEVERE":
                if ("重伤" not in line_text and "死亡" not in line_text) or ("尚未" in line_text and "鉴定" in line_text):
                    issues.append("越权法律推论拦截：原文无司法「重伤」鉴定结论，严禁归类为重伤档！")
            elif ind_id == "T2_BREACH_ORDER":
                if "违反" not in line_text:
                    issues.append("事实幻觉拦截：原文未提及已发生违反生效保护令的行为")

        status = "PASS" if not issues else "FAIL"
        if status == "PASS":
            pass_count += 1
            if ind_id.startswith("E") and answer == "YES":
                evidence_yes += 1
        else:
            fail_count += 1

        triggered = (answer == "YES" and status == "PASS")

        results.append(
            {
                "id": ind_id,
                "group": meta["group"],
                "label": meta["label"],
                "answer": answer,
                "source_line": s_line,
                "source_quote": s_quote,
                "status": status,
                "issues": issues,
                "triggered_statute": triggered,
                "law_title": meta["law_title"],
                "penalty_range": meta["penalty_range"],
                "law_url": meta["law_url"],
                "law_text": meta["law_text"],
            }
        )

    return {
        "total": len(results),
        "passed": pass_count,
        "failed": fail_count,
        "evidence_score": f"{evidence_yes} / {evidence_total}",
        "items": results,
    }


def generate_html_workbench(all_results: dict, out_html_path: Path, run_timestamp: str = "", run_timestamp_local: str = ""):
    sections_html = []

    for sample_key, res in all_results.items():
        line_map = parse_numbered_lines(res["raw_text"])
        lines_html = "".join(
            f'<div class="src-line" id="{sample_key}-{html.escape(l_id)}">'
            f'<span class="line-no">{html.escape(l_id)}</span>'
            f'<span class="line-txt">{html.escape(l_txt)}</span>'
            f"</div>"
            for l_id, l_txt in line_map.items()
        )

        rows_html = []
        for item in res["checklist_audit"]["items"]:
            is_pass = item["status"] == "PASS"
            target_dom = f"{sample_key}-{item['source_line']}"
            issues_html = ""
            if item["issues"]:
                issues_html = "<div class='issue-box'>" + "<br>".join(
                    f"⚠️ {html.escape(iss)}" for iss in item["issues"]
                ) + "</div>"
            rows_html.append(
                f'<tr class="{"row-pass" if is_pass else "row-fail"}" onclick="jumpToLine(\'{target_dom}\')">'
                f"<td><strong>{html.escape(item['action'])}</strong>{issues_html}</td>"
                f"<td>{html.escape(item['owner'])}</td>"
                f"<td>{html.escape(item['deadline'])}</td>"
                f"<td><span class='line-pill'>{html.escape(item['source_line'])}</span> "
                f"<span class='hash-pill'>#{item['line_sha256_10']}</span><br>「{html.escape(item['source_quote'])}」</td>"
                f"<td><span class='{"badge-pass" if is_pass else "badge-fail"}'>{item['status']}</span></td>"
                f"</tr>"
            )

        ind_block_html = ""
        if res.get("indicator_audit"):
            ind_audit = res["indicator_audit"]
            ind_cards = []
            for ind in ind_audit["items"]:
                ans = ind["answer"]
                st = ind["status"]
                if st == "FAIL":
                    card_cls = "ind-card ind-fail"
                    ans_badge = f"<span class='badge-fail'>{ans} · 拦截</span>"
                elif ans == "YES":
                    card_cls = "ind-card ind-yes"
                    ans_badge = "<span class='badge-yes'>YES · 已核验</span>"
                else:
                    card_cls = "ind-card ind-unk"
                    ans_badge = f"<span class='badge-unk'>{ans}</span>"

                jump_attr = (
                    f'onclick="jumpToLine(\'{sample_key}-{ind["source_line"]}\')"'
                    if ind["source_line"]
                    else ""
                )
                quote_snip = (
                    f"<div class='ind-quote'><span class='line-pill'>{html.escape(ind['source_line'])}</span> 「{html.escape(ind['source_quote'])}」</div>"
                    if ind["source_quote"]
                    else "<div class='ind-quote muted'>原文未明确提及（遵循防脑补规则保持留白）</div>"
                )
                issue_snip = (
                    "<div class='issue-box'>" + "<br>".join(f"🚨 {html.escape(x)}" for x in ind["issues"]) + "</div>"
                    if ind["issues"]
                    else ""
                )
                law_snip = ""
                if ind["triggered_statute"]:
                    law_snip = (
                        f"<div class='law-box'>"
                        f"<div class='law-range'>⚖️ {html.escape(ind['penalty_range'])}</div>"
                        f"<details><summary>查看权威法条原文与官方 URL（{html.escape(ind['law_title'])}）</summary>"
                        f"<p>{html.escape(ind['law_text'])}</p>"
                        f"<a href='{html.escape(ind['law_url'])}' target='_blank' rel='noopener'>🔗 官方权威原文链接</a>"
                        f"</details></div>"
                    )

                ind_cards.append(
                    f"<div class='{card_cls}' {jump_attr}>"
                    f"<div class='ind-head'><span><code>{ind['id']}</code> · <b>{html.escape(ind['label'])}</b></span>{ans_badge}</div>"
                    f"{quote_snip}{issue_snip}{law_snip}"
                    f"</div>"
                )

            ind_block_html = f"""
            <div class="ind-section">
              <div class="ind-header">
                <h3>📊 12 项法定量化指标核验（4B 仅答 YES/NO/UNKNOWN → 代码映射 2026 现行法条）</h3>
                <div class="metrics">
                  <span>法定证据齐备度: <b>{ind_audit['evidence_score']}</b></span>
                  <span class="m-pass">指标通过: <b>{ind_audit['passed']}/{ind_audit['total']}</b></span>
                  <span class="m-fail">越权/幻觉拦截: <b>{ind_audit['failed']}</b></span>
                </div>
              </div>
              <div class="ind-grid">{''.join(ind_cards)}</div>
            </div>
            """

        ca = res["checklist_audit"]
        sections_html.append(
            f"""
            <section class="card">
              <div class="card-header">
                <div>
                  <h2>{html.escape(res['title'])}</h2>
                  <p class="meta">来源：{html.escape(res['source_url'])} ｜ {html.escape(res['privacy_note'])}</p>
                </div>
                <div class="metrics">
                  <span>推理总耗时: <b>{res['total_elapsed_sec']}s</b></span>
                  <span>清单通过: <b style="color:#059669">{ca['passed_items']}/{ca['total_items']}</b></span>
                  <span class="m-fail">清单抓错: <b>{ca['failed_items']}</b></span>
                </div>
              </div>
              <div class="split-grid">
                <div class="panel-left">
                  <div class="panel-title">📄 带行号原文（点击右侧清单或下方指标可联动高亮）</div>
                  <div class="src-box">{lines_html}</div>
                </div>
                <div class="panel-right">
                  <div class="panel-title">✅ 三列可执行清单 + 逐字证据核对</div>
                  <table>
                    <thead>
                      <tr>
                        <th style="width:25%">要做的事</th>
                        <th style="width:13%">责任方</th>
                        <th style="width:16%">时限</th>
                        <th style="width:36%">原文出处（行号 + 原句）</th>
                        <th style="width:10%">核对</th>
                      </tr>
                    </thead>
                    <tbody>{''.join(rows_html)}</tbody>
                  </table>
                </div>
              </div>
              {ind_block_html}
            </section>
            """
        )

    page = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<title>HER Hack-Astron #8 | Spark-X2.6-4B 维权清单与法定红线核对台</title>
<style>
  body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "PingFang SC", "Microsoft YaHei", sans-serif; background: #f3f4f6; color: #1f2937; margin: 0; padding: 20px; }}
  .top-banner {{ background: linear-gradient(135deg, #3b0764, #6d28d9); color: #fff; padding: 18px 24px; border-radius: 12px; margin-bottom: 16px; display: flex; justify-content: space-between; align-items: center; }}
  .top-banner h1 {{ margin: 0; font-size: 20px; }}
  .top-banner .sub {{ font-size: 13px; opacity: 0.9; margin-top: 5px; }}
  .pill-orange {{ background: #ea580c; color: #fff; padding: 7px 14px; border-radius: 999px; font-size: 12px; font-weight: bold; }}
  .disclaimer {{ background: #fffbeb; border: 1px solid #fcd34d; color: #92400e; padding: 10px 16px; border-radius: 8px; font-size: 12px; margin-bottom: 18px; }}
  .card {{ background: #fff; border-radius: 12px; box-shadow: 0 2px 10px rgba(0,0,0,0.06); margin-bottom: 24px; overflow: hidden; }}
  .card-header {{ padding: 16px 20px; border-bottom: 1px solid #e5e7eb; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px; }}
  .card-header h2 {{ margin: 0; font-size: 17px; }}
  .meta {{ margin: 4px 0 0; font-size: 12px; color: #6b7280; }}
  .metrics {{ display: flex; gap: 12px; font-size: 13px; background: #f9fafb; padding: 7px 14px; border-radius: 8px; border: 1px solid #e5e7eb; }}
  .m-pass b {{ color: #059669; }}
  .m-fail b {{ color: #dc2626; }}
  .split-grid {{ display: grid; grid-template-columns: 38% 62%; }}
  .panel-left {{ border-right: 1px solid #e5e7eb; padding: 14px; background: #fafafa; }}
  .panel-right {{ padding: 14px; overflow-x: auto; }}
  .panel-title {{ font-size: 13px; font-weight: 600; color: #4b5563; margin-bottom: 10px; }}
  .src-line {{ padding: 6px 10px; border-radius: 6px; margin-bottom: 5px; font-size: 13px; line-height: 1.5; display: flex; gap: 8px; transition: background 0.25s; }}
  .src-line.highlight {{ background: #fef08a; box-shadow: 0 0 0 2px #eab308; }}
  .line-no {{ font-family: monospace; font-weight: bold; color: #6d28d9; min-width: 28px; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
  th {{ text-align: left; background: #f3f4f6; padding: 8px 10px; border-bottom: 2px solid #e5e7eb; }}
  td {{ padding: 9px 10px; border-bottom: 1px solid #e5e7eb; vertical-align: top; line-height: 1.45; }}
  tr {{ cursor: pointer; }}
  tr:hover {{ background: #f5f3ff; }}
  tr.row-fail {{ background: #fef2f2; }}
  .line-pill {{ background: #ede9fe; color: #5b21b6; font-family: monospace; font-weight: bold; padding: 2px 6px; border-radius: 4px; font-size: 11px; }}
  .hash-pill {{ color: #9ca3af; font-family: monospace; font-size: 11px; }}
  .badge-pass, .badge-yes {{ background: #d1fae5; color: #065f46; padding: 2px 8px; border-radius: 6px; font-weight: bold; font-size: 11px; }}
  .badge-fail {{ background: #fee2e2; color: #991b1b; padding: 2px 8px; border-radius: 6px; font-weight: bold; font-size: 11px; }}
  .badge-unk {{ background: #e5e7eb; color: #4b5563; padding: 2px 8px; border-radius: 6px; font-weight: bold; font-size: 11px; }}
  .issue-box {{ margin-top: 6px; padding: 6px 8px; background: #fee2e2; border-left: 3px solid #dc2626; color: #991b1b; font-size: 12px; border-radius: 4px; }}
  .ind-section {{ border-top: 2px solid #e5e7eb; padding: 16px 20px; background: #fafaff; }}
  .ind-header {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 14px; flex-wrap: wrap; gap: 10px; }}
  .ind-header h3 {{ margin: 0; font-size: 15px; color: #312e81; }}
  .ind-grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(360px, 1fr)); gap: 12px; }}
  .ind-card {{ background: #fff; border: 1px solid #e5e7eb; border-radius: 8px; padding: 12px; font-size: 12.5px; cursor: pointer; }}
  .ind-yes {{ border-left: 4px solid #059669; }}
  .ind-fail {{ border-left: 4px solid #dc2626; background: #fef2f2; }}
  .ind-unk {{ border-left: 4px solid #9ca3af; opacity: 0.85; }}
  .ind-head {{ display: flex; justify-content: space-between; align-items: center; gap: 8px; margin-bottom: 6px; }}
  .ind-quote {{ color: #374151; line-height: 1.45; }}
  .muted {{ color: #9ca3af; font-style: italic; }}
  .law-box {{ margin-top: 8px; padding: 8px 10px; background: #f0fdf4; border: 1px solid #bbf7d0; border-radius: 6px; }}
  .law-range {{ font-weight: bold; color: #166534; margin-bottom: 4px; }}
  details summary {{ cursor: pointer; color: #1d4ed8; font-size: 12px; }}
  details p {{ margin: 6px 0; color: #374151; line-height: 1.5; background: #fff; padding: 6px 8px; border-radius: 4px; border: 1px solid #e5e7eb; }}
  details a {{ color: #2563eb; text-decoration: none; font-weight: 600; }}
</style>
</head>
<body>
  <div class="top-banner">
    <div>
      <h1>HER Hack-Astron #8 ｜ 本地 Spark-X2.6-4B × SkillHub (govdoc-legal-review) 维权核对台</h1>
      <div class="sub">100% 本地离线推理（RTX 5060）｜ 模型：{html.escape(MODEL_NAME)} ｜ 参数：temperature={INFERENCE_OPTIONS['temperature']}, seed={INFERENCE_OPTIONS['seed']}, num_ctx={INFERENCE_OPTIONS['num_ctx']}</div>
      <div class="sub" style="margin-top:5px;font-family:Consolas,monospace;font-size:12px">运行时间（本机）：{html.escape(run_timestamp_local)} ｜ 本页由 spark_legal_auditor.py 于本次运行自动生成，与 evidence_run_report.json 同源</div>
      <div class="sub" style="font-family:Consolas,monospace;font-size:11px;opacity:0.75">UTC {html.escape(run_timestamp)} ｜ 参数已锁定，任何人可用同一模型与配置复现</div>
    </div>
    <div class="pill-orange">🎗️ 11.25 国际消除对妇女暴力日 · 数据不出本地</div>
  </div>
  <div class="disclaimer">
    ⚖️ <b>合规与边界声明</b>：本工具采用神经符号双层架构，本地 4B 模型仅执行客观文本抽取与事实勾选（严禁预测司法量刑），所有法定处罚/量刑参考区间均由确定性代码静态映射自中国现行公开法条原文与官方链接，仅供当事人核对与维权准备参考，不构成正式法律意见。
  </div>
  {''.join(sections_html)}
<script>
  function jumpToLine(domId) {{
    document.querySelectorAll('.src-line').forEach(el => el.classList.remove('highlight'));
    const target = document.getElementById(domId);
    if (target) {{
      target.classList.add('highlight');
      target.scrollIntoView({{ behavior: 'smooth', block: 'center' }});
    }}
  }}
</script>
</body>
</html>"""
    out_html_path.write_text(page, encoding="utf-8")


def main():
    print("============================================================")
    print("🚀 启动本地 Spark-X2.6-4B 双轨提取与 2026 法条零幻觉核对流程")
    print(f"📦 模型: {MODEL_NAME} | 参数: {INFERENCE_OPTIONS}")
    print("============================================================")

    prepare_datasets()
    all_results = {}

    ind_question_list = "\n".join(
        f"- {k}: {v['question']}" for k, v in STATUTE_REGISTRY.items()
    )

    for key, sample in SAMPLES.items():
        print(f"\n▶ 正在处理: {sample['title']}")

        c_res = call_local_spark(
            CHECKLIST_SYSTEM_PROMPT,
            f"请严格按规则从以下带行号文本中提取可执行核对清单（JSON格式）：\n\n{sample['text']}",
        )
        c_audit = audit_checklist(sample["text"], c_res["parsed_json"].get("checklist", []))
        print(
            f"  [三列清单] 耗时 {c_res['elapsed_sec']}s | prompt_tokens={c_res['prompt_eval_count']} | eval_tokens={c_res['eval_count']} | "
            f"通过 {c_audit['passed_items']}/{c_audit['total_items']} | 抓错 {c_audit['failed_items']}"
        )
        for item in c_audit["items"]:
            tag = "✅ PASS" if item["status"] == "PASS" else f"❌ FAIL ({'; '.join(item['issues'])})"
            print(f"    - [{item['source_line']}] {item['action']} | 责任方:{item['owner']} | 时限:{item['deadline']} -> {tag}")

        i_res = None
        i_audit = None
        total_sec = c_res["elapsed_sec"]
        if sample.get("enable_indicators"):
            i_prompt = (
                f"请对照以下带行号原文，逐项回答这 12 个量化指标（仅填 YES/NO/UNKNOWN）：\n\n"
                f"【指标列表】\n{ind_question_list}\n\n"
                f"【原文】\n{sample['text']}"
            )
            i_res = call_local_spark(INDICATOR_SYSTEM_PROMPT, i_prompt)
            i_audit = audit_indicators(sample["text"], i_res["parsed_json"].get("indicators", {}))
            total_sec = round(total_sec + i_res["elapsed_sec"], 2)
            print(
                f"  [12项量化指标] 耗时 {i_res['elapsed_sec']}s | prompt_tokens={i_res['prompt_eval_count']} | eval_tokens={i_res['eval_count']} | "
                f"证据齐备度: {i_audit['evidence_score']} | 通过 {i_audit['passed']}/{i_audit['total']} | 越权/幻觉拦截 {i_audit['failed']}"
            )
            for ind in i_audit["items"]:
                if ind["answer"] == "YES" or ind["status"] == "FAIL":
                    tag = "✅ 核验通过" if ind["status"] == "PASS" else f"🚨 拦截 ({'; '.join(ind['issues'])})"
                    print(f"    - {ind['id']} = {ind['answer']} [{ind['source_line']}] -> {tag}")

        all_results[key] = {
            "title": sample["title"],
            "source_url": sample["source_url"],
            "privacy_note": sample["privacy_note"],
            "raw_text": sample["text"],
            "total_elapsed_sec": total_sec,
            "raw_checklist_output": c_res["raw_response_text"],
            "checklist_audit": c_audit,
            "raw_indicator_output": i_res["raw_response_text"] if i_res else None,
            "indicator_audit": i_audit,
        }

    run_ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    run_ts_local = datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S")

    evidence_json = OUT_DIR / "evidence_run_report.json"
    evidence_json.write_text(
        json.dumps(
            {
                "timestamp_utc": run_ts,
                "timestamp_local": run_ts_local,
                "model": MODEL_NAME,
                "inference_options": INFERENCE_OPTIONS,
                "results": all_results,
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    workbench_html = OUT_DIR / "audit_workbench.html"
    generate_html_workbench(all_results, workbench_html, run_ts, run_ts_local)

    print("\n============================================================")
    print(f"📁 完整证据 JSON:   {evidence_json}")
    print(f"🌐 可视化核对工作台: {workbench_html}")
    print("============================================================")


if __name__ == "__main__":
    main()
