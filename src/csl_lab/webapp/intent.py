from __future__ import annotations

import re
from typing import Any


INTENT_YES = "有意向"
INTENT_NO = "没意向"

# 仍在求购、未成交的新车买家信号（不含泛化「求购」，避免二手帖误伤）
_BUYER_HINTS = (
    "蹲销售",
    "求销售",
    "想买",
    "想入手",
    "准备买",
    "打算买",
    "询价",
    "来个销售",
    "有没有销售",
    "私我",
    "滴我",
    "蹲一个",
    "来个靠谱",
)

# 已成交 / 已提车 / 已下定 / 已购复盘
_COMPLETED_PATTERNS = (
    r"提车啦",
    r"提车记",
    r"喜提",
    r"终于提车",
    r"顺利.*开回家",
    r"把新车开回家",
    r"交车",
    r"已经订车",
    r"本周已经订",
    r"已订车",
    r"已经下定",
    r"已下定",
    r"立马.*定下来",
    r"直接.*下单",
    r"心动下单",
    r"盲订了",
    r"已经盲订",
    r"定下来了",
    r"期待早日提车",
    r"等.*提车",
    r"刚提",
    r"真实车主",
    r"新车主实测",
    r"买亏了吗",
    r"落地买的",
    r"买.+只花了",
    r"\bOTD\b",
    r"出门价",
)

# 二手车求购 / 收车（用于 new_car 场景排除非新车线索）
_USED_CAR_PATTERNS = (
    r"二手",
    r"车商收购",
    r"收车",
    r"个人求购",
    r"真心求购",
    r"真心求够",  # 常见错别字
    r"\d{2}年及?之后",
    r"\d{2}年的?\w{0,12}(?:帕萨特|迈腾|雅阁|凯美瑞|天籁|宝马|奥迪|奔驰)",
    r"求购.+\d{2}年",
    r"\d{2}年.+(?:豪华|尊贵|舒适).*(?:求|收|买)",
)

# 明确个人买二手车/准新车求购信号（不含泛化「二手」与同行「收车」，避免误放行已购复盘/卖车/车商广）
_USED_CAR_BUYER_PATTERNS = (
    r"个人求购",
    r"真心求购",
    r"真心求够",  # 常见错别字
    r"诚心求购",
    r"求购.{0,20}(?:二手|准新|\d{2}年)",
    r"蹲一[台辆个].{0,16}(?:二手|准新|\d{2}年)",
    r"(?:想买|打算买|准备买|想入手|求推荐).{0,16}(?:二手|准新|\d{2}年)",
    r"(?:二手|准新).{0,16}(?:求推荐|怎么选|值不值得买|值不值得入|能不能入)",
    r"置换.{0,12}(?:二手|准新|\d{2}年)",
    r"\d{2}年及?之后",
    r"\d{2}年的?\w{0,12}(?:帕萨特|迈腾|雅阁|凯美瑞|天籁|宝马|奥迪|奔驰).{0,16}(?:求|买|入手|蹲|提)",
    r"\d{2}年.+(?:豪华|尊贵|舒适|领先|运动|时尚).*(?:求|买|蹲)",
)

# 纯个人卖车 / 个人出车 / 仅问卖车估价（二手车商零售卖车模型应排除）
_PRIVATE_SELL_CAR_PATTERNS = (
    r"出个人一手",
    r"个人一手.{0,16}(?:急出|诚心出|出售|转让|转手|想出|想卖)",
    r"个人(?:出车|卖车|转手|转让)",
    r"自用车.{0,12}(?:急出|诚心出|出售|转让|转手|想出|想卖)",
    r"(?:诚心|急|低价)出.{0,16}(?:车|帕萨特|迈腾|雅阁|凯美瑞|宝马|奥迪|奔驰|本田|丰田|大众|特斯拉)",
    r"忍痛割爱",
    r"想把.{0,16}车卖",
    r"准备卖(?:车|掉)",
    r"卖车估价",
    r"帮我估[下个一]?价.{0,12}卖",
    r"自己开的.{0,12}(?:想出|想卖|急出)",
    r"低价转让.{0,12}车",
)

# 二手车商出车广告 / 同行收车批车 / 淘车中介广告
_USED_CAR_AD_PATTERNS = (
    r"(?:全国|高价|专业|大量|长期|上门)收车",
    r"高价收购.{0,12}二手车",
    r"同行(?:批发|价|批车|收车|调车)",
    r"今日新到",
    r"新到(?:精品|车源|一台)",
    r"精品车源",
    r"一手精品.{0,16}(?:在售|现车|私信|看车)",
    r"全国发板车",
    r"私信(?:看车库|发配置|发定位|砍价)",
    r"(?:专业)?代淘车",
    r"帮淘(?:精品)?二手车",
)

# 明确新车语境（相对二手场景应排除）
_NEW_CAR_EXCLUDE_PATTERNS = (
    r"提新车",
    r"新车主",
    r"喜提",
    r"盲订",
    r"下定了",
    r"已经订车",
    r"4S",
    r"蹲销售",
    r"求销售",
    r"来个靠谱销售",
)

# 营销种草 / 门店话术
_AD_HINTS = (
    "直降",
    "落地价",
    "现车充足",
    "到店详谈",
    "联系销售",
    "全国可提",
    "先说结论",
    "给想买车的朋友",
)

# 软营销/种草口吻：无真实求购动作时视为营销号，避免被 LLM 误标 prospect_research
_SOFT_AD_HINTS = (
    "没有女生能拒绝",
    "没有人能拒绝",
    "谁能拒绝",
    "我真的忍不住了",
    "忍不住了！",
    "忍不住种草",
    "种草了",
    "安利给",
    "安利一波",
    "闭眼入",
    "冲就完",
    "颜值即正义",
    "纯电轿跑吧",
)


def _text_has_completed_purchase(text: str) -> bool:
    if not text:
        return False
    return any(re.search(p, text, flags=re.IGNORECASE) for p in _COMPLETED_PATTERNS)


def _text_is_used_car_request(text: str) -> bool:
    if not text:
        return False
    return any(re.search(p, text) for p in _USED_CAR_PATTERNS)


def _text_is_used_car_buyer_request(text: str) -> bool:
    if not text:
        return False
    return any(re.search(p, text) for p in _USED_CAR_BUYER_PATTERNS)


def _text_looks_like_private_car_sale(text: str) -> bool:
    if not text:
        return False
    return any(re.search(p, text) for p in _PRIVATE_SELL_CAR_PATTERNS)


def _text_looks_like_used_car_ad(text: str) -> bool:
    if not text:
        return False
    return any(re.search(p, text) for p in _USED_CAR_AD_PATTERNS)


def _text_looks_like_new_car_buyer(text: str) -> bool:
    if not text:
        return False
    if any(re.search(p, text, flags=re.IGNORECASE) for p in _NEW_CAR_EXCLUDE_PATTERNS):
        # 若同时明确转向买二手车，仍由 used_car 分支结合买车信号判断
        return True
    if "新车" in text and any(h in text for h in _BUYER_HINTS):
        return True
    return False


def _text_looks_like_ad(text: str) -> bool:
    if not text:
        return False
    hits = sum(1 for h in _AD_HINTS if h in text)
    if hits >= 2:
        return True
    if "试驾" in text and ("直降" in text or "值不值得冲" in text) and len(text) > 200:
        return True
    # 软营销：有种草话术且无「蹲销售/询价」等真实求购信号 → 没意向
    soft_hits = sum(1 for h in _SOFT_AD_HINTS if h in text)
    has_buyer = any(h in text for h in _BUYER_HINTS)
    if soft_hits >= 1 and not has_buyer:
        return True
    if soft_hits >= 2:
        return True
    return False


def _map_new_car_intent(
    judgement: dict[str, Any], *, title: str, body: str
) -> tuple[str, str]:
    """主机厂新车：二手求购/已成交/营销 → 没意向；未成交新车求购 → 有意向。"""
    role = judgement.get("content_role") or ""
    polarity = judgement.get("sentiment_polarity") or ""
    reason = (judgement.get("reason") or "").strip()
    text = f"{title or ''} {body or ''}"

    if _text_is_used_car_request(text):
        return INTENT_NO, reason or "二手车求购/收车，非新车待跟进线索，判为没意向。"

    if _text_has_completed_purchase(text):
        return INTENT_NO, reason or "已订车/已提车/已购复盘，非待跟进线索，判为没意向。"

    # 正文营销兜底优先于 LLM 角色：避免 prospect_research + 软种草 误成有意向
    if _text_looks_like_ad(text):
        return INTENT_NO, "经销商/营销种草帖，判为没意向。"
    if role == "dealer_ad":
        return INTENT_NO, reason or "经销商/营销种草帖，判为没意向。"

    if role == "unrelated":
        return INTENT_NO, reason or "与新车求购无关，判为没意向。"
    if role == "media":
        return INTENT_NO, reason or "媒体评测口吻，非买家求购，判为没意向。"

    if role == "owner_review":
        if any(h in text for h in _BUYER_HINTS) and not _text_has_completed_purchase(text):
            return INTENT_YES, reason or "车主语境但含未成交新车求购/找销售信号，判为有意向。"
        return INTENT_NO, reason or "车主晒单/复盘/已提车，非求购意向。"

    if role == "prospect_research":
        return INTENT_YES, reason or "潜在买家调研/求购且未见成交完成态，判为有意向。"

    if any(h in text for h in _BUYER_HINTS):
        return INTENT_YES, reason or "正文含新车求购/找销售信号，判为有意向。"
    if polarity == "positive" and role == "unknown":
        return INTENT_NO, reason or "角色不明的正面内容，保守判为没意向。"
    return INTENT_NO, reason or "证据不足，保守判为没意向。"


def _map_used_car_intent(
    judgement: dict[str, Any], *, title: str, body: str
) -> tuple[str, str]:
    """二手车商（零售买车客源）：未成交买二手车潜客 → 有意向；纯卖车/已成交/车商广/新车 → 没意向。"""
    role = judgement.get("content_role") or ""
    polarity = judgement.get("sentiment_polarity") or ""
    reason = (judgement.get("reason") or "").strip()
    text = f"{title or ''} {body or ''}"
    explicit_used_buyer = _text_is_used_car_buyer_request(text)

    # 1) 已成交复盘（无论是否含「二手」字样，已提车/已买复盘均不再是待跟进线索）
    if _text_has_completed_purchase(text):
        return INTENT_NO, reason or "已订车/已提车/已购复盘，非待跟进二手买车线索，判为没意向。"

    # 2) 明确新车求购/提车（除非正文明确转向买二手车）
    if _text_looks_like_new_car_buyer(text) and not explicit_used_buyer:
        return INTENT_NO, reason or "新车求购/提车晒单，非二手买车线索，判为没意向。"

    # 3) 车商硬广 / 同行收车广告 / 软营销种草
    if _text_looks_like_ad(text) or _text_looks_like_used_car_ad(text):
        return INTENT_NO, reason or "二手车商/收车或营销种草帖，非买车潜客，判为没意向。"
    if role == "dealer_ad":
        return INTENT_NO, reason or "经销商/车商营销帖，判为没意向。"

    if role == "media":
        return INTENT_NO, reason or "媒体评测/科普口吻，非买车潜客，判为没意向。"

    # 4) 纯个人卖车/出车（除非同时明确要买/置换买二手车）
    if _text_looks_like_private_car_sale(text) and not explicit_used_buyer:
        return INTENT_NO, reason or "个人卖车/出车帖，非买二手车客源，判为没意向。"

    # 5) LLM 已判定为车主复盘或无关内容，不被泛词「二手」覆盖
    if role == "owner_review":
        return INTENT_NO, reason or "车主复盘/晒单或个人出车，非待跟进买二手车线索，判为没意向。"
    if role == "unrelated":
        return INTENT_NO, reason or "与买二手车无关，判为没意向。"

    # 6) 未成交买二手车潜客
    if role == "prospect_research":
        return INTENT_YES, reason or "二手车买车潜客调研/求购，判为有意向。"
    if explicit_used_buyer:
        return INTENT_YES, reason or "明确个人求购二手车，判为有意向。"

    if polarity == "positive" and role == "unknown":
        return INTENT_NO, reason or "角色不明的正面内容，保守判为没意向。"
    return INTENT_NO, reason or "证据不足，保守判为没意向。"


def _map_default_intent(
    judgement: dict[str, Any], *, title: str, body: str
) -> tuple[str, str]:
    """未知场景：仅依赖 content_role 保守映射。"""
    role = judgement.get("content_role") or ""
    reason = (judgement.get("reason") or "").strip()
    if role == "prospect_research":
        return INTENT_YES, reason or "潜客调研角色，判为有意向。"
    if role in ("dealer_ad", "owner_review", "media", "unrelated"):
        return INTENT_NO, reason or f"角色为 {role}，保守判为没意向。"
    return INTENT_NO, reason or "未知场景且证据不足，保守判为没意向。"


def map_agent_intent(
    judgement: dict[str, Any] | None,
    *,
    title: str = "",
    body: str = "",
    scenario_id: str = "new_car",
) -> tuple[str, str]:
    """把情感初判映射为「有意向 / 没意向」，并给出简短理由。

    按 scenario_id 分支：
    - new_car：排除二手/已成交等
    - used_car：二手求购为有意向；新车蹲销售/提新车为没意向
    - 其他：保守默认
    """
    j = judgement or {}
    sid = (scenario_id or "new_car").strip() or "new_car"
    if sid == "new_car":
        return _map_new_car_intent(j, title=title, body=body)
    if sid == "used_car":
        return _map_used_car_intent(j, title=title, body=body)
    return _map_default_intent(j, title=title, body=body)
