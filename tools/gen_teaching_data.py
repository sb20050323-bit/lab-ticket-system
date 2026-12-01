# -*- coding: utf-8 -*-
"""生成教学数据脚本 sql/02-teaching-data.sql。

数据来源声明：全部为作者人工编写的教学模拟数据，不含任何真实客户信息。
脚本运行后库中的内容与论文/测试记录中的统计口径一致。

用法：
    python tools/gen_teaching_data.py
"""
import hashlib
import json
import os
from datetime import datetime, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FAQ = os.path.join(ROOT, "data", "faq.json")
OUT = os.path.join(ROOT, "sql", "02-teaching-data.sql")

# 演示口令统一 123456 的 BCrypt 散列（bcrypt cost=10，由开发时生成，登录处由 Spring Security 校验）
PWD_HASH = "$2b$10$02t3cNKWdNKMb8yvE5ZWIOTAHtszT5E2yS.12yg/UL3qzDuRz6mge"

NOW = datetime(2026, 12, 1, 10, 0, 0)      # 固定基准时间，保证脚本可重复生成同样的数据


def q(v):
    """SQL 字符串转义。"""
    if v is None:
        return "NULL"
    return "'" + str(v).replace("\\", "\\\\").replace("'", "''") + "'"


def ts(dt):
    return q(dt.strftime("%Y-%m-%d %H:%M:%S"))


def ago(hours=0.0, minutes=0.0):
    return NOW - timedelta(hours=hours, minutes=minutes)


lines = []
add = lines.append

add("-- =====================================================================")
add("-- 教学数据脚本（作者人工编写，非真实企业数据）")
add("-- 账号：adm01 / agt01 agt02 / eng01 eng02 eng03 / rev01 / cus01~cus04，口令统一 123456")
add("-- =====================================================================")
add("USE ticketdb;")
add("SET NAMES utf8mb4;")
add("")
add("-- 清空业务数据（可重复执行）")
for t in ("audit_log", "kb_review_logs", "kb_articles", "attachments", "ticket_visits",
          "ticket_confirmations", "ticket_messages", "ticket_assignments", "tickets",
          "customers", "users", "sla_policies", "counters"):
    add(f"DELETE FROM {t};")
add("ALTER TABLE users AUTO_INCREMENT = 1;")
add("ALTER TABLE customers AUTO_INCREMENT = 1;")
add("ALTER TABLE tickets AUTO_INCREMENT = 1;")
add("ALTER TABLE ticket_assignments AUTO_INCREMENT = 1;")
add("ALTER TABLE ticket_messages AUTO_INCREMENT = 1;")
add("ALTER TABLE ticket_confirmations AUTO_INCREMENT = 1;")
add("ALTER TABLE ticket_visits AUTO_INCREMENT = 1;")
add("ALTER TABLE kb_articles AUTO_INCREMENT = 1;")
add("")

# ------------------------------------------------------------------ 用户
add("-- ---------------------------------------------------------------- 用户（11 个）")
users = [
    (1, "adm01", "系统管理员", "ADMIN", "信息科", "13800000000", "adm01@example.org"),
    (2, "agt01", "张丽", "AGENT", "客户服务部", "13800000001", "agt01@example.org"),
    (3, "agt02", "周敏", "AGENT", "客户服务部", "13800000002", "agt02@example.org"),
    (4, "eng01", "王强", "ENGINEER", "材料检测室", "13800000011", "eng01@example.org"),
    (5, "eng02", "李敏", "ENGINEER", "化学分析室", "13800000012", "eng02@example.org"),
    (6, "eng03", "陈磊", "ENGINEER", "微生物检测室", "13800000013", "eng03@example.org"),
    (7, "rev01", "刘洋", "REVIEWER", "技术负责人", "13800000021", "rev01@example.org"),
    (8, "cus01", "赵工", "CUSTOMER", "华东精密制造有限公司", "13900000001", "cus01@example.com"),
    (9, "cus02", "钱主任", "CUSTOMER", "市食品药品检验研究院", "13900000002", "cus02@example.com"),
    (10, "cus03", "孙老师", "CUSTOMER", "某高校材料科学与工程学院", "13900000003", "cus03@example.com"),
    (11, "cus04", "李经理", "CUSTOMER", "康泰医疗器械股份有限公司", "13900000004", "cus04@example.com"),
]
add("INSERT INTO users (id, username, password_hash, name, role, dept, phone, email, active, created_at) VALUES")
rows = []
for uid, uname, name, role, dept, phone, email in users:
    rows.append(f"  ({uid}, {q(uname)}, {q(PWD_HASH)}, {q(name)}, {q(role)}, {q(dept)}, {q(phone)}, {q(email)}, 1, {ts(ago(hours=720))})")
add(",\n".join(rows) + ";")
add("")

# ------------------------------------------------------------------ 客户
add("-- ---------------------------------------------------------------- 客户档案（4 家）")
customers = [
    (1, 8, "华东精密制造有限公司", "赵工", "13900000001", "cus01@example.com", "某市高新区产业园 3 号楼", "企业"),
    (2, 9, "市食品药品检验研究院", "钱主任", "13900000002", "cus02@example.com", "某市人民路 88 号", "监管"),
    (3, 10, "某高校材料科学与工程学院", "孙老师", "13900000003", "cus03@example.com", "某市大学城 1 号", "高校"),
    (4, 11, "康泰医疗器械股份有限公司", "李经理", "13900000004", "cus04@example.com", "某市经济开发区 12 号", "企业"),
]
add("INSERT INTO customers (id, user_id, org_name, contact_name, phone, email, address, org_type, created_at) VALUES")
rows = [f"  ({cid}, {uid}, {q(org)}, {q(contact)}, {q(phone)}, {q(email)}, {q(addr)}, {q(otype)}, {ts(ago(hours=720))})"
        for cid, uid, org, contact, phone, email, addr, otype in customers]
add(",\n".join(rows) + ";")
add("")

# --------------------------------------------------------------- 服务时限
add("-- ------------------------------------------------------ 服务时限策略（教学数据）")
add("INSERT INTO sla_policies (priority, first_response_hours, resolve_hours, description) VALUES")
add("  ('URGENT', 1.0, 8.0, '紧急：影响送检或出证进度'),")
add("  ('NORMAL', 4.0, 24.0, '普通：常规业务咨询'),")
add("  ('LOW', 8.0, 48.0, '低：一般性了解、资料索取');")
add("")

# ------------------------------------------------------------------ 工单
# (id, no, subject, question, category, priority, channel, customer, contact, status,
#  assignee, created_by, created_ago_h, due_offset_h, resolved_ago_h, closed_ago_h,
#  first_resp_ago_h, reopen_count, satisfaction, close_reason)
tickets = [
    (1, "LT202612010001", "异地寄样需要注意什么",
     "我们单位在外地，样品需要邮寄过来，寄送时要注意哪些事项，需不需要提前联系业务人员？",
     "送样与委托", "NORMAL", "WEB", 1, "赵工", "PENDING_ASSIGN",
     None, 8, 3, None, None, None, None, 0, None, ""),
    (2, "LT202612010002", "委托单能否补录检测方法",
     "上周提交的委托单漏填了检测方法，能否补录，补录后是否影响已排的进度？",
     "资料与材料", "NORMAL", "PHONE", 2, "钱主任", "PROCESSING",
     5, 2, 6, 18, None, None, 4, 0, None, ""),
    (3, "LT202612010003", "样品量不足能否先出部分结果",
     "样品只剩一半量，能否先出一半项目的检测结果，剩余项目后续补样？",
     "样品保存与处置", "URGENT", "EMAIL", 4, "李经理", "PROCESSING",
     4, 11, 30, -6, None, None, 24, 0, None, ""),
    (4, "LT202612010004", "报告能否增加检测点位",
     "已出具的报告能否增加两个检测点位？需要重新取样吗？",
     "报告与结论", "NORMAL", "WEB", 3, "孙老师", "WAITING_CUSTOMER",
     6, 10, 10, 9, None, None, None, 0, None, ""),
    (5, "LT202612010005", "加急检测能否当天出结果",
     "我们下周要投标，样品今天能送到，加急检测能否当天出结果？",
     "周期与进度", "URGENT", "WEB", 1, "赵工", "WAITING_CONFIRM",
     4, 8, 12, 11, None, None, 3, 0, None, ""),
    (6, "LT202612010006", "首次送样需要准备哪些材料",
     "我们第一次送样，需要准备哪些材料？营业执照复印件要不要？",
     "资料与材料", "NORMAL", "WEB", 2, "钱主任", "RESOLVED",
     5, 9, 26, 25, 8, None, 10, 0, 5, ""),
    (7, "LT202612010007", "电子报告与纸质报告有何区别",
     "电子报告和纸质报告效力一样吗？客户要求纸质版怎么办？",
     "报告与结论", "LOW", "WEB", 1, "赵工", "CLOSED",
     4, 8, 72, 70, 30, 20, 40, 0, 5, "客户确认解决，回访关闭（已收到纸质报告）"),
    (8, "LT202612010008", "检测方法标准版本更新如何执行",
     "我们委托的项目在新版标准发布后如何执行？旧版报告还有效吗？",
     "方法标准", "NORMAL", "PHONE", 3, "孙老师", "PROCESSING",
     6, 2, 96, 40, None, None, 90, 1, None, ""),
    (9, "LT202612010009", "复检如何申请",
     "如果对结果有疑问，复检怎么申请，需要额外提交什么材料？",
     "其他咨询", "NORMAL", "WEB", 4, "李经理", "CLOSED",
     5, 11, 50, 45, 20, 12, 24, 0, 4, "客户确认解决，回访关闭"),
    (10, "LT202612010010", "样品保存条件与运输温度",
     "样品需要冷藏运输吗？如果路上温度超标还能测吗？",
     "样品保存与处置", "NORMAL", "WEB", 2, "钱主任", "WAITING_CONFIRM",
     5, 9, 48, 40, None, None, 30, 0, None, ""),
    (11, "LT202612010011", "能否开具资质证明用于投标",
     "投标需要资质证明文件，能否提供？需要走什么流程？",
     "资质与认可", "NORMAL", "EMAIL", 3, "孙老师", "CLOSED",
     4, 2, 120, 110, 60, 50, 100, 0, 5, "客户确认解决，回访关闭"),
    (12, "LT202612010012", "咨询检测项目清单",
     "想问一下你们能做哪些检测项目？", "其他咨询", "LOW", "WEB", 4, "李经理", "CLOSED",
     None, 11, 20, None, None, 18, None, 0, None, "作废：客户已通过知识库自助解决"),
]

add("-- ---------------------------------------------------------------- 工单（12 张，覆盖全部状态）")
add("INSERT INTO tickets (id, ticket_no, subject, question_text, category, priority, channel, customer_id,")
add("  contact_name, contact_phone, status, assignee_id, created_by, created_at, updated_at, due_at,")
add("  paused_seconds, pause_started_at, accepted_at, first_response_at, proposed_at, resolved_at,")
add("  closed_at, closed_by, close_reason, reopen_count, satisfaction, dedup_key) VALUES")
rows = []
for (tid, no, subj, question, cat, prio, chan, cust, contact, status, assignee, creator,
     created_h, due_off, resolved_h, closed_h, first_h, reopen, satisf, close_reason) in tickets:
    created = ago(hours=created_h)
    due = created + timedelta(hours=(24 if prio == "NORMAL" else (8 if prio == "URGENT" else 48)))
    if due_off is not None:
        due = NOW + timedelta(hours=due_off)
    paused = 0
    pause_started = "NULL"
    if status in ("WAITING_CUSTOMER", "WAITING_CONFIRM"):
        paused = 1800
        pause_started = ts(ago(hours=1))
    first_resp = ts(ago(hours=first_h)) if first_h is not None else "NULL"
    accepted = ts(ago(hours=max(0, created_h - 1))) if assignee else "NULL"
    proposed = ts(ago(hours=3)) if status in ("WAITING_CONFIRM",) else "NULL"
    resolved = ts(ago(hours=resolved_h)) if resolved_h is not None else "NULL"
    closed = ts(ago(hours=closed_h)) if closed_h is not None else "NULL"
    closed_by = 2 if closed_h is not None else "NULL"
    rows.append(
        f"  ({tid}, {q(no)}, {q(subj)}, {q(question)}, {q(cat)}, {q(prio)}, {q(chan)}, {cust}, "
        f"{q(contact)}, {q('1390000000' + str(cust))}, {q(status)}, "
        f"{assignee if assignee else 'NULL'}, {creator}, {ts(created)}, {ts(ago(hours=max(0, created_h - 1)))}, "
        f"{ts(due)}, {paused}, {pause_started}, {accepted}, {first_resp}, {proposed}, {resolved}, "
        f"{closed}, {closed_by}, {q(close_reason)}, {reopen}, "
        f"{satisf if satisf is not None else 'NULL'}, NULL)")
add(",\n".join(rows) + ";")
add("")

# --------------------------------------------------------------- 责任段
add("-- ----------------------------------------------- 责任段（派单/转派，含超时与转派）")
segs = [
    # ticket, seq, from, to, reason, by, start_h, due_h, closed_h, elapsed_s, overdue
    (2, 1, None, 5, "首次派单：化学室处理", 2, 5, 19, None, None, 0),
    (3, 1, None, 5, "首次派单", 2, 28, 20, 20, 28800, 1),
    (3, 2, 5, 4, "转派：样品量需现场确认，转材料室", 2, 18, 6, None, None, 0),
    (4, 1, None, 6, "首次派单", 2, 9, 33, None, None, 0),
    (5, 1, None, 4, "首次派单：紧急", 2, 11, 3, None, None, 0),
    (6, 1, None, 5, "首次派单", 2, 25, 23, 8, 61200, 0),
    (7, 1, None, 4, "首次派单", 2, 70, 22, 30, 144000, 0),
    (8, 1, None, 6, "首次派单", 2, 94, 70, 60, 122400, 0),
    (8, 2, 6, 6, "重新开启：客户表示旧版报告仍需说明", 2, 40, 16, None, None, 0),
    (9, 1, None, 5, "首次派单", 2, 45, 3, 20, 90000, 0),
    (10, 1, None, 5, "首次派单", 2, 46, 22, None, None, 0),
    (11, 1, None, 4, "首次派单", 3, 110, 62, 60, 180000, 0),
]
add("INSERT INTO ticket_assignments (ticket_id, seq, from_user_id, to_user_id, reason, assigned_by,")
add("  assigned_at, due_at, closed_at, elapsed_seconds, overdue) VALUES")
rows = []
for (tid, seq, frm, to, reason, by, start_h, due_h, closed_h, elapsed, overdue) in segs:
    closed = ts(ago(hours=closed_h)) if closed_h is not None else "NULL"
    elapsed_sql = str(elapsed) if elapsed is not None else "NULL"
    rows.append(f"  ({tid}, {seq}, {frm if frm else 'NULL'}, {to}, {q(reason)}, {by}, "
                f"{ts(ago(hours=start_h))}, {ts(NOW + timedelta(hours=due_h) if due_h < 0 else ago(hours=due_h))}, "
                f"{closed}, {elapsed_sql}, {overdue})")
add(",\n".join(rows) + ";")
add("")

# --------------------------------------------------------------- 处理意见
add("-- ------------------------------------------------- 处理意见 / 客户沟通记录")
messages = [
    (1, 8, "CUSTOMER", "SUPPLEMENT", "CUSTOMER", "我们单位在外地，样品需要邮寄过来，寄送时要注意哪些事项？", 3),
    (2, 2, "AGENT", "NOTE", "INTERNAL", "【电话登记】客户来电询问委托单补录检测方法", 6),
    (2, 5, "ENGINEER", "REPLY", "CUSTOMER", "可以在委托单变更页补录方法，补录后不影响已排定的检测顺序，但需重新确认方法依据。", 4),
    (3, 11, "CUSTOMER", "SUPPLEMENT", "CUSTOMER", "样品只剩一半量，能否先出一半项目的检测结果？", 30),
    (3, 2, "AGENT", "NOTE", "INTERNAL", "客户要求紧急，已标记为紧急并催办", 29),
    (3, 5, "ENGINEER", "REPLY", "CUSTOMER", "该问题涉及样品量确认，需要材料室现场核对后答复。", 24),
    (4, 10, "CUSTOMER", "SUPPLEMENT", "CUSTOMER", "已出具的报告能否增加两个检测点位？", 10),
    (4, 2, "AGENT", "SUPPLEMENT", "CUSTOMER", "【需要补充】请提供原报告编号与需要增加的检测点位清单", 5),
    (5, 8, "CUSTOMER", "SUPPLEMENT", "CUSTOMER", "加急检测能否当天出结果？下周要投标。", 12),
    (5, 4, "ENGINEER", "PROPOSAL", "CUSTOMER",
     "1. 当天出结果通常不可行，需按方法要求的检测时长安排；2. 可申请加急排期，具体周期由业务人员与您确认后告知；3. 如需先行提供部分项目结果，请补充项目清单。", 3),
    (6, 9, "CUSTOMER", "SUPPLEMENT", "CUSTOMER", "我们第一次送样，需要准备哪些材料？", 26),
    (6, 5, "ENGINEER", "REPLY", "CUSTOMER",
     "1. 填写委托单并盖章；2. 提供样品清单与检测项目；3. 营业执照复印件按委托要求提交；4. 特殊样品请提前沟通。", 10),
    (6, 9, "CUSTOMER", "CONFIRM", "CUSTOMER", "【客户确认解决】已经明白了，谢谢", 8),
    (7, 8, "CUSTOMER", "SUPPLEMENT", "CUSTOMER", "电子报告和纸质报告效力一样吗？", 72),
    (7, 4, "ENGINEER", "REPLY", "CUSTOMER",
     "1. 电子报告经电子签章后与纸质报告具备同等效力；2. 需要纸质版可在委托时提出；3. 报告真伪可通过报告编号核验。", 40),
    (7, 8, "CUSTOMER", "CONFIRM", "CUSTOMER", "【客户确认解决】已收到纸质报告", 30),
    (8, 2, "AGENT", "NOTE", "INTERNAL", "【电话登记】客户询问标准版本执行问题", 96),
    (8, 6, "ENGINEER", "REPLY", "CUSTOMER",
     "1. 按委托时约定的方法标准版本执行；2. 新版标准发布后新委托按新版执行；3. 旧版报告在其约定范围内继续有效。", 90),
    (8, 10, "CUSTOMER", "CONFIRM", "CUSTOMER", "【客户确认解决】明白了", 62),
    (9, 11, "CUSTOMER", "SUPPLEMENT", "CUSTOMER", "复检怎么申请？", 45),
    (9, 5, "ENGINEER", "REPLY", "CUSTOMER", "1. 提交复检申请并说明理由；2. 提供原报告编号；3. 复检费用与周期以委托约定为准。", 24),
    (9, 11, "CUSTOMER", "CONFIRM", "CUSTOMER", "【客户确认解决】谢谢", 20),
    (10, 9, "CUSTOMER", "SUPPLEMENT", "CUSTOMER", "样品需要冷藏运输吗？", 48),
    (10, 5, "ENGINEER", "PROPOSAL", "CUSTOMER", "建议按 2~8℃ 冷藏运输，到样后当场记录温度；温度超标按委托约定与检测方法判定。", 30),
    (11, 10, "CUSTOMER", "SUPPLEMENT", "CUSTOMER", "投标需要资质证明文件，能否提供？", 120),
    (11, 4, "ENGINEER", "REPLY", "CUSTOMER", "1. 可提供资质证书复印件加盖公章；2. 需提交用途说明；3. 出具时间以业务流程确认。", 100),
    (11, 10, "CUSTOMER", "CONFIRM", "CUSTOMER", "【客户确认解决】已收到", 60),
    (12, 11, "CUSTOMER", "SUPPLEMENT", "CUSTOMER", "想问一下你们能做哪些检测项目？", 20),
    (12, 11, "CUSTOMER", "SYSTEM", "CUSTOMER", "客户撤回：已通过知识库自助解决", 18),
]
add("INSERT INTO ticket_messages (ticket_id, author_id, author_role, kind, visibility, body, created_at) VALUES")
rows = []
for tid, author, role, kind, vis, body, hours in messages:
    rows.append(f"  ({tid}, {author}, {q(role)}, {q(kind)}, {q(vis)}, {q(body)}, {ts(ago(hours=hours))})")
add(",\n".join(rows) + ";")
add("")

# --------------------------------------------------------------- 客户确认
add("-- ------------------------------------- 客户确认记录（已解决/已关闭工单必备）")
confirmations = [
    (6, 9, "CONFIRM", "材料已备齐，明白了", 5, 8),
    (7, 8, "CONFIRM", "已收到纸质报告", 5, 30),
    (8, 10, "CONFIRM", "说明清楚了", 4, 62),
    (9, 11, "CONFIRM", "复检流程已了解", 4, 20),
    (11, 10, "CONFIRM", "资质文件已收到", 5, 60),
]
add("INSERT INTO ticket_confirmations (ticket_id, user_id, result, content, satisfaction, created_at) VALUES")
rows = [f"  ({tid}, {uid}, {q(res)}, {q(content)}, {sat}, {ts(ago(hours=hours))})"
        for tid, uid, res, content, sat, hours in confirmations]
add(",\n".join(rows) + ";")
add("")

# ------------------------------------------------------------------ 回访
add("-- ---------------------------------------------------------------- 回访记录")
visits = [
    (7, 2, "电话", "客户确认已收到纸质报告，满意", 5, 20),
    (9, 3, "电话", "客户确认复检流程已了解", 4, 12),
    (11, 2, "邮件", "客户确认资质文件已收到", 5, 50),
]
add("INSERT INTO ticket_visits (ticket_id, agent_id, channel, content, satisfaction, created_at) VALUES")
rows = [f"  ({tid}, {aid}, {q(ch)}, {q(content)}, {sat}, {ts(ago(hours=hours))})"
        for tid, aid, ch, content, sat, hours in visits]
add(",\n".join(rows) + ";")
add("")

# ---------------------------------------------------------------- 知识条目
with open(FAQ, "r", encoding="utf-8") as fh:
    faq = json.load(fh)

add("-- --------------------------------- 知识条目：来源工单 + 审核结果（教学语料 60 条）")
add("--  前 46 条为已发布（正式知识库，可被授权角色检索），其余为待审核/草稿/已退回/已下线样例")
add("INSERT INTO kb_articles (article_no, question, answer, category, keywords, source_ticket_id,")
add("  status, created_by, created_at, updated_at, reviewed_by, reviewed_at, review_result,")
add("  review_comment, published_at, usage_count) VALUES")
rows = []
for idx, item in enumerate(faq):
    no = "KB" + item["id"][2:]
    if idx < 46:
        status, reviewer, review_result, reviewed_at, published_at = (
            "PUBLISHED", 7, "APPROVED", ts(ago(hours=200 - idx)), ts(ago(hours=190 - idx)))
        comment = "内容合规，去敏检查通过，同意发布"
    elif idx < 54:
        status, reviewer, review_result, reviewed_at, published_at = (
            "PENDING", "NULL", "NULL", "NULL", "NULL")
        comment = ""
    elif idx < 58:
        status, reviewer, review_result, reviewed_at, published_at = (
            "DRAFT", "NULL", "NULL", "NULL", "NULL")
        comment = ""
    else:
        status, reviewer, review_result, reviewed_at, published_at = (
            "REJECTED", 7, "REJECTED", ts(ago(hours=100)), "NULL")
        comment = "答案过于笼统，请补充具体步骤后重新提交"
    source = (idx % 6) + 1     # 模拟来源于前 6 张工单
    rows.append(
        f"  ({q(no)}, {q(item['question'])}, {q(item['answer'])}, {q(item['category'])}, "
        f"{q('，'.join(item.get('keywords') or []))}, {source}, {q(status)}, 2, "
        f"{ts(ago(hours=300 - idx))}, {ts(ago(hours=250 - idx))}, "
        f"{reviewer if reviewer != 'NULL' else 'NULL'}, "
        f"{reviewed_at if reviewed_at != 'NULL' else 'NULL'}, "
        f"{q(review_result) if review_result != 'NULL' else 'NULL'}, {q(comment)}, "
        f"{published_at if published_at != 'NULL' else 'NULL'}, {idx % 7})")
add(",\n".join(rows) + ";")
add("")

add("-- ---------------------------------------------------------------- 审核留痕")
add("INSERT INTO kb_review_logs (article_id, reviewer_id, result, comment, created_at) VALUES")
rows = []
for idx in range(len(faq)):
    if idx < 46:
        rows.append(f"  ({idx + 1}, 7, 'APPROVED', '内容合规，去敏检查通过，同意发布', {ts(ago(hours=200 - idx))})")
    elif idx >= 58:
        rows.append(f"  ({idx + 1}, 7, 'REJECTED', '答案过于笼统，请补充具体步骤', {ts(ago(hours=100))})")
add(",\n".join(rows) + ";")
add("")

add("-- ---------------------------------------------------------------- 单号计数")
add("INSERT INTO counters (name, value) VALUES ('ticket:20261201', 12), ('kb:20261201', 60);")
add("")
add("SELECT '教学数据装载完成' AS result,")
add("  (SELECT COUNT(*) FROM users) AS users,")
add("  (SELECT COUNT(*) FROM customers) AS customers,")
add("  (SELECT COUNT(*) FROM tickets) AS tickets,")
add("  (SELECT COUNT(*) FROM kb_articles WHERE status = 'PUBLISHED') AS published_kb;")

os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, "w", encoding="utf-8") as fh:
    fh.write("\n".join(lines) + "\n")
print(f"已生成 {OUT}")
print(f"  用户 {len(users)}、客户 {len(customers)}、工单 {len(tickets)}、"
      f"责任段 {len(segs)}、消息 {len(messages)}、知识条目 {len(faq)}")
