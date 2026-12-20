# -*- coding: utf-8 -*-
"""开题答辩 PPT —— 定制版式生成器（python-pptx）

设计：深墨蓝 + 青/珊瑚双强调色；封面与收尾为深色页，内容页为浅色版式；
每页按内容单独排版（状态机图、责任段甘特、架构分层、技术路线链、16 周里程碑、KPI 卡）。
"""
import os
import sys

from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.oxml.ns import qn
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION

REPO_URL = 'https://github.com/sb20050323-bit/lab-ticket-system'
REPO_SHORT = 'github.com/sb20050323-bit/lab-ticket-system'

W, H = 13.333, 7.5
NAVY  = RGBColor(0x0B, 0x25, 0x45)
NAVY2 = RGBColor(0x13, 0x36, 0x5C)
INK   = RGBColor(0x1B, 0x27, 0x33)
MUTED = RGBColor(0x6B, 0x7A, 0x8F)
FAINT = RGBColor(0x9A, 0xA7, 0xB6)
LINE  = RGBColor(0xE1, 0xE7, 0xEF)
BG    = RGBColor(0xF5, 0xF8, 0xFB)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
TEAL  = RGBColor(0x11, 0x9D, 0x8F)
TEAL_L= RGBColor(0xE2, 0xF3, 0xF1)
CORAL = RGBColor(0xE3, 0x57, 0x2E)
CORAL_L=RGBColor(0xFD, 0xEC, 0xE7)
AMBER = RGBColor(0xD8, 0x93, 0x1F)
AMBER_L=RGBColor(0xFC, 0xF2, 0xDF)
CN = 'Microsoft YaHei'

FOOT = '实验室客户咨询与服务工单管理系统 · 开题答辩'


# ----------------------------------------------------------------- 基础工具
def P(t, size=12, bold=False, color=INK, align=None, sb=0, sa=0, ls=None, spc=None):
    d = {'t': t, 'size': size, 'bold': bold, 'color': color, 'sb': sb, 'sa': sa, 'ls': ls}
    if align is not None:
        d['align'] = align
    if spc is not None:
        d['spc'] = spc
    return d


def S(t, size=None, bold=None, color=None, spc=None):
    return {'t': t, 'size': size, 'bold': bold, 'color': color, 'spc': spc}


def _run(r, size, bold, color, spc=None):
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.color.rgb = color
    r.font.name = CN
    rPr = r._r.get_or_add_rPr()
    for tag in ('a:latin', 'a:ea', 'a:cs'):
        el = rPr.find(qn(tag))
        if el is None:
            el = rPr.makeelement(qn(tag), {})
            rPr.append(el)
        el.set('typeface', CN)
    if spc:
        rPr.set('spc', str(int(spc)))


def tx(slide, x, y, w, h, paras, anchor=MSO_ANCHOR.TOP, autosize=False):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    first = True
    for p in paras:
        para = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        if p.get('align') is not None:
            para.alignment = p['align']
        para.space_before = Pt(p.get('sb', 0))
        para.space_after = Pt(p.get('sa', 0))
        if p.get('ls'):
            para.line_spacing = p['ls']
        segs = p['t'] if isinstance(p['t'], list) else [{'t': p['t']}]
        for seg in segs:
            r = para.add_run()
            r.text = seg['t']
            _run(r, seg.get('size') or p.get('size', 12),
                 p.get('bold', False) if seg.get('bold') is None else seg['bold'],
                 seg.get('color') or p.get('color', INK),
                 seg.get('spc') if seg.get('spc') is not None else p.get('spc'))
    return tb


def box(slide, x, y, w, h, fill=None, line=None, lw=0.75, radius=None,
        shape=MSO_SHAPE.RECTANGLE, dash=None):
    sp = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    sp.shadow.inherit = False
    if fill is None:
        sp.fill.background()
    else:
        sp.fill.solid()
        sp.fill.fore_color.rgb = fill
    if line is None:
        sp.line.fill.background()
    else:
        sp.line.color.rgb = line
        sp.line.width = Pt(lw)
        if dash is not None:
            sp.line.dash_style = dash
    if radius is not None:
        try:
            sp.adjustments[0] = radius
        except Exception:
            pass
    tf = sp.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.06)
    tf.margin_top = tf.margin_bottom = Inches(0.02)
    return sp


def settext(sp, text, size=12, bold=True, color=WHITE,
            align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, spc=None):
    tf = sp.text_frame
    tf.vertical_anchor = anchor
    p = tf.paragraphs[0]
    p.alignment = align
    r = p.add_run()
    r.text = text
    _run(r, size, bold, color, spc)
    return sp


def rr(slide, x, y, w, h, fill=None, line=None, lw=0.75, radius=0.08, dash=None):
    return box(slide, x, y, w, h, fill, line, lw, radius, MSO_SHAPE.ROUNDED_RECTANGLE, dash)


def line(slide, x1, y1, x2, y2, color=MUTED, lw=1.0, dash=None, head=False, tail=True):
    c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb = color
    c.line.width = Pt(lw)
    if dash is not None:
        c.line.dash_style = dash
    ln = c.line._get_or_add_ln()
    if head:
        ln.append(ln.makeelement(qn('a:headEnd'), {'type': 'triangle', 'w': 'med', 'len': 'med'}))
    if tail:
        ln.append(ln.makeelement(qn('a:tailEnd'), {'type': 'triangle', 'w': 'med', 'len': 'med'}))
    return c


def bg(slide, color):
    box(slide, 0, 0, W, H, fill=color)


def header(slide, idx, section, title, tsize=25):
    tx(slide, 0.75, 0.40, 10.0, 0.28, [P(section, size=10, bold=True, color=TEAL)])
    tx(slide, 0.75, 0.68, 11.8, 0.62, [P(title, size=tsize, bold=True, color=NAVY, ls=1.05)])
    box(slide, 0.75, 1.34, 0.82, 0.05, fill=CORAL)
    box(slide, 0.75, 7.02, 11.83, 0.012, fill=LINE)
    tx(slide, 0.75, 7.10, 8.0, 0.24, [P(FOOT, size=8, color=FAINT)])
    tx(slide, 11.33, 7.06, 1.25, 0.28, [P('%02d' % idx, size=11, bold=True, color=NAVY,
                                          align=PP_ALIGN.RIGHT)])


def make_qr(out_png, url=REPO_URL):
    """生成仓库二维码（需要 segno；没装就返回 None，PPT 仍能生成）。"""
    try:
        import segno
    except ImportError:
        return None
    qr = segno.make(url, error='m')
    qr.save(out_png, scale=12, border=1, dark='#0B2545', light='#FFFFFF')
    return out_png


def blank(prs, fill=WHITE):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    bg(s, fill)
    return s


def note(slide, text):
    slide.notes_slide.notes_text_frame.text = text


def card(slide, x, y, w, h, accent=None, fill=WHITE, edge=LINE):
    """白卡片 + 左侧色条"""
    box(slide, x, y, w, h, fill=fill, line=edge, lw=0.75)
    if accent is not None:
        box(slide, x, y, 0.075, h, fill=accent)


# ----------------------------------------------------------------- 构建
def build(path):
    qr_path = make_qr(os.path.join(os.path.dirname(os.path.abspath(path)), 'repo-qr.png'))
    prs = Presentation()
    prs.slide_width = Inches(W)
    prs.slide_height = Inches(H)

    # ---------- 01 封面 ----------
    s = blank(prs, NAVY)
    box(s, 0, 0, W, 0.09, fill=TEAL)
    tx(s, 0.9, 1.28, 7.0, 0.3, [P('本科毕业设计（论文）开题答辩', size=11, bold=True, color=TEAL)])
    tx(s, 0.9, 1.70, 7.4, 1.9, [
        P('实验室客户咨询与服务', size=39, bold=True, color=WHITE, ls=1.12),
        P('工单管理系统的设计与实现', size=39, bold=True, color=WHITE, ls=1.12),
    ])
    box(s, 0.9, 3.62, 1.05, 0.055, fill=CORAL)
    tx(s, 0.9, 3.86, 7.2, 0.4,
       [P([S('Java 21', color=RGBColor(0x9D, 0xB8, 0xD6)),
           S(' · ', color=RGBColor(0x3E, 0x66, 0x96)),
           S('Spring Boot 3.3.5', color=RGBColor(0x9D, 0xB8, 0xD6)),
           S(' · ', color=RGBColor(0x3E, 0x66, 0x96)),
           S('MySQL 8.0', color=RGBColor(0x9D, 0xB8, 0xD6)),
           S(' · ', color=RGBColor(0x3E, 0x66, 0x96)),
           S('Vue 3', color=RGBColor(0x9D, 0xB8, 0xD6))], size=13)])
    tx(s, 0.9, 4.30, 7.8, 0.34,
       [P([S('代码仓库　', size=11.5, bold=True, color=RGBColor(0x5C, 0x7B, 0xA3)),
           S(REPO_SHORT, size=11.5, color=RGBColor(0x3E, 0xD0, 0xBE))])])
    tx(s, 0.9, 5.95, 7.4, 0.9, [
        P('答辩人：沈博　　学号：2025250491012', size=12, color=RGBColor(0x8F, 0xA8, 0xC6)),
        P('指导教师：马岩　　北京联合大学机器人学院 · 人工智能', size=12, color=RGBColor(0x6F, 0x8A, 0xAC), sb=7),
    ])
    # 右侧工单卡图案
    box(s, 8.85, 1.62, 3.55, 3.72, fill=NAVY2, line=RGBColor(0x1D, 0x4A, 0x7D), lw=0.75)
    box(s, 8.85, 1.62, 3.55, 0.055, fill=RGBColor(0x1D, 0x4A, 0x7D))
    _dots = [(1.95, TEAL, '待分派'), (2.62, AMBER, '处理中'), (3.29, CORAL, '超时段'), (3.96, TEAL, '已归档')]
    for yy, cc, ll in _dots:
        box(s, 9.18, yy, 0.20, 0.20, fill=cc, shape=MSO_SHAPE.OVAL)
        box(s, 9.56, yy + 0.065, 1.55, 0.075, fill=RGBColor(0x2A, 0x5D, 0x95))
        tx(s, 11.22, yy - 0.035, 1.05, 0.28, [P(ll, size=9, color=RGBColor(0x7F, 0x9D, 0xC0))])
    tx(s, 9.18, 4.52, 3.0, 0.3, [P('咨询 → 工单 → 责任段 → 知识', size=9.5, color=RGBColor(0x5C, 0x7B, 0xA3))])
    if qr_path and os.path.exists(qr_path):
        s.shapes.add_picture(qr_path, Inches(9.15), Inches(5.46), Inches(1.30), Inches(1.30))
        tx(s, 10.62, 5.58, 2.0, 0.28, [P('扫码看代码仓库', size=10, bold=True, color=RGBColor(0x9D, 0xB8, 0xD6))])
        tx(s, 10.62, 5.90, 2.0, 0.5, [P('公开仓库 · 可直接访问', size=8.5, color=RGBColor(0x5C, 0x7B, 0xA3))])
    note(s, '各位老师好，我汇报的题目是《实验室客户咨询与服务工单管理系统的设计与实现》。'
            '汇报分六个部分，大约 8 分钟，请老师批评指正。')

    # ---------- 02 一句话 + 导航 ----------
    s = blank(prs)
    header(s, 1, 'OVERVIEW　题目要解决的事', '把每一次客户咨询，变成一张可跟踪、可归责、可复用的工单')
    tx(s, 0.75, 1.72, 7.2, 1.5, [
        P([S('一次咨询'), S(' → '), S('一张工单'), S(' → '), S('一段责任'), S(' → '), S('一条知识')],
          size=17, bold=True, color=MUTED, sa=10),
        P('客户提问先在知识库找答案；找不到就建单办理；办结后沉淀成可复用的知识。', size=13, color=INK, ls=1.4),
    ])
    kw = [('可跟踪', '六状态与十一个动作，全过程可查', TEAL, TEAL_L),
          ('可归责', '责任段按段结算，超时追到人', AMBER, AMBER_L),
          ('可复用', '审核通过进正式库，检索才可用', CORAL, CORAL_L)]
    for i, (t1, t2, c1, c2) in enumerate(kw):
        x = 0.75 + i * 2.46
        card(s, x, 3.62, 2.28, 1.62, accent=c1, fill=c2, edge=c2)
        tx(s, x + 0.26, 3.86, 1.9, 0.4, [P(t1, size=16, bold=True, color=c1)])
        tx(s, x + 0.26, 4.34, 1.86, 0.8, [P(t2, size=10.5, color=INK, ls=1.3)])
    tx(s, 0.75, 5.62, 7.3, 1.0, [
        P('题目指定的技术栈全部落地：后端 Java 21 + Spring Boot 3.3.5，数据库 MySQL 8.0，'
          '页面 Vue 3 + JavaScript，前端打包进 jar 实现单文件部署。', size=12, color=MUTED, ls=1.45)])
    # 右侧导航
    box(s, 8.42, 1.72, 0.02, 4.5, fill=LINE)
    tx(s, 8.95, 1.70, 3.6, 0.3, [P('汇报导航', size=10, bold=True, color=FAINT, spc=100)])
    nav = [('01', '选题背景与意义', '为什么做'), ('02', '研究现状与研究空白', '别人做到哪'),
           ('03', '研究内容', '我要做什么'), ('04', '关键设计', '两个核心方案'),
           ('05', '架构、路线与进度', '怎么做'), ('06', '指标与成果', '做到什么程度')]
    for i, (n, t1, t2) in enumerate(nav):
        y = 2.16 + i * 0.78
        tx(s, 8.95, y, 0.6, 0.4, [P(n, size=15, bold=True, color=TEAL)])
        tx(s, 9.62, y - 0.02, 2.6, 0.3, [P(t1, size=12.5, bold=True, color=NAVY)])
        tx(s, 9.62, y + 0.28, 2.6, 0.26, [P(t2, size=9.5, color=FAINT)])
        if i < len(nav) - 1:
            box(s, 8.95, y + 0.66, 3.4, 0.01, fill=LINE)
    note(s, '先用一句话讲清题目：把每一次客户咨询变成一张可跟踪、可归责、可复用的工单。'
            '围绕这句话，我的汇报分六个部分。')

    # ---------- 03 四个现实问题 ----------
    s = blank(prs)
    header(s, 2, '01　选题背景', '缺系统支撑时，问题固定出在这四个地方')
    probs = [
        ('01', '办理过程不可跟踪', '谁在办、办到哪一步、还剩多少时间，全靠人工台账与口头交接，客户只能反复催问。', TEAL),
        ('02', '责任难以划分', '问题在客服、业务人员、不同检测室之间转派，一旦超时，说不清是哪一段、由谁造成。', CORAL),
        ('03', '经验无法沉淀', '同一问题被反复问、反复答，答复口径不一致，人员流动后经验随之流失。', AMBER),
        ('04', '关闭缺少依据', '有些工单在客户并未确认结果时就被“结掉”，事后无从追查，也无法举证。', CORAL),
    ]
    for i, (n, t1, t2, c) in enumerate(probs):
        x = 0.75 + (i % 2) * 5.92
        y = 1.72 + (i // 2) * 2.42
        card(s, x, y, 5.62, 2.18, accent=c)
        tx(s, x + 0.32, y + 0.22, 0.7, 0.4, [P(n, size=17, bold=True, color=c)])
        tx(s, x + 0.95, y + 0.22, 4.4, 0.4, [P(t1, size=16.5, bold=True, color=NAVY)])
        tx(s, x + 0.32, y + 0.82, 4.95, 1.1, [P(t2, size=12, color=MUTED, ls=1.5)])
    box(s, 0.75, 6.42, 11.83, 0.44, fill=BG)
    tx(s, 0.95, 6.50, 11.5, 0.3, [P([S('典型咨询：', size=10.5, bold=True, color=NAVY),
        S('送检要准备哪些材料　·　异地寄样怎么处理　·　加急要不要另外加钱　·　报告抬头能不能改',
          size=10.5, color=MUTED)])])
    note(s, '检测实验室的咨询有三个特点：委托方多、水平参差、高度重复但又常带同主题不同要求的细节差异。'
            '在没有系统时，它们带来四个问题：过程不可跟踪、责任难划分、经验难沉淀、关闭缺依据。')

    # ---------- 04 研究现状与研究空白 ----------
    s = blank(prs)
    header(s, 3, '02　研究现状', '已有工作解决了“检索更准”，没解决“答不答得上”')
    rows = [('工单与 IT 服务管理',
             'ITIL 把事件管理、服务请求管理标准化；osTicket、Zammad 功能完备。'
             '但计时口径多为"工单级截止时刻"，缺少“等待客户是否计时”“转派后谁担超时”的细粒度数据。'),
            ('知识管理与问答复用',
             'TF-IDF + 余弦、BM25 概率检索模型：免训练、可解释，是工业界常用基线；'
             '中文需先分词，jieba 及其 Java 实现 jieba-analysis 可直接用于 JVM。'),
            ('语义检索与生成式答复',
             '句向量与 RAG 能识别同义改写，但费用、时限、检测结论属敏感信息，'
             '生成式答复有编造风险，且显著提高部署复杂度与硬件门槛。')]
    for i, (t1, t2) in enumerate(rows):
        y = 1.74 + i * 1.44
        box(s, 0.75, y + 0.06, 0.13, 0.13, fill=TEAL)
        tx(s, 1.05, y - 0.02, 5.9, 0.3, [P(t1, size=14.5, bold=True, color=NAVY)])
        tx(s, 1.05, y + 0.34, 5.95, 0.95, [P(t2, size=11, color=MUTED, ls=1.45)])
    d = box(s, 7.55, 1.72, 5.03, 4.32, fill=NAVY)
    tx(s, 7.95, 1.98, 4.2, 0.28, [P('研究空白 · 本课题切入点', size=10, bold=True, color=TEAL)])
    tx(s, 7.95, 2.38, 4.3, 0.75, [P('相似 ≠ 答得上', size=31, bold=True, color=WHITE)])
    box(s, 7.95, 3.22, 0.72, 0.05, fill=CORAL)
    tx(s, 7.95, 3.48, 4.25, 2.3, [
        P('客户问法与某条 FAQ 高度相似，但要求的内容（当天出结果、代为取样、直接判合格）在那条 FAQ 里根本不存在。',
          size=11.5, color=RGBColor(0xA9, 0xC0, 0xDA), ls=1.45, sa=10),
        P([S('所以  ', size=11.5, bold=True, color=TEAL), S('检索候选只给客服核对，不直接下发', size=11.5, color=RGBColor(0xA9, 0xC0, 0xDA))], sa=6),
        P([S('所以  ', size=11.5, bold=True, color=TEAL), S('关闭必须以客户确认为前提', size=11.5, color=RGBColor(0xA9, 0xC0, 0xDA))]),
    ])
    box(s, 7.95, 5.02, 4.2, 0.012, fill=RGBColor(0x1E, 0x46, 0x74))
    tx(s, 7.95, 5.20, 4.3, 0.85, [
        P([S('常见做法　', size=9.5, bold=True, color=RGBColor(0x7F, 0x9D, 0xC0)),
           S('候选直接展示给客户；工单可随时关闭', size=9.5, color=RGBColor(0x6F, 0x8A, 0xAC))], sa=7),
        P([S('本课题　', size=9.5, bold=True, color=TEAL),
           S('候选仅客服可见；缺确认返回 409', size=9.5, color=RGBColor(0x9D, 0xB8, 0xD6))]),
    ])
    tx(s, 0.75, 6.22, 7.0, 0.5, [P('结论：把“不确定的东西不直接交给客户”写成接口级硬约束，而不是靠人工自觉。',
                                    size=11.5, bold=True, color=NAVY)])
    note(s, '三条线索：ITIL 与开源工单、TF-IDF/BM25 与 jieba、句向量与 RAG。'
            '但真实场景里相似不等于答得上，这是本课题的切入点。')

    # ---------- 05 研究内容 ----------
    s = blank(prs)
    header(s, 4, '03　研究内容', '五类角色、三重校验、七项内容')
    tx(s, 0.75, 1.66, 4.0, 0.3, [P('角色与权限', size=10, bold=True, color=TEAL, spc=80)])
    roles = [('客户', '提交咨询 · 确认结果'), ('客服', '登记 · 派单 · 检索 · 回访'),
             ('业务人员', '处理工单 · 提交方案'), ('知识审核', '通过 / 退回 / 下线'),
             ('管理员', '账号、客户、时限维护')]
    for i, (r1, r2) in enumerate(roles):
        y = 2.02 + i * 0.66
        rr(s, 0.75, y, 3.95, 0.56, fill=BG if i % 2 else WHITE, line=LINE, lw=0.75, radius=0.12)
        tx(s, 0.95, y + 0.08, 1.2, 0.3, [P(r1, size=12, bold=True, color=NAVY)])
        tx(s, 2.05, y + 0.11, 2.55, 0.3, [P(r2, size=9.5, color=MUTED, align=PP_ALIGN.RIGHT)])
    tx(s, 0.75, 5.42, 4.0, 0.3, [P('三重校验', size=10, bold=True, color=CORAL, spc=80)])
    for i, t1 in enumerate(['角色校验', '对象归属校验', '状态前置条件']):
        x = 0.75 + i * 1.34
        b = rr(s, x, 5.78, 1.24, 0.5, fill=CORAL_L, line=None, radius=0.18)
        settext(b, t1, size=9.5, bold=True, color=CORAL)
        if i < 2:
            line(s, x + 1.24, 6.03, x + 1.34, 6.03, color=CORAL, lw=1.0)
    tx(s, 0.75, 6.42, 4.1, 0.4, [P('客户只见本单位工单，业务人员只见本人名下工单', size=9.5, color=FAINT)])
    box(s, 5.12, 1.66, 0.015, 5.0, fill=LINE)
    tx(s, 5.52, 1.66, 3.0, 0.3, [P('七项研究内容', size=10, bold=True, color=TEAL, spc=80)])
    items = [('状态机与责任段计时', '六状态 · 十一动作 · 转派与暂停顺延'),
             ('关闭前置条件', '缺客户确认记录 → 接口 409 · 按钮禁用'),
             ('知识条目闭环', '整理 → 审核 → 发布 / 退回 / 下线'),
             ('相似答案推荐', 'jieba 分词 + TF-IDF 余弦取前三条，仅客服可见'),
             ('统计与核对', '服务量 / 完结量 / 处理时长，逐单明细可核对'),
             ('附件与审计', '类型白名单 · SHA-256 摘要 · 越权下载 403'),
             ('工程化保障', 'BCrypt 口令 · 会话认证 · 幂等提交 · 统一异常')]
    for i, (t1, t2) in enumerate(items):
        y = 2.02 + i * 0.66
        tx(s, 5.52, y + 0.02, 0.5, 0.3, [P('%02d' % (i + 1), size=11, bold=True, color=TEAL)])
        tx(s, 6.02, y, 6.4, 0.3, [P(t1, size=12.5, bold=True, color=NAVY)])
        tx(s, 6.02, y + 0.29, 6.4, 0.28, [P(t2, size=9.5, color=MUTED)])
    note(s, '角色与权限：五类角色加对象级权限，并用角色、对象归属、状态前置三重校验把关。'
            '七项研究内容里，前两项和第四项是本课题的重点。')

    # ---------- 06 状态机 ----------
    s = blank(prs)
    header(s, 5, '04　关键设计 · 一', '工单状态机：六个状态、十一个动作')
    states = [('待分派', 0.95, 1.70, WHITE, NAVY), ('处理中', 3.10, 1.70, WHITE, NAVY),
              ('待补充 / 待确认', 5.25, 2.05, WHITE, NAVY), ('已解决', 7.85, 1.70, WHITE, NAVY),
              ('已关闭', 10.05, 1.70, NAVY, NAVY)]
    sy, sh = 2.15, 0.78
    for name, x, w, f, e in states:
        sp = rr(s, x, sy, w, sh, fill=f, line=e, lw=1.25, radius=0.14)
        settext(sp, name, size=12, bold=True, color=WHITE if f == NAVY else NAVY)
    labs = [('派单 / 转派', 2.65, 3.10), ('请客户补充', 4.80, 5.25),
            ('客户确认', 7.30, 7.85), ('回访关闭', 9.55, 10.05)]
    for lb, x1, x2 in labs:
        line(s, x1 + 0.02, sy + sh / 2, x2 - 0.02, sy + sh / 2, color=MUTED, lw=1.25)
        tx(s, x1 - 0.25, sy - 0.34, 1.05, 0.28, [P(lb, size=9, color=MUTED, align=PP_ALIGN.CENTER)])
    # 客户已补充：返回处理中
    line(s, 6.27, sy + sh, 6.27, 3.52, color=TEAL, lw=1.1, tail=False)
    line(s, 6.27, 3.52, 3.95, 3.52, color=TEAL, lw=1.1, tail=False)
    line(s, 3.95, 3.52, 3.95, sy + sh + 0.02, color=TEAL, lw=1.1)
    box(s, 4.48, 3.54, 0.72, 0.22, fill=WHITE)
    tx(s, 4.55, 3.56, 1.6, 0.26, [P('客户已补充', size=9, color=TEAL)])
    # 重新开启
    line(s, 10.90, sy + sh, 10.90, 4.34, color=CORAL, lw=1.1, dash=None, tail=False)
    line(s, 10.90, 4.34, 1.80, 4.34, color=CORAL, lw=1.1, tail=False)
    line(s, 1.80, 4.34, 1.80, sy + sh + 0.02, color=CORAL, lw=1.1)
    box(s, 5.02, 4.44, 1.55, 0.22, fill=WHITE)
    tx(s, 5.05, 4.46, 3.2, 0.26, [P('重新开启（客户不满意）', size=9, color=CORAL)])
    notes3 = [('转派 = 责任段 +1', '每次派单与转派都生成新的责任段，超时按段归责。', TEAL, TEAL_L),
              ('暂停 · 顺延', '等待客户补充或确认的时段，不计入处理时长', AMBER, AMBER_L),
              ('关闭前置校验', '关闭前必须存在客户确认记录，缺失返回 409。', CORAL, CORAL_L)]
    for i, (t1, t2, c1, c2) in enumerate(notes3):
        x = 0.75 + i * 3.87
        card(s, x, 5.14, 3.62, 1.32, accent=c1, fill=c2, edge=c2)
        tx(s, x + 0.26, 5.32, 3.1, 0.3, [P(t1, size=12.5, bold=True, color=c1)])
        tx(s, x + 0.26, 5.70, 3.2, 0.62, [P(t2, size=9.5, color=INK, ls=1.35)])
    note(s, '这是六个状态与关键动作。要强调的是三条规则：转派生成新责任段、等待客户期间暂停顺延、'
            '关闭前必须有客户确认记录。')

    # ---------- 07 责任段甘特 ----------
    s = blank(prs)
    header(s, 6, '04　关键设计 · 一', '责任段：超时按段结算，能追到具体的人')
    S0, U = 0.95, 0.92
    ax = 1.80
    box(s, S0, ax, 11.0 * U, 0.012, fill=LINE)
    for h in range(0, 11, 2):
        x = S0 + h * U
        box(s, x, ax - 0.06, 0.012, 0.12, fill=FAINT)
        tx(s, x - 0.3, ax - 0.36, 0.6, 0.24, [P('%dh' % h, size=9, color=FAINT, align=PP_ALIGN.CENTER)])
    ty, th = 2.02, 0.78
    pause_x = S0 + 2.5 * U
    sp = box(s, S0, ty, 2.5 * U, th, fill=TEAL)
    settext(sp, '段① 客服 agt01', size=10, bold=True, color=WHITE)
    box(s, pause_x, ty, 1.5 * U, th, fill=BG, line=FAINT, lw=1.0)
    tx(s, pause_x, ty + 0.11, 1.5 * U, 0.3,
       [P('暂停', size=10.5, bold=True, color=MUTED, align=PP_ALIGN.CENTER)])
    tx(s, pause_x, ty + 0.43, 1.5 * U, 0.26,
       [P('等待客户 1.5h', size=8.5, color=FAINT, align=PP_ALIGN.CENTER)])
    sp = box(s, S0 + 4.0 * U, ty, 3.0 * U, th, fill=AMBER)
    settext(sp, '段② 业务 eng01', size=10, bold=True, color=WHITE)
    sp = box(s, S0 + 7.0 * U, ty, 1.5 * U, th, fill=CORAL)
    settext(sp, '超时 1.5h', size=10, bold=True, color=WHITE)
    sp = box(s, S0 + 8.5 * U, ty, 2.5 * U, th, fill=TEAL)
    settext(sp, '段③ 转派 eng02', size=10, bold=True, color=WHITE)
    # 标注
    box(s, S0 + 7.0 * U, ty + th + 0.10, 1.5 * U, 0.03, fill=CORAL)
    tx(s, S0 + 6.05 * U, ty + th + 0.19, 4.0, 0.28,
       [P('时限 3h、实际 4.5h → 超时 1.5h 记在 eng01 段', size=10, bold=True, color=CORAL)])
    box(s, pause_x, ty + th + 0.10, 1.5 * U, 0.03, fill=FAINT)
    tx(s, pause_x - 0.05, ty + th + 0.19, 2.9, 0.28,
       [P('等待客户 1.5h 不计入处理时长', size=10, color=MUTED)])
    cards3 = [('责任段 = 责任人 + 起止 + 截止', '每一次派单、转派各生成一段，结算时按段累加。', TEAL),
              ('暂停—顺延', '客户等待期间时钟暂停，回到处理中后自动顺延截止时刻。', AMBER),
              ('超时归责可举证', '任何一次超时都能回答“哪一段、谁造成”，而不是只有工单级截止时刻。', CORAL)]
    for i, (t1, t2, c) in enumerate(cards3):
        x = 0.75 + i * 3.87
        card(s, x, 3.80, 3.62, 1.52, accent=c)
        tx(s, x + 0.26, 4.00, 3.15, 0.3, [P(t1, size=11.5, bold=True, color=NAVY)])
        tx(s, x + 0.26, 4.38, 3.15, 0.8, [P(t2, size=10, color=MUTED, ls=1.35)])
    box(s, 0.75, 5.62, 11.83, 0.66, fill=BG)
    tx(s, 0.98, 5.78, 11.4, 0.38,
       [P([S('对照：', size=10.5, bold=True, color=NAVY),
           S('常见开源工单只记“工单级截止时刻”——超时了，说不清是哪一段、由谁造成；'
             '而责任段能让每一次超时都落到具体的人和具体的时段。', size=10.5, color=MUTED)])])
    note(s, '责任段是本系统区别于常见工单实现的关键设计。图上可以看到：三段责任、中间一段等待客户被暂停、'
            '第二段末尾超出时限 1.5 小时，这段超时就记在 eng01 名下。')

    # ---------- 08 两条硬约束 ----------
    s = blank(prs)
    header(s, 7, '04　关键设计 · 二', '两条硬约束：不确定的东西，不直接交给客户')
    # 左：关闭前置
    tx(s, 0.75, 1.66, 5.5, 0.3, [P('约束一　关闭前置校验', size=12.5, bold=True, color=CORAL)])
    box(s, 0.75, 2.08, 5.62, 3.42, fill=WHITE, line=LINE, lw=0.75)
    b = rr(s, 1.15, 2.42, 1.9, 0.68, fill=BG, line=FAINT, radius=0.14)
    settext(b, '工单 → 关闭', size=11, bold=True, color=MUTED)
    b2 = rr(s, 3.85, 2.42, 1.9, 0.68, fill=WHITE, line=CORAL, lw=1.25, radius=0.14)
    settext(b2, '客户确认记录？', size=10.5, bold=True, color=CORAL)
    line(s, 3.05, 2.76, 3.85, 2.76, color=FAINT, lw=1.1)
    for i, (t1, t2) in enumerate([('缺失', '接口返回 409，关闭被拒绝'),
                                  ('页面', '关闭按钮同步禁用'),
                                  ('规则', '确认记录必须存在才允许关闭')]):
        y = 3.34 + i * 0.62
        box(s, 1.15, y + 0.08, 0.1, 0.1, fill=CORAL)
        tx(s, 1.42, y, 1.1, 0.28, [P(t1, size=10.5, bold=True, color=CORAL)])
        tx(s, 2.30, y, 3.6, 0.3, [P(t2, size=10.5, color=INK)])
    tx(s, 1.15, 5.24, 4.9, 0.3, [P('“客户没确认就结单”在系统里做不到了。', size=10, color=MUTED)])
    # 右：候选限定
    tx(s, 6.95, 1.66, 5.6, 0.3, [P('约束二　检索候选只给客服', size=12.5, bold=True, color=TEAL)])
    box(s, 6.95, 2.08, 5.63, 3.42, fill=WHITE, line=LINE, lw=0.75)
    cands = ['候选 1　送检材料清单', '候选 2　异地寄样流程', '候选 3　加急费用说明']
    for i, c in enumerate(cands):
        b = rr(s, 7.35, 2.36 + i * 0.54, 2.55, 0.44, fill=BG, line=LINE, radius=0.14)
        settext(b, c, size=9.5, bold=False, color=INK)
    b = rr(s, 10.42, 2.62, 1.75, 0.62, fill=TEAL_L, line=TEAL, lw=1.25, radius=0.14)
    settext(b, '客服核对', size=11, bold=True, color=TEAL)
    tx(s, 10.62, 3.42, 1.85, 0.4, [P('核对后一键采纳', size=9, color=MUTED)])
    b = rr(s, 10.42, 3.98, 1.75, 0.62, fill=WHITE, line=NAVY, lw=1.25, radius=0.14)
    settext(b, '回复客户', size=11, bold=True, color=NAVY)
    line(s, 10.42, 3.24, 10.42, 3.98, color=NAVY, lw=1.1)
    # 禁止直达：从候选堆下方起笔，绕到「回复客户」，中间打叉
    line(s, 8.62, 4.44, 8.62, 4.94, color=CORAL, lw=1.1, tail=False)
    line(s, 8.62, 4.94, 10.62, 4.94, color=CORAL, lw=1.1, tail=False)
    line(s, 10.62, 4.94, 10.62, 4.62, color=CORAL, lw=1.1)
    cc = box(s, 8.42, 4.54, 0.4, 0.4, fill=CORAL, shape=MSO_SHAPE.OVAL)
    settext(cc, '✕', size=12, bold=True, color=WHITE)
    tx(s, 7.35, 5.18, 4.9, 0.3, [P('候选不直达客户：相似不等于答得上，必须由人把关。', size=10, color=MUTED)])
    tx(s, 0.75, 5.86, 11.8, 0.75,
       [P([S('「不把不确定的东西直接交给客户」', size=20, bold=True, color=NAVY),
           S('　—— 这两条硬约束的共同出发点', size=12, color=MUTED)])])
    note(s, '两条硬约束：关闭必须有客户确认记录，缺失返回 409；检索候选只给客服，不能直达客户。'
            '出发点都是一句话：不把不确定的东西直接交给客户。')

    # ---------- 09 架构 ----------
    s = blank(prs)
    header(s, 8, '05　系统设计', '四层架构，技术栈全部按题目要求落地')
    layers = [('页面层', 'Vue 3 · Vue Router · Axios · Vite（打包进 jar）', TEAL, TEAL_L),
              ('接口层', '工单 / 知识 / 检索 / 统计 / 附件 控制器 + 统一异常处理', NAVY, BG),
              ('服务层', '状态机 · 责任段计时 · 关闭校验 · 知识审核 · TF-IDF 检索 · 统计', AMBER, AMBER_L),
              ('数据层', 'Spring Data JPA · MySQL 8.0 · 13 张表 · 事务与约束', CORAL, CORAL_L)]
    for i, (t1, t2, c, c2) in enumerate(layers):
        y = 1.78 + i * 1.18
        box(s, 0.75, y, 7.45, 0.98, fill=c2, line=None)
        box(s, 0.75, y, 0.075, 0.98, fill=c)
        tx(s, 1.05, y + 0.16, 1.6, 0.32, [P(t1, size=14, bold=True, color=c)])
        tx(s, 2.62, y + 0.20, 5.4, 0.4, [P(t2, size=11, color=INK)])
    tx(s, 0.75, 6.34, 7.5, 0.4, [P('单文件部署：前端构建产物打进 jar，双击一键启动脚本即可起 MySQL 与系统。',
                                    size=10.5, color=MUTED)])
    tx(s, 8.72, 1.70, 3.9, 0.3, [P('关键数字', size=10, bold=True, color=TEAL, spc=80)])
    stats = [('13', '张数据库表'), ('6', '个业务模块'), ('5', '类角色 · 3 重校验'), ('3', '个一键脚本')]
    for i, (n, l) in enumerate(stats):
        y = 2.10 + i * 0.92
        tx(s, 8.72, y, 1.2, 0.6, [P(n, size=27, bold=True, color=NAVY)])
        tx(s, 9.75, y + 0.16, 2.9, 0.32, [P(l, size=11, color=MUTED)])
        if i < 3:
            box(s, 8.72, y + 0.78, 3.86, 0.01, fill=LINE)
    tx(s, 8.72, 5.94, 3.9, 0.7, [P('全部为开源组件，无授权费用，普通办公电脑即可运行。',
                                    size=10, color=FAINT, ls=1.4)])
    note(s, '架构四层：页面层、接口层、服务层、数据层。业务规则集中在服务层，'
            '所以状态机、责任段、关闭校验这些规则不是靠页面约束，而是接口层强制。')

    # ---------- 10 技术路线 ----------
    s = blank(prs)
    header(s, 9, '05　系统设计', '八步技术路线与可行性')
    steps = ['需求与规则', '数据库设计', '状态机与权限', '后端分层实现', '前端页面', '联调测试', '检索与消融', '文档与论文']
    y0 = 2.72
    box(s, 0.95, y0, 10.6, 0.02, fill=LINE)
    for i, st in enumerate(steps):
        x = 0.95 + i * (10.6 / 7)
        c = TEAL if i < 4 else AMBER if i < 7 else CORAL
        d = box(s, x - 0.13, y0 - 0.13, 0.28, 0.28, fill=c, shape=MSO_SHAPE.OVAL)
        settext(d, str(i + 1), size=8.5, bold=True, color=WHITE)
        up = (i % 2 == 0)
        tx(s, x - 0.78, y0 - (0.72 if up else -0.28), 1.56, 0.34,
           [P(st, size=10.5, bold=True, color=NAVY, align=PP_ALIGN.CENTER)])
    feas = [('技术可行', 'Spring Boot / JPA / MySQL / Vue / jieba-analysis 均为成熟开源方案；'
                        '检索免训练，不依赖外部服务，单机可完成开发与全部测试。', TEAL),
            ('数据可行', '不使用任何真实客户信息：11 个账号、12 张工单、60 条知识条目，'
                        '全部为作者按业务规则编写的教学模拟数据。', AMBER),
            ('时间与经费可行', '无授权费用与额外硬件；按 16 周排期推进，'
                              '代码与文档按阶段提交 Git 仓库留痕（25 次提交）。', CORAL)]
    for i, (t1, t2, c) in enumerate(feas):
        x = 0.75 + i * 3.87
        card(s, x, 3.86, 3.62, 1.56, accent=c)
        tx(s, x + 0.26, 4.06, 3.1, 0.3, [P(t1, size=13, bold=True, color=c)])
        tx(s, x + 0.26, 4.46, 3.2, 0.95, [P(t2, size=10, color=MUTED, ls=1.4)])
    tx(s, 0.75, 5.74, 11.8, 0.6, [
        P('研究方法：文献研究 · 需求建模 · 原型迭代 · 黑盒接口测试 · 对照实验（消融） · 数据核对。',
          size=11.5, color=INK)])
    note(s, '技术路线八步走，前三步定规则，中间三步做实现，后两步做验证与成文。'
            '可行性从技术、数据、时间与经费三方面说明。')

    # ---------- 11 进度 ----------
    s = blank(prs)
    header(s, 10, '05　系统设计', '16 周排期与阶段里程碑')
    phases = [('第 1–4 周', '需求与设计', '选题与业务规则 · 样本准备 · 13 张表 · 页面原型与状态设计', TEAL, TEAL_L, 1.0, 2.72),
              ('第 5–8 周', '工单核心', '后端骨架 · 状态机与责任段 · 协同处理闭环 · 关闭前置与回访', AMBER, AMBER_L, 3.72, 2.72),
              ('第 9–12 周', '知识与检索 · 前端', '知识闭环 · 分词检索接口 · Vue3 页面 · 端到端联调', TEAL, TEAL_L, 6.44, 2.86),
              ('第 13–16 周', '测试与文档', '统计口径核对 · 检索消融 · 异常与权限测试 · 论文与答辩材料', CORAL, CORAL_L, 9.30, 3.05)]
    for t1, t2, t3, c, c2, x, w in phases:
        box(s, x, 1.86, w, 0.075, fill=c)
        tx(s, x, 2.02, w, 0.28, [P(t1, size=10.5, bold=True, color=c)])
        tx(s, x, 2.34, w + 0.1, 0.32, [P(t2, size=13.5, bold=True, color=NAVY)])
        tx(s, x, 2.74, w - 0.12, 0.9, [P(t3, size=9.5, color=MUTED, ls=1.35)])
    box(s, 1.0, 3.78, 11.3, 0.012, fill=LINE)
    for wk in [1, 4, 8, 12, 16]:
        x = 1.0 + (wk - 1) / 15 * 11.3
        box(s, x, 3.72, 0.01, 0.14, fill=FAINT if wk in (1, 16) else LINE)
        tx(s, x - 0.4, 3.90, 0.8, 0.24, [P('W%d' % wk, size=8.5, color=FAINT, align=PP_ALIGN.CENTER)])
    tx(s, 0.75, 4.30, 5.0, 0.3, [P('阶段标签（Git）', size=10, bold=True, color=TEAL, spc=80)])
    tags = [('v0.1-skeleton', '项目骨架'), ('v0.2-ticket-core', '工单核心'),
            ('v0.3-frontend', '前端页面'), ('v0.4-integration', '联调测试'), ('v0.5-docs', '文档答辩')]
    for i, (t1, t2) in enumerate(tags):
        x = 0.75 + i * 2.4
        b = rr(s, x, 4.66, 2.15, 0.62, fill=WHITE, line=LINE, lw=0.75, radius=0.14)
        tx(s, x + 0.16, 4.74, 1.9, 0.26, [P(t1, size=9.5, bold=True, color=TEAL)])
        tx(s, x + 0.16, 5.00, 1.9, 0.24, [P(t2, size=9, color=MUTED)])
        if i < 4:
            line(s, x + 2.15, 4.97, x + 2.4, 4.97, color=LINE, lw=1.1)
    box(s, 0.75, 5.60, 11.83, 0.62, fill=BG)
    tx(s, 0.98, 5.74, 11.4, 0.36, [P([S('工作量：', size=10.5, bold=True, color=NAVY),
        S('题目给定核心工作量 220~260 小时（16~20 周 × 每周 15~20 小时）；'
          '每周代码与文档提交到 Git 仓库，与《每周进展》文档一一对应。', size=10.5, color=MUTED)])])
    note(s, '进度按 16 周排期，四个阶段各对应一个阶段标签，Git 历史上可以逐个核对。')

    # ---------- 12 指标 ----------
    s = blank(prs)
    header(s, 11, '06　成果与指标', '可复现的量化指标')
    kpis = [('36', '项联调检查', '全部通过（流程 / 权限 / 关闭前置 / 审核可见 / 统计）', TEAL),
            ('0.00', '统计核对误差', '服务量 17 · 完结量 4 · 平均处理时长 40.5h', AMBER),
            ('94.1%', '检索 Top-1', '17 条不同问法样例', TEAL),
            ('100%', '检索 Top-3', '同上，负例 3 条如实记录', CORAL)]
    for i, (n, l, sub, c) in enumerate(kpis):
        x = 0.75 + i * 2.98
        card(s, x, 1.72, 2.78, 1.66, accent=c)
        tx(s, x + 0.26, 1.92, 2.3, 0.6, [P(n, size=30, bold=True, color=NAVY)])
        tx(s, x + 0.26, 2.56, 2.3, 0.3, [P(l, size=11, bold=True, color=c)])
        tx(s, x + 0.26, 2.90, 2.36, 0.42, [P(sub, size=8.5, color=MUTED, ls=1.3)])
    # 消融图
    cd = CategoryChartData()
    cd.categories = ['Top-1 命中率', 'Top-3 命中率']
    cd.add_series('不含 IDF 加权', (11.8, 17.6))
    cd.add_series('含 IDF 加权', (94.1, 100.0))
    gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(0.75), Inches(3.56),
                            Inches(6.55), Inches(2.96), cd)
    ch = gf.chart
    ch.has_title = False
    ch.font.size = Pt(9.5)
    ch.font.name = CN
    ch.font.color.rgb = MUTED
    ch.has_legend = True
    ch.legend.position = XL_LEGEND_POSITION.BOTTOM
    ch.legend.include_in_layout = False
    pl = ch.plots[0]
    pl.gap_width = 90
    pl.overlap = -12
    cols = [FAINT, TEAL]
    for sr, col in zip(pl.series, cols):
        sr.format.fill.solid()
        sr.format.fill.fore_color.rgb = col
    va = ch.value_axis
    va.maximum_scale = 100
    va.minimum_scale = 0
    va.has_major_gridlines = True
    va.major_gridlines.format.line.color.rgb = RGBColor(0xEE, 0xF2, 0xF7)
    va.major_gridlines.format.line.width = Pt(0.5)
    va.tick_labels.font.size = Pt(9)
    va.tick_labels.font.color.rgb = FAINT
    ca = ch.category_axis
    ca.tick_labels.font.size = Pt(10)
    ca.tick_labels.font.color.rgb = INK
    tx(s, 0.75, 6.58, 6.7, 0.3, [P('对照实验：引入 IDF 加权前后，命中率从 11.8% / 17.6% 提升到 94.1% / 100%',
                                    size=9.5, color=MUTED)])
    tx(s, 7.62, 3.60, 5.0, 0.3, [P('如实说明', size=10, bold=True, color=CORAL, spc=80)])
    honest = [('教学模拟数据', '客户、工单、知识条目全部为作者人工编写，不含真实客户信息；指标不代表企业真实效果。'),
              ('检索边界', '只做分词与关键词匹配，不理解同义改写；3 条负例均被给出候选，故候选只给客服核对。'),
              ('测试边界', '未做浏览器端自动化测试与并发压测，界面验证以接口联调与手工走查为主。')]
    for i, (t1, t2) in enumerate(honest):
        y = 3.96 + i * 0.88
        box(s, 7.62, y + 0.08, 0.1, 0.1, fill=CORAL)
        tx(s, 7.88, y, 4.6, 0.28, [P(t1, size=11, bold=True, color=NAVY)])
        tx(s, 7.88, y + 0.28, 4.7, 0.56, [P(t2, size=9, color=MUTED, ls=1.3)])
    note(s, '指标都是可复现的：36 项联调全部通过、统计误差 0.00、检索 Top-1 94.1%、Top-3 100%。'
            '右侧三条是如实说明，也是我准备被追问的地方。')

    # ---------- 13 收尾 ----------
    s = blank(prs, NAVY)
    box(s, 0, 0, W, 0.09, fill=TEAL)
    tx(s, 0.9, 2.28, 11.5, 0.4, [P('开题答辩 · 2026 年 12 月', size=11, bold=True, color=TEAL)])
    tx(s, 0.9, 2.72, 11.6, 0.9, [P('以上是我的汇报，请老师批评指正', size=36, bold=True, color=WHITE)])
    box(s, 0.9, 3.98, 1.05, 0.055, fill=CORAL)
    tx(s, 0.9, 4.36, 11.4, 1.3, [
        P([S('如实说明　', size=11, bold=True, color=RGBColor(0x8F, 0xA8, 0xC6)),
           S('数据为教学模拟数据；检索为关键词匹配，候选仅供客服核对；未做并发压测。',
             size=11, color=RGBColor(0x9D, 0xB8, 0xD6))], sa=8),
        P([S('代码仓库　', size=12, bold=True, color=RGBColor(0x3E, 0xD0, 0xBE)),
           S(REPO_SHORT, size=12, bold=True, color=WHITE),
           S('　公开仓库，可直接访问', size=10, color=RGBColor(0x6F, 0x8A, 0xAC))]),
    ])
    tx(s, 0.9, 6.30, 8.0, 0.4, [P('谢谢！', size=20, bold=True, color=WHITE)])
    for i, (t1, c) in enumerate([('可跟踪', TEAL), ('可归责', AMBER), ('可复用', CORAL)]):
        yy = 2.30 + i * 1.34
        box(s, 10.52, yy + 0.13, 0.2, 0.2, fill=c, shape=MSO_SHAPE.OVAL)
        tx(s, 10.94, yy + 0.07, 1.7, 0.34,
           [P(t1, size=13, bold=True, color=RGBColor(0x6F, 0x8A, 0xAC))])
        if i < 2:
            box(s, 10.61, yy + 0.43, 0.012, 0.9, fill=RGBColor(0x1D, 0x4A, 0x7D))
    note(s, '汇报到此，请老师提问。可能被问到的问题我在陈述稿附录里准备了备答。')

    prs.save(path)
    return path


if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else '开题答辩PPT-定制版.pptx'
    print('saved:', build(out))
