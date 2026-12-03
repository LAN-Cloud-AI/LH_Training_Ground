---
title: LeadsHunter模型训练场
type: overview
status: current
owner: Kaison
updated: 2026-08-01
related:
  - docs/运行手册.md
  - docs/webapp.md
  - review/human_review_schema.md
---
# LeadsHunter模型训练场

**LeadsHunter Model Training Ground** — 小红书帖子级情感 / 线索意向训练场（原 `content_sentiment_lab`），从 LeadsHunter / LH_evaluation_agent 中独立出来的公开仓库。

- **仓库**：[LAN-Cloud-AI/LH_Training_Ground](https://github.com/LAN-Cloud-AI/LH_Training_Ground)
- **关联私有仓**：
  - [LAN-Cloud-AI/leadsHunter](https://github.com/LAN-Cloud-AI/leadsHunter)
  - [LAN-Cloud-AI/LH_evaluation_agent](https://github.com/LAN-Cloud-AI/LH_evaluation_agent)
- **训练场控制台**：https://xhs_agent_test.41box.com （本地 `127.0.0.1:8791`）

方案背景见 leadsHunter 文档 `docs/task16-小红书帖子级情感分析-技术方案.md`。

## 架构：场景（行业）+ 产品案例（SKU）

| 层 | 路径 | 作用 |
|----|------|------|
| **场景 = 行业** | `scenarios/{id}/` | skill / schema / 打标规则；行业差异写在这里 |
| **产品案例 = SKU** | `scenarios/{id}/products/*.yaml` | 本品/竞品/爬取关键词；只换车型不改规则 |

内置场景：

- `new_car`（新车）：排除二手求购、已成交复盘等
- `used_car`（二手车）：二手车商零售买车潜客（含置换买二手车）为有效潜客；排除纯个人卖车/出车、同行/收车广告、已成交复盘及新车蹲销售/提新车

换一款车：复制 `products/mona_l03.yaml` → `products/your_model.yaml`，改品牌/车系/关键词即可，**不必改 skill**。  
新增行业：在控制台爬取页手填场景 ID/中文名，或调用 `POST /api/scenarios/ensure`；也可手动建 `scenarios/{id}/`。

## 能力

1. **crawl**：TikHub 搜索 + `note_detail` → `PostRecord` 本地 JSONL（带 `scenario_id`）
2. **judge**：按场景 skill 初判（`fake` / `deepseek`），intent 按 `scenario_id` 分支
3. **review-queue**：AI 预筛异常，供人审
4. **eval**：对照 seed / 金标
5. **dry-run**：离线演示
6. **webapp**：爬取页最前选场景 → 产品 → 关键词；评论库写入 `scenario_id` / `product_id`

**默认不写**生产 `leads` / `llm_annotations`。

## 快速开始

```bash
cd /Users/i/mycode/LAN-Cloud/LH_Training_Ground   # 或 git clone 后的路径
python3 -m venv .venv && source .venv/bin/activate
pip install -e .
cp .env.example .env   # 配置主服务调用授权 / DeepSeek（勿覆盖生产 agent/.env.local）

csl-lab list-products --scenario new_car
csl-lab dry-run --scenario new_car --product mona_l03
csl-lab eval --scenario new_car --product mona_l03 --provider fake
```

真实爬取（会计费）：

```bash
csl-lab crawl --scenario new_car --product mona_l03
csl-lab crawl --scenario used_car --product your_used_sku
```

Web 控制台：

TikHub 调用统一经过本机主服务 `TIKHUB_GATEWAY_URL`（默认 `http://127.0.0.1:3000`）；`TIKHUB_GATEWAY_TOKEN` 由服务环境注入，与主服务的 `INTERNAL_API_TOKEN` 一致。接口版本、限流、并发和重试由主服务自动管理，训练场不再使用独立 TikHub Token 或手工 RPM。未授权或网关不可用时采集会失败，不会改走收费直连；`--fixture` 仍可离线运行。

```bash
./scripts/run-webapp.sh
# 或 LaunchAgent: com.lh.xhs-agent-test-webapp
```

兼容旧命令：`--scenario mona_l03_new_car` 会映射为 `new_car` + `mona_l03`。

## 如何新增行业

1. UI：爬取页「场景」输入新 ID 或中文名 → 爬取/判断时自动 `ensure` 骨架
2. API：`POST /api/scenarios/ensure`，body `{"scenario_id":"ev_battery","display_name":"动力电池"}`
3. 手写：复制 `scenarios/used_car/`，改 `scenario.yaml` / `skill.md`
4. 意向映射：在 `src/csl_lab/webapp/intent.py` 为新 `scenario_id` 增加分支

## 人审

见 `review/human_review_schema.md`。金标建议落 `gold/new_car/v001/`。

## 同步到生产 Agent（LeadsHunter）

训练场 skill **不会自动**进入生产。正式方案：

1. bump `scenarios/{id}/scenario.yaml` 的 `skill_version`
2. `python scripts/export_skill.py <scenario_id> --target post --out /tmp/xxx.json`
3. 在 `LH_evaluation_agent` 执行 `python scripts/import_skill.py --manifest /tmp/xxx.json`
4. 提交 Agent 仓并在阿里云经 `crawler-launcher` 重建 `agent-api` / `agent-worker`

完整步骤、版本策略、意向映射同步与验证清单见 leadsHunter 文档：

[`docs/训练场skill接入生产-流程.md`](https://github.com/LAN-Cloud-AI/leadsHunter/blob/main/docs/%E8%AE%AD%E7%BB%83%E5%9C%BAskill%E6%8E%A5%E5%85%A5%E7%94%9F%E4%BA%A7-%E6%B5%81%E7%A8%8B.md)
（本地：`/Users/i/myCode/leadsHunter/docs/训练场skill接入生产-流程.md`）

若改了 `src/csl_lab/webapp/intent.py` 启发式，还需手工对齐生产 `agent/src/lh_agent/post_intent.py`。

## 测试

```bash
pytest -q
```
## CI 与候选分支

`main` 是唯一长期分支。GitHub Actions 在 push、PR、手动触发时运行完整 `pytest` 和启动脚本语法检查，按 `pyproject.toml` 缓存 pip 下载；非标签的过时运行可取消，发行标签运行保留。

本项目组件独立于 Earth 产品版本。当前正式版本为 `1.2.0`，对应 Python PEP 440 包版本 `1.2.0`，标签为 `training-ground-v1.2.0`。历史 `training-ground-v1.0.0`、`training-ground-v1.1.0-beta.2` 与 `training-ground-v1.1.0` 标签保持不变，不以当前版本替代历史记录。
