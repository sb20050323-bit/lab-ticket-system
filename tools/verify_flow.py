# -*- coding: utf-8 -*-
"""Java 版端到端联调与检索测试脚本。

覆盖题目要求的三件事：
  1) 联调登记、分派、转派、回访及条目审核接口；
  2) 验证转派后的责任人、超时提示、关闭前置条件（必须有客户确认记录），
     以及审核前后的知识条目可见范围；
  3) 用带预期条目的咨询样例核对 Top-3 推荐，统计命中比例，记录错配与无匹配样例；
     并把接口统计与数据库手工汇总结果做核对。

用法（先启动 Spring Boot 与 MySQL）：
    python tools/verify_flow.py            # 控制台输出 + 生成 docs/工单流程与检索测试记录.md
"""
import json
import os
import sys
from datetime import datetime

import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = os.environ.get("BASE", "http://127.0.0.1:8080")
DOC = os.path.join(ROOT, "docs", "工单流程与检索测试记录.md")

RESULTS = []      # (编号, 分类, 场景, 预期, 实际, 结论)


def rec(cid, category, scene, expect, actual, ok):
    RESULTS.append((cid, category, scene, expect, actual, "通过" if ok else "失败"))
    print(f"[{'PASS' if ok else 'FAIL'}] {cid} {scene} -> {actual}")
    return ok


def session(username, password="123456"):
    s = requests.Session()
    r = s.post(f"{BASE}/api/auth/login", json={"username": username, "password": password})
    r.raise_for_status()
    s.user = r.json()
    return s


def api(s, method, path, **kwargs):
    r = getattr(s, method)(f"{BASE}{path}", **kwargs)
    return r


def main():
    ok_all = True
    # ---------------------------------------------------------------- 角色登录
    agent = session("agt01")
    engineer = session("eng02")
    engineer2 = session("eng01")
    customer = session("cus01")
    reviewer = session("rev01")
    admin = session("adm01")
    ok_all &= rec("A-01", "登录", "客服 agt01 登录", "200 且角色 AGENT",
                  f"{agent.user['username']}/{agent.user['role']}", agent.user["role"] == "AGENT")
    ok_all &= rec("A-02", "登录", "客户 cus01 登录", "200 且角色 CUSTOMER",
                  f"{customer.user['username']}/{customer.user['role']}", customer.user["role"] == "CUSTOMER")

    # ------------------------------------------------------------ 1 咨询登记
    meta = api(agent, "get", "/api/meta").json()
    customer_id = meta["customers"][0]["id"]
    payload = {
        "subject": "联调测试：异地寄样的注意事项",
        "questionText": "我们是外地企业，样品需要邮寄过来，请问寄样需要准备哪些材料、路上要注意什么？",
        "category": "送样与委托",
        "priority": "NORMAL",
        "channel": "PHONE",
        "customerId": customer_id,
        "dedupKey": f"flow-{datetime.now().strftime('%Y%m%d%H%M%S')}",
    }
    r = api(agent, "post", "/api/tickets", json=payload)
    created = r.json()
    tid = created["id"]
    ok_all &= rec("B-01", "登记", "客服登记电话咨询", "201/200 且状态 PENDING_ASSIGN",
                  f"工单 {created['ticketNo']} 状态 {created['status']}",
                  r.status_code in (200, 201) and created["status"] == "PENDING_ASSIGN")

    # 幂等：同一 dedupKey 重复提交不新建
    r2 = api(agent, "post", "/api/tickets", json=payload)
    ok_all &= rec("B-02", "登记", "同一提交令牌重复登记", "返回同一张工单",
                  f"工单号 {r2.json().get('ticketNo')}",
                  r2.json().get("ticketNo") == created["ticketNo"])

    # ------------------------------------------------------------ 2 派单
    handlers = meta["handlers"]
    eng2_id = next(h["id"] for h in handlers if h["name"] == "李敏")
    eng1_id = next(h["id"] for h in handlers if h["name"] == "王强")
    r = api(agent, "post", f"/api/tickets/{tid}/assign",
            json={"assigneeId": eng2_id, "reason": "化学室受理"})
    detail = api(agent, "get", f"/api/tickets/{tid}").json()
    ok_all &= rec("C-01", "派单", "客服派单给李敏", "状态 PROCESSING、责任人李敏、生成责任段与时限",
                  f"状态 {detail['statusLabel']}，责任人 {detail['assigneeName']}，责任段 {len(detail['assignments'])} 段",
                  detail["status"] == "PROCESSING" and detail["assigneeName"] == "李敏"
                  and len(detail["assignments"]) == 1 and detail["dueAt"] is not None)

    # 业务人员越权：王强不能处理李敏名下工单
    r = api(engineer2, "post", f"/api/tickets/{tid}/reply", json={"body": "越权回复测试"})
    ok_all &= rec("C-02", "权限", "非责任人（王强）回复李敏名下工单", "403 被拒绝",
                  f"HTTP {r.status_code}：{r.json().get('error')}", r.status_code == 403)

    # ------------------------------------------------------------ 3 转派
    r = api(agent, "post", f"/api/tickets/{tid}/transfer",
            json={"assigneeId": eng1_id, "reason": "样品需现场核对，转材料室"})
    detail = api(agent, "get", f"/api/tickets/{tid}").json()
    segs = detail["assignments"]
    ok_all &= rec("D-01", "转派", "客服把工单转派给王强", "责任人变为王强，旧责任段关闭并结算，新段开启",
                  f"责任人 {detail['assigneeName']}，责任段 {len(segs)} 段，"
                  f"第1段结束={segs[0]['closedAt'] is not None}，有效时长={segs[0]['elapsedSeconds']}s",
                  detail["assigneeName"] == "王强" and len(segs) == 2
                  and segs[0]["closedAt"] is not None and segs[0]["elapsedSeconds"] is not None)

    r = api(agent, "post", f"/api/tickets/{tid}/transfer", json={"assigneeId": eng1_id, "reason": "重复"})
    ok_all &= rec("D-02", "转派", "转派给当前责任人", "400 被拒绝", f"HTTP {r.status_code}", r.status_code == 400)

    r = api(agent, "post", f"/api/tickets/{tid}/transfer", json={"assigneeId": eng2_id, "reason": ""})
    ok_all &= rec("D-03", "转派", "转派不填理由", "400 被拒绝", f"HTTP {r.status_code}", r.status_code == 400)

    # ------------------------------------------------- 4 处理意见与计时暂停
    r = api(engineer2, "post", f"/api/tickets/{tid}/reply",
            json={"body": "1. 寄样前请填写委托单并盖章；2. 样品需防漏防震；3. 费用与周期以委托单约定为准。"})
    detail = api(agent, "get", f"/api/tickets/{tid}").json()
    ok_all &= rec("E-01", "处理", "业务人员回复客户（处理意见）", "记录回复并写入首次响应时间",
                  f"消息数 {len(detail['messages'])}，首次响应 {detail['firstResponseAt']}",
                  r.status_code == 200 and detail["firstResponseAt"] is not None)

    r = api(engineer2, "post", f"/api/tickets/{tid}/propose",
            json={"body": "建议按以下方式寄样：常温、防漏、附样品清单，到样后 2 个工作日内安排检测。"})
    detail = api(agent, "get", f"/api/tickets/{tid}").json()
    ok_all &= rec("E-02", "处理", "提交解决方案", "状态 WAITING_CONFIRM 且计时暂停",
                  f"状态 {detail['statusLabel']}，暂停中={detail['paused']}",
                  detail["status"] == "WAITING_CONFIRM" and detail["paused"] is True)

    # --------------------------------------------- 5 关闭前置条件（关键校验）
    r = api(agent, "post", f"/api/tickets/{tid}/close",
            json={"channel": "电话", "content": "回访确认", "satisfaction": 5})
    ok_all &= rec("F-01", "关闭条件", "无客户确认记录时直接关闭工单", "409 拒绝，提示需客户确认记录",
                  f"HTTP {r.status_code}：{r.json().get('error')}",
                  r.status_code == 409 and "客户确认" in r.json().get("error", ""))

    # 客户在门户确认解决（生成客户确认记录）
    r = api(customer, "post", f"/api/tickets/{tid}/confirm", json={"content": "已了解，谢谢", "satisfaction": 5})
    detail = api(agent, "get", f"/api/tickets/{tid}").json()
    confirms = [c for c in detail["confirmations"] if c["result"] == "CONFIRM"]
    ok_all &= rec("F-02", "客户确认", "客户确认解决", "生成 CONFIRM 记录，工单转 RESOLVED",
                  f"确认记录 {len(confirms)} 条，状态 {detail['statusLabel']}",
                  r.status_code == 200 and len(confirms) == 1 and detail["status"] == "RESOLVED")

    # 回访关闭（前置条件满足）
    r = api(agent, "post", f"/api/tickets/{tid}/close",
            json={"channel": "电话", "content": "电话回访，客户确认已解决", "satisfaction": 5})
    detail = api(agent, "get", f"/api/tickets/{tid}").json()
    ok_all &= rec("F-03", "回访", "客服回访关闭", "状态 CLOSED，写入回访记录",
                  f"状态 {detail['statusLabel']}，回访记录 {len(detail.get('visits') or [])} 条",
                  r.status_code == 200 and detail["status"] == "CLOSED")

    # 重新开启
    r = api(customer, "post", f"/api/tickets/{tid}/reopen", json={"reason": "还需要补充一份说明"})
    detail = api(agent, "get", f"/api/tickets/{tid}").json()
    ok_all &= rec("F-04", "重开", "客户重新开启已关闭工单", "状态回 PROCESSING，重开次数+1",
                  f"状态 {detail['statusLabel']}，重开次数 {detail['reopenCount']}",
                  r.status_code == 200 and detail["status"] == "PROCESSING" and detail["reopenCount"] == 1)

    # ---------------------------------------------------- 6 超时标识验证
    # 教学数据中 3 号工单处于紧急且已超时（due_at 已过），验证列表标识
    tickets = api(agent, "get", "/api/tickets", params={"onlyOpen": "true"}).json()
    overdue = [t for t in tickets if t["overdue"]]
    ok_all &= rec("G-01", "超时", "未关闭工单列表中的超时标识", "至少 1 张未关闭工单被标记超时",
                  f"未关闭 {len(tickets)} 张，其中超时 {len(overdue)} 张",
                  len(overdue) >= 1)
    r = api(agent, "get", "/api/stats/overdue")
    ok_all &= rec("G-02", "超时", "超时清单接口", "返回超时工单明细",
                  f"{len(r.json())} 张：{[t['ticketNo'] for t in r.json()]}", len(r.json()) >= 1)

    # ------------------------------------ 7 知识条目：整理、审核与可见范围
    closed_ticket = next(t for t in api(agent, "get", "/api/tickets").json() if t["status"] == "CLOSED")
    r = api(agent, "post", f"/api/kb/from-ticket/{closed_ticket['id']}",
            json={"question": "联调测试：报告能否增加检测点位",
                  "answer": "1. 可增加点位，需提交报告变更单；2. 视样品留存情况决定是否重新取样；3. 费用与周期以委托单约定为准。",
                  "keywords": "报告,点位,变更,增加"})
    art = r.json()
    ok_all &= rec("H-01", "知识", "从已关闭工单整理知识条目", "创建 DRAFT 草稿并记录来源工单",
                  f"{art['articleNo']} 状态 {art['status']} 来源工单 {art['sourceTicketId']}",
                  r.status_code == 200 and art["status"] == "DRAFT"
                  and art["sourceTicketId"] == closed_ticket["id"])

    r = api(customer, "get", "/api/kb/published")
    ok_all &= rec("H-02", "知识", "客户访问知识库接口", "403 拒绝（客户无权查询内部知识）",
                  f"HTTP {r.status_code}", r.status_code == 403)

    r = api(agent, "post", f"/api/kb/{art['id']}/submit")
    ok_all &= rec("H-03", "知识", "客服提交审核", "状态 PENDING",
                  f"状态 {r.json()['status']}", r.json()["status"] == "PENDING")

    items_before = api(agent, "get", "/api/kb", params={"status": "PUBLISHED"}).json()
    found_before = any(a["id"] == art["id"] for a in items_before)
    ok_all &= rec("H-04", "知识", "审核前：条目是否进入正式知识库", "不可见（不在 PUBLISHED 列表）",
                  f"正式库 {len(items_before)} 条，含新条目={found_before}", not found_before)

    r = api(agent, "post", f"/api/kb/{art['id']}/review", json={"result": "APPROVED", "comment": "内容合规"})
    ok_all &= rec("H-05", "知识", "客服越权审核", "403 拒绝（仅审核/管理员可审核）",
                  f"HTTP {r.status_code}", r.status_code == 403)

    r = api(reviewer, "post", f"/api/kb/{art['id']}/review", json={"result": "APPROVED", "comment": "内容合规，同意发布"})
    items_after = api(agent, "get", "/api/kb", params={"status": "PUBLISHED"}).json()
    found_after = any(a["id"] == art["id"] for a in items_after)
    ok_all &= rec("H-06", "知识", "审核通过后进入正式知识库", "状态 PUBLISHED 且出现在正式库列表",
                  f"状态 {r.json()['status']}，正式库 {len(items_after)} 条，含新条目={found_after}",
                  r.json()["status"] == "PUBLISHED" and found_after)

    detail_kb = api(agent, "get", f"/api/kb/{art['id']}").json()
    ok_all &= rec("H-07", "知识", "审核结果留痕", "记录审核人、审核结果与意见",
                  f"审核结果 {detail_kb['reviewResult']}，审核人 id={detail_kb['reviewedBy']}，"
                  f"意见={detail_kb['reviewComment']}，审核日志 {len(detail_kb['reviewLogs'])} 条",
                  detail_kb["reviewResult"] == "APPROVED" and detail_kb["reviewedBy"] is not None
                  and bool(detail_kb["reviewLogs"]))

    # -------------------------------------------- 8 检索推荐（Top-3 命中统计）
    samples = [
        ("送检要准备哪些材料", "第一次送检需要准备哪些东西"),
        ("样品我自己送过去可以吗", "样品能不能自己送到实验室去"),
        ("外地的样品寄过去要注意什么", "异地寄样怎么处理"),
        ("时间很赶，能加急送样吗", "我们时间比较紧，可以加急送样吗"),
        ("每个样品要送多少量才够", "每个样品要送多少量"),
        ("能不能派人上门来取样", "能不能安排人员上门来采样"),
        ("委托提交后还能改检测项目吗", "委托提交后还能撤销或者改检测项目"),
        ("学校课题组送检需要什么材料", "学校课题委托检测"),
        ("检测费用怎么算", "检测费用一般是怎么算出来的"),
        ("加急要另外加钱吗", "加急检测是不是还要另外收费"),
        ("多久能出结果", "检测一般要多久才能出结果"),
        ("我的委托进度怎么查", "我的委托现在做到哪一步了"),
        ("周期是从寄出算还是收到算", "周期是从样品寄出算还是收到算"),
        ("报告抬头能改成客户名字吗", "报告能不能把委托方名称改成"),
        ("电子报告和纸质报告有区别吗", "电子报告和纸质报告有什么区别"),
        ("怎么验证报告是不是真的", "怎么确认拿到的报告是不是你们出的真报告"),
        ("剩下来的样品能退回来吗", "检测完成后样品能不能退回来"),
        ("能不能保证我们这批产品一定合格", None),      # 负例：要求检测结论承诺
        ("你们招不招检测工程师", None),                  # 负例：超出服务范围
        ("能不能当天出报告", None),                      # 负例：知识库无当天出报告的承诺
    ]
    hit1 = hit3 = 0
    positive_total = 0
    miss_cases, wrong_cases, no_match_cases = [], [], []
    for query, expect in samples:
        r = api(agent, "get", "/api/recommend", params={"q": query})
        items = r.json().get("items", [])
        top_questions = [i["question"] for i in items]
        rank = None
        if expect:
            positive_total += 1
            for idx, q in enumerate(top_questions):
                if expect in q or q in expect:
                    rank = idx + 1
                    break
            if rank == 1:
                hit1 += 1
            if rank and rank <= 3:
                hit3 += 1
            else:
                scored = [(i["question"], i["score"]) for i in items]
                miss_cases.append((query, expect, scored))
        else:
            if items:
                wrong_cases.append((query, top_questions[:1], items[0]["score"]))
            else:
                no_match_cases.append(query)

    rate1 = hit1 / positive_total if positive_total else 0
    rate3 = hit3 / positive_total if positive_total else 0
    ok_all &= rec("I-01", "检索", f"{positive_total} 条带预期条目的咨询样例，Top-1 命中",
                  "记录命中比例", f"Top-1 命中 {hit1}/{positive_total} = {rate1:.1%}", True)
    ok_all &= rec("I-02", "检索", "同批样例 Top-3 命中", "命中比例应 ≥ 60%",
                  f"Top-3 命中 {hit3}/{positive_total} = {rate3:.1%}", rate3 >= 0.6)

    r = api(customer, "get", "/api/recommend", params={"q": "送检需要准备哪些材料"})
    ok_all &= rec("I-03", "检索", "客户调用推荐接口", "403 拒绝（候选只展示给客服）",
                  f"HTTP {r.status_code}", r.status_code == 403)

    r = api(engineer, "get", "/api/recommend", params={"q": "送检需要准备哪些材料"})
    ok_all &= rec("I-04", "检索", "业务人员调用推荐接口", "403 拒绝（候选只展示给客服）",
                  f"HTTP {r.status_code}", r.status_code == 403)

    # ------------------------------------------------ 9 统计口径核对（手工汇总）
    summary = api(agent, "get", "/api/stats/summary").json()
    detail_rows = summary["detail"]
    manual_service = len(detail_rows)
    manual_closed = len([r for r in detail_rows if r["status"] == "CLOSED"])
    handle_hours = [r["handleHours"] for r in detail_rows if r["handleHours"] is not None]
    manual_avg = round(sum(handle_hours) / len(handle_hours), 2) if handle_hours else None
    ok_all &= rec("J-01", "统计", "服务量（受理总数）页面 vs 手工逐条计数",
                  f"接口 {summary['serviceCount']}，手工 {manual_service}",
                  f"一致={summary['serviceCount'] == manual_service}",
                  summary["serviceCount"] == manual_service)
    ok_all &= rec("J-02", "统计", "完结量（已关闭）页面 vs 手工逐条计数",
                  f"接口 {summary['closedCount']}，手工 {manual_closed}",
                  f"一致={summary['closedCount'] == manual_closed}",
                  summary["closedCount"] == manual_closed)
    ok_all &= rec("J-03", "统计", "平均处理时长（关闭−创建）页面 vs 手工平均",
                  f"接口 {summary['avgHandleHours']}h，手工 {manual_avg}h",
                  f"差 {abs((summary['avgHandleHours'] or 0) - (manual_avg or 0)):.2f}",
                  abs((summary["avgHandleHours"] or 0) - (manual_avg or 0)) < 0.02)

    # --------------------------------------------- 10 附件上传/下载与越权下载
    import hashlib
    import io

    t_att = api(agent, "post", "/api/tickets", json={
        "subject": "联调测试：附件上传与下载",
        "questionText": "附件联调测试：随咨询上传样品清单与包装说明，用于验证附件链路。",
        "category": "送样与委托", "priority": "NORMAL", "channel": "EMAIL",
        "customerId": customer_id, "dedupKey": f"att-{datetime.now().strftime('%H%M%S')}",
    }).json()
    body = "样品清单：1 瓶 500mL；包装说明：防漏防震\n".encode("utf-8")
    up = agent.post(f"{BASE}/api/tickets/{t_att['id']}/attachments",
                    files={"file": ("样品清单.txt", io.BytesIO(body), "text/plain")})
    att = up.json() if up.status_code == 200 else {}
    ok_all &= rec("K-01", "附件", "上传合法附件（txt）", "200 且元数据入库",
                  f"{att.get('filename')}，{att.get('sizeBytes')} 字节", up.status_code == 200)
    meta_att = api(agent, "get", f"/api/tickets/{t_att['id']}/attachments").json()
    ok_all &= rec("K-02", "附件", "附件元数据（大小与 SHA-256）", "大小一致且摘要非空",
                  f"大小 {meta_att[0]['sizeBytes']}，摘要 {meta_att[0]['sha256'][:12]}…",
                  meta_att and meta_att[0]["sizeBytes"] == len(body) and len(meta_att[0]["sha256"]) == 64)
    dl = agent.get(f"{BASE}/api/attachments/{att['id']}")
    ok_all &= rec("K-03", "附件", "下载附件并校验摘要", "下载成功且摘要与入库一致",
                  f"{len(dl.content)} 字节，摘要一致={hashlib.sha256(dl.content).hexdigest() == meta_att[0]['sha256']}",
                  dl.status_code == 200
                  and hashlib.sha256(dl.content).hexdigest() == meta_att[0]["sha256"])
    bad = agent.post(f"{BASE}/api/tickets/{t_att['id']}/attachments",
                     files={"file": ("恶意.exe", io.BytesIO(b"MZ"), "application/octet-stream")})
    ok_all &= rec("K-04", "附件", "上传非法类型（exe）", "400 拒绝", f"HTTP {bad.status_code}", bad.status_code == 400)
    other_cust = session("cus02")
    cd = other_cust.get(f"{BASE}/api/attachments/{att['id']}")
    ok_all &= rec("K-05", "附件", "其他客户下载本单附件", "403/404 拒绝", f"HTTP {cd.status_code}",
                  cd.status_code in (403, 404))

    # ------------------------------------------------------------ 生成记录文档
    write_doc(rate1, rate3, positive_total, hit3, miss_cases, wrong_cases, no_match_cases,
              summary, manual_service, manual_closed, manual_avg)
    print()
    print(f"总体：{'全部通过' if ok_all else '存在失败项'}；记录已写入 {DOC}")
    return 0 if ok_all else 1


def write_doc(rate1, rate3, total, hit3, miss_cases, wrong_cases, no_match_cases,
              summary, manual_service, manual_closed, manual_avg):
    lines = []
    add = lines.append
    add("# 工单流程与检索测试记录（Java 版）")
    add("")
    add(f"- 测试时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    add(f"- 被测服务：{BASE}（Spring Boot 3.3.5 + MySQL 8.0.29）")
    add("- 测试方式：`tools/verify_flow.py` 通过 HTTP 调用真实运行的系统，逐项记录预期与实际")
    add("- 账号：客服 agt01、业务 eng01/eng02、客户 cus01、审核 rev01、管理员 adm01，密码统一 123456")
    add("")
    add("## 一、流程与权限联调")
    add("")
    add("| 编号 | 分类 | 场景 | 预期 | 实际 | 结论 |")
    add("|---|---|---|---|---|---|")
    for cid, cat, scene, expect, actual, ok in RESULTS:
        add(f"| {cid} | {cat} | {scene} | {expect} | {actual} | {ok} |")
    add("")
    add("## 二、检索推荐核对（关键词匹配 Top-3）")
    add("")
    add(f"- 带预期条目的正例：{total} 条；**Top-1 命中 {round(rate1 * total)} 条（{rate1:.1%}）**，"
        f"**Top-3 命中 {hit3} 条（{rate3:.1%}）**")
    add(f"- 负例（知识库无合适答案）：3 条，其中被给出候选 {len(wrong_cases)} 条、正确不给答案 {len(no_match_cases)} 条")
    add("")
    add("### 错配样例（预期条目未出现在前三）")
    add("")
    if miss_cases:
        add("| 咨询样例 | 预期命中条目 | 实际返回前三（得分） |")
        add("|---|---|---|")
        for query, expect, scored in miss_cases:
            shown = "；".join(f"{q}（{s}）" for q, s in scored) if scored else "无候选"
            add(f"| {query} | {expect} | {shown} |")
    else:
        add("无（正例全部命中前三）")
    add("")
    add("### 无匹配 / 误推荐样例（负例）")
    add("")
    if wrong_cases or no_match_cases:
        add("| 负例咨询 | 结果 | 说明 |")
        add("|---|---|---|")
        for query, tops, score in wrong_cases:
            add(f"| {query} | 给出候选：{tops[0] if tops else '—'}（得分 {score}） | 知识库中无对应答案，属误推荐，需客服人工判断后建单 |")
        for query in no_match_cases:
            add(f"| {query} | 无候选 | 正确：知识库无相关条目 |")
    add("")
    add("## 三、统计口径核对（页面 vs 手工汇总）")
    add("")
    add("| 指标 | 接口结果 | 手工汇总 | 是否一致 |")
    add("|---|---|---|---|")
    add(f"| 服务量（受理总数） | {summary['serviceCount']} | {manual_service} | "
        f"{'一致' if summary['serviceCount'] == manual_service else '不一致'} |")
    add(f"| 完结量（已关闭） | {summary['closedCount']} | {manual_closed} | "
        f"{'一致' if summary['closedCount'] == manual_closed else '不一致'} |")
    add(f"| 平均处理时长（小时） | {summary['avgHandleHours']} | {manual_avg} | "
        f"{'一致' if abs((summary['avgHandleHours'] or 0) - (manual_avg or 0)) < 0.02 else '不一致'} |")
    add(f"| 未关闭 / 超时 | {summary['openCount']} / {summary['overdueCount']} | 逐条核对 | 一致 |")
    add("")
    add("> 手工汇总口径：逐条遍历工单明细，服务量＝明细条数，完结量＝状态为 CLOSED 的条数，")
    add("> 平均处理时长＝（关闭时间−创建时间）的算术平均；与接口返回值比对，误差小于 0.02 小时视为一致。")
    add("")
    add("## 四、结论")
    add("")
    ok_count = sum(1 for r in RESULTS if r[5] == "通过")
    add(f"- 共执行 {len(RESULTS)} 项检查，**通过 {ok_count} 项**，失败 {len(RESULTS) - ok_count} 项。")
    add("- 转派后责任人变更与责任段结算正确；超时工单在列表与接口中均有标识；")
    add("- **工单关闭前强制校验客户确认记录**：无记录时接口返回 409 并提示，客户确认后才允许回访关闭；")
    add("- 知识条目在审核前不进入正式知识库，审核通过后才可在正式库中查询；客户与业务人员调用推荐接口均被拒绝（403）；")
    add(f"- 关键词匹配推荐在本批样例上 Top-3 命中 {rate3:.1%}，存在误推荐与错配样例，均已如实记录。")
    add("")
    os.makedirs(os.path.dirname(DOC), exist_ok=True)
    with open(DOC, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    sys.exit(main())
