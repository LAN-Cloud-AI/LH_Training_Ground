from csl_lab.webapp.intent import INTENT_NO, INTENT_YES, map_agent_intent


def _map(title: str, body: str, role: str, polarity: str = "positive", scenario_id: str = "new_car"):
    return map_agent_intent(
        {"content_role": role, "sentiment_polarity": polarity, "reason": ""},
        title=title,
        body=body,
        scenario_id=scenario_id,
    )


def test_delivery_posts_are_no_intent():
    cases = [
        ("成都零跑A10提车啦", "6.18订车 比原计划提早提车，有哪些必买的车载好物啊", "owner_review"),
        ("盲订了零跑A10-观望了4年，一直没下手……", "盲订了，价格如果太高就退了……等待中", "prospect_research"),
        ("喜提零跑A10！顺利把新车开回家啦🥳", "终于提车了！从试驾到下定再到提车", "owner_review"),
        ("零跑A10提车记", "蹲了半年的零跑A10，今天终于提车了！", "owner_review"),
        (
            "寻找南宁零跑销售",
            "想买零跑a10。后续：本周已经订车，感谢某某店销售",
            "owner_review",
        ),
        (
            "零跑A10价格太惊喜，直接心动下单",
            "预算10万，到店后立马就找销售定下来了，期待早日提车",
            "prospect_research",
        ),
    ]
    for title, body, role in cases:
        intent, _ = _map(title, body, role)
        assert intent == INTENT_NO, (title, intent)


def test_marketing_seed_is_no_intent():
    title = "试驾奥迪A4L，纠结还值不值得冲？"
    body = (
        "先说结论：奥迪A4L直降10万。给想买车的朋友提供建议。"
        + ("参数和优缺点总结。" * 20)
    )
    intent, _ = _map(title, body, "prospect_research", polarity="neutral")
    assert intent == INTENT_NO


def test_soft_marketing_seed_is_no_intent():
    title = "樱珞粉小鹏MONA M03价格让我心动"
    body = "完了，现在小鹏MONA M03的价格，我真的忍不住了！ 没有女生能拒绝这台樱珞粉纯电轿跑吧～ 续航"
    intent, reason = _map(title, body, "prospect_research", polarity="positive")
    assert intent == INTENT_NO
    assert "营销" in reason or "种草" in reason or "经销商" in reason


def test_soft_marketing_with_buyer_signal_is_yes():
    title = "樱珞粉好看忍不住了"
    body = "没有女生能拒绝这台车吧，求销售私我询价"
    intent, _ = _map(title, body, "prospect_research", polarity="positive")
    assert intent == INTENT_YES


def test_used_car_and_post_purchase_are_no_intent():
    cases = [
        ("", "真心求够一辆22年帕萨特330豪华\n价格合适直接提", "prospect_research"),
        (
            "个人求购22年及之后的帕萨特330",
            "真实个人求购，车商收购价适当加点",
            "prospect_research",
        ),
        (
            "大家的Q05多钱落地买的，看看我的买亏了吗#启源Q05",
            "大家的Q05多钱落地买的，看看我的买亏了吗",
            "prospect_research",
        ),
        (
            "纠结元UP活力版能不能买？5月新车主实测",
            "作为5月刚提真实车主，不恰饭、不吹不黑",
            "owner_review",
        ),
        (
            "买BYD元UP只花了20分钟 | 给爸整个老头乐",
            "老豆打算增购一部电车，让我去办",
            "prospect_research",
        ),
        (
            "加州湾区Camry 2026 Nightshade OTD",
            "2026丰田凯美瑞 SE Nightshade，在湾区 dealers",
            "prospect_research",
        ),
    ]
    for title, body, role in cases:
        intent, _ = _map(title, body, role, polarity="neutral")
        assert intent == INTENT_NO, (title, intent)


def test_active_buyer_still_yes():
    intent, _ = _map(
        "蹲一个广州小鹏销售",
        "准备买L03，来个靠谱销售私我，还没订",
        "prospect_research",
    )
    assert intent == INTENT_YES


def test_same_samples_flip_between_new_car_and_used_car():
    """同一样例在新车/二手车场景下意向应相反（典型边界）。"""
    used_title = "个人求购22年及之后的帕萨特330"
    used_body = "真实个人求购，车商收购价适当加点，价格合适直接提"
    new_title = "蹲一个广州小鹏销售"
    new_body = "准备买L03，来个靠谱销售私我，还没订"

    used_as_new, _ = _map(used_title, used_body, "prospect_research", scenario_id="new_car")
    used_as_used, _ = _map(used_title, used_body, "prospect_research", scenario_id="used_car")
    assert used_as_new == INTENT_NO
    assert used_as_used == INTENT_YES

    new_as_new, _ = _map(new_title, new_body, "prospect_research", scenario_id="new_car")
    new_as_used, _ = _map(new_title, new_body, "prospect_research", scenario_id="used_car")
    assert new_as_new == INTENT_YES
    assert new_as_used == INTENT_NO


def test_unknown_scenario_is_conservative():
    intent, _ = _map(
        "随便看看",
        "今天天气不错",
        "unknown",
        scenario_id="ev_battery",
    )
    assert intent == INTENT_NO


def test_used_car_retail_buyer_only_boundaries():
    """二手车商零售买车模型：只抓买二手车潜客，排除卖车/已购复盘/车商收车广告/科普。"""
    # 1. 有效买二手车潜客（含置换买二手车、因新车贵转看二手）
    positive_cases = [
        ("坐标武汉预算15万想买21年宝马3系", "求推荐靠谱二手车商，还没定", "prospect_research"),
        ("出自己20年雅阁，置换买一台23年二手宝马3系", "想贴钱置换二手325，武汉有没有现车", "prospect_research"),
        ("4S店新车太贵了，想买二手22年凯美瑞", "预算13万以内，准备下周看车", "prospect_research"),
        ("个人求购22年及之后的帕萨特330", "真实个人求购，车商收购价适当加点", "unknown"),
    ]
    for title, body, role in positive_cases:
        intent, _ = _map(title, body, role, polarity="neutral", scenario_id="used_car")
        assert intent == INTENT_YES, (title, intent)

    # 2. 必须排除：纯个人卖车/出车、已购二手复盘、车商出车/收车广告、避坑科普、纯新车
    negative_cases = [
        ("出个人一手21年宝马325", "自用车急出，无事故无水泡，原版原漆", "prospect_research"),
        ("想把开了3年的雅阁卖了", "帮我估下价，现在卖能值多少", "prospect_research"),
        ("刚提了一台22年二手帕萨特，买亏了吗", "花12万落地买的二手车，求大家看看值不值", "prospect_research"),
        ("去年买的二手思域开了1万公里复盘", "二手车确实香，分享一下用车体验", "owner_review"),
        ("全国高价收车！高价收购各类二手车", "上门评估秒打款，私信发车况", "prospect_research"),
        ("今日新到22年奥迪A4L", "一手精品车源，支持第三方检测，私信看车库", "prospect_research"),
        ("二手车避坑指南，千万别买二手事故车", "分享几个验车技巧，防止踩坑", "unrelated"),
        ("蹲一个广州小鹏销售", "准备买新车，来个靠谱销售私我", "prospect_research"),
    ]
    for title, body, role in negative_cases:
        intent, _ = _map(title, body, role, polarity="neutral", scenario_id="used_car")
        assert intent == INTENT_NO, (title, intent)
