# -*- coding: utf-8 -*-
"""生成 A4 答辩速查卡（严格 2 页：P1 演示步骤+应急，P2 十问答案卡+截图清单）。

用法：
    python tools/make_defense_card.py
输出：
    docs/答辩速查卡-演示流程与问答卡.docx
"""
import os

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "docs", "答辩速查卡-演示流程与问答卡.docx")

CN = "微软雅黑"
BODY = 9.2
NAVY = RGBColor(0x10, 0x24, 0x3E)
GREY = RGBColor(0x6B, 0x76, 0x84)


def set_run(run, size=BODY, bold=False, color=None):
    run.font.name = "Segoe UI"
    run.font.size = Pt(size)
    run.bold = bold
    if color:
        run.font.color.rgb = color
    rpr = run._element.get_or_add_rPr()
    fonts = rpr.find(qn("w:rFonts"))
    if fonts is None:
        fonts = OxmlElement("w:rFonts")
        rpr.append(fonts)
    fonts.set(qn("w:eastAsia"), CN)


def shade(cell, hex_color):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:fill"), hex_color)
    tc_pr.append(shd)


def para(doc, text, size=BODY, bold=False, color=None, space=1.5):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(0)
    pf.space_after = Pt(space)
    pf.line_spacing = 1.0
    set_run(p.add_run(text), size=size, bold=bold, color=color)
    return p


def heading(doc, text, size=11.5):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(3)
    pf.space_after = Pt(1.5)
    pf.line_spacing = 1.0
    set_run(p.add_run(text), size=size, bold=True, color=NAVY)
    return p


def table(doc, header, rows, widths):
    t = doc.add_table(rows=1, cols=len(header))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    for i, h in enumerate(header):
        cell = t.rows[0].cells[i]
        cell.text = ""
        p = cell.paragraphs[0]
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.0
        set_run(p.add_run(h), size=BODY, bold=True, color=RGBColor(0xFF, 0xFF, 0xFF))
        shade(cell, "1D3A5F")
        cell.width = Cm(widths[i])
    for idx, row in enumerate(rows):
        cells = t.add_row().cells
        for i, val in enumerate(row):
            cells[i].text = ""
            p = cells[i].paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.0
            bold = val.startswith("★")
            set_run(p.add_run(val.replace("★", "")), size=BODY, bold=bold)
            if idx % 2 == 1:
                shade(cells[i], "F3F7FD")
            cells[i].width = Cm(widths[i])
    return t


def main():
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
    sec.top_margin, sec.bottom_margin = Cm(0.9), Cm(0.8)
    sec.left_margin, sec.right_margin = Cm(1.0), Cm(1.0)
    style = doc.styles["Normal"]
    style.font.name = "Segoe UI"
    style.font.size = Pt(BODY)
    style.element.rPr.rFonts.set(qn("w:eastAsia"), CN)

    # ============================== P1 ==============================
    para(doc, "答辩演示速查卡 · 实验室客户咨询与服务工单管理系统（Java 版）",
         size=13.5, bold=True, color=NAVY, space=2)
    para(doc, "http://127.0.0.1:8080/   密码 123456   "
              "客户 cus01 赵工｜客服 agt01 张丽｜业务 eng01 王强 / eng02 李敏｜审核 rev01 刘洋｜管理 adm01", space=1.5)
    para(doc, "启动：双击桌面「一键启动工单系统」；窗口标题须为「…（Spring Boot）」，关窗口即停服务。"
              "若端口被占会自动改用 8081~8099。", space=3)

    heading(doc, "① 演示前 60 秒")
    table(doc, ["顺序", "动作", "为什么"],
          [["1", "普通窗登 agt01（客服），隐身窗登 cus01（客户）；另备 eng02、rev01",
            "切换角色 3 秒完成，不用反复登录"],
           ["2", "先点一次「工单列表」「知识条目」预热", "消除首屏等待"],
           ["3", "确认登录页可见「账号 + 姓名」", "顺手指给老师看：账号与真实姓名对应"]],
          [1.1, 9.4, 8.5])

    heading(doc, "② 主流程（★ = 三个必演亮点）")
    table(doc, ["#", "谁", "操作", "看到什么 / 讲什么"],
          [["1", "客服", "「登记咨询」右侧点“查看知识推荐”，输入“送检要准备哪些材料”",
            "前 3 条 + 匹配得分 + 命中关键词；候选只给客服核对"],
           ["2", "客服", "「+ 登记咨询」选单位、渠道电话、提交", "生成 LT… 工单，状态「待分派」"],
           ["3", "客服", "详情页「派单」给李敏（化学分析室）", "转「处理中」，责任段第 1 段 + 截止时间（紧急8h/普通24h/低48h）"],
           ["4", "客服", "★「转派」给王强，理由“样品需现场核对”",
            "责任段变 2 段，第 1 段有结束时间与有效时长 → 超时逐段追到人"],
           ["5", "业务 eng02", "「处理意见」写回复并发送", "客户可见回复入时间线，记录首次响应时间"],
           ["6", "业务 eng02", "「请客户补充」→ 客户 cus01「补充资料」", "待补充（计时暂停）→ 恢复处理中，截止时间顺延"],
           ["7", "业务 eng02", "「提交解决方案」", "转「待确认」，计时暂停"],
           ["8", "客服", "★ 待确认时直接点「回访关闭」", "按钮禁用 / 接口 409“关闭前必须先有客户确认记录”"],
           ["9", "客户 cus01", "「确认已解决」+ 满意度 5", "转「已解决」，生成客户确认记录"],
           ["10", "客服", "「回访关闭」填回访记录", "转「已关闭」，写入回访记录"],
           ["11", "客户 cus01", "「重新开启」填原因", "回「处理中」，显示已重开 1 次"],
           ["12", "客服", "已关闭工单「整理为知识条目」→ 填关键词 → 保存 → 提交审核",
            "生成 KB… 草稿，带来源工单，状态「待审核」"],
           ["13", "客服", "★ 在「知识条目·已发布」找这条", "★ 找不到：审核前不进正式库、不参与检索"],
           ["14", "审核 rev01", "审核「通过」", "转「已发布」；客服再查★出现（正式库 47→48）"],
           ["15", "客服", "再检索一条相近问法", "首选即刚发布条目：办结→整理→审核→命中"],
           ["16", "客服", "「统计」页", "服务量/未关闭/完结量/平均处理时长/超时 + 逐单明细可核对"],
           ["17", "客户 cus01", "★ 访问「知识条目」或调检索", "★ 403：客户不能查内部知识，检索候选只给客服"],
           ["18", "客服", "详情页上传 txt → 下载；再试 .exe", "上传下载正常；exe 被拒（白名单+5MB+SHA256）"]],
          [0.8, 1.7, 7.6, 8.9])

    heading(doc, "③ 应急话术")
    table(doc, ["现象", "处理"],
          [["页面打不开", "双击「一键启动工单系统」；核对窗口标题；端口可能自动变 8081"],
           ["登录报错", "用 agt01/123456；教学数据被重导过则重跑 sql/02-teaching-data.sql"],
           ["提示 3306 占用", "数据库已在运行，正常，忽略"],
           ["关单一直 409", "这是设计，当亮点讲：先让客户点「确认已解决」"],
           ["只剩 3 分钟", "只演 1→2→3→4→8→9→10→13→14→16"]],
          [3.4, 15.6])

    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

    # ============================== P2 ==============================
    para(doc, "10 问答案卡 + 答辩 PPT 截图清单", size=13.5, bold=True, color=NAVY, space=2)

    heading(doc, "④ 十个必背答案（一句话版）")
    table(doc, ["问题", "标准答法"],
          [["创新点是什么", "①责任段+暂停顺延的计时归责 ②关闭前强制客户确认 ③检索候选限客服+审核前后可见范围（工程贡献，不吹算法）"],
           ["为什么不用大模型", "可解释、可离线、不编造费用与结论；向量检索与 RAG 列入展望"],
           ["推荐效果如何", "46 条已发布、17 条问法样例：Top-1 94.1%、Top-3 100%；加 IDF 前仅 11.8%/17.6%，有对比"],
           ["误推荐怎么办", "3 条负例都被给出候选（如实记录）→ 候选只给客服、必须人工核对，绝不直接给客户"],
           ["关闭为何要确认", "避免客户没确认就结单；closeWithVisit 查 ticket_confirmations，缺记录直接 409"],
           ["超时与责任怎么算", "按优先级出截止时间；等客户暂停、回填顺延；每段责任期独立结算有效时长与是否超时"],
           ["权限怎么防越权", "三重校验：Spring Security 角色 → 服务层对象归属 → 状态前置；越权实测 403"],
           ["数据哪来的", "本人编写教学模拟数据：11 账号/4 客户/12 工单（覆盖 6 状态）/60 条知识；无真实客户信息"],
           ["工作量够吗", "13 张表、约 9000 行代码、36 项联调检查、完整文档 + Git 提交；按 220~260 小时有周计划对应"],
           ["局限是什么", "①只做字面匹配 ②负例不能自动拒答 ③样例小且本人编写 ④未并发压测 ⑤未与向量模型对比"]],
          [3.6, 15.4])

    heading(doc, "⑤ PPT / 论文需补的截图（一页 2×4 张，各配一行说明）")
    table(doc, ["#", "截图内容", "页面路径", "配的说明文字"],
          [["1", "登录页（账号+姓名）", "/（未登录）", "账号与真实姓名对应，密码统一演示用"],
           ["2", "工单列表（超时标红）", "工单列表 → 只看未关闭", "超时整行标红，另有计时暂停标识"],
           ["3", "详情·责任段表", "任一含转派的工单", "转派后 2 段责任期，含有效时长/是否超时"],
           ["4", "关闭被拦截（409）", "待确认工单点“回访关闭”", "关闭前强制校验客户确认记录"],
           ["5", "知识条目列表", "知识条目页", "草稿→审核→发布，来源工单可追溯"],
           ["6", "统计页", "统计页", "服务量/完结量/时长，与手工汇总误差 0.00"],
           ["7", "检索候选 Top-3", "登记咨询右侧 / 详情右侧", "仅客服可见，得分非正确概率"],
           ["8", "越权 403", "客户登录后访问知识条目", "对象级权限：客户不能查内部知识"]],
          [0.7, 4.6, 5.6, 8.1])

    heading(doc, "⑥ 收尾金句 + 时间分配")
    para(doc, "“系统解决三件事：过程可跟踪、超时能逐段归到人、办结经验审核后可复用；智能化用可解释的关键词检索且只对客服开放，"
              "不把不确定答案直接给客户。局限是数据为教学模拟、检索不理解同义改写，后续计划加弃答阈值与中文句向量融合。”")
    para(doc, "时间：讲设计 3 分钟 → 演示 6 分钟 → 实验与测试 3 分钟 → 问答 3~5 分钟。", color=GREY, space=0)

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    doc.save(OUT)
    print(f"已生成：{OUT}")
    print(f"  段落 {len(doc.paragraphs)}，表格 {len(doc.tables)}，"
          f"行数 {[len(t.rows) for t in doc.tables]}")


if __name__ == "__main__":
    main()
