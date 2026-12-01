# -*- coding: utf-8 -*-
"""检索方法消融实验：同一批咨询样例下比较"纯词频余弦"与"TF-IDF（含 IDF）余弦"。

做法：从运行中的系统取回正式知识库（PUBLISHED）条目，按与 Java 实现一致的分词口径
重新实现两种打分，在相同样例集上统计 Top-1 / Top-3 命中率与误推荐情况。

用法：
    python tools/ablation_reco.py
"""
import json
import math
import os
import re

import requests

BASE = os.environ.get("BASE", "http://127.0.0.1:8080")

# 与 Java 侧一致的停用词（简表）
STOPWORDS = set("""的 了 和 与 及 或 是 在 我 我们 你 你们 他 她 它 有 没有 吗 呢 吧 啊 呀 请 请问 想 要 需要
怎么 如何 什么 哪些 哪个 为什么 能否 可以 一下 一个 这个 那个 还有 就是 以及 如果 因为 所以 已经 还没
现在 目前 具体 一般 大概 多少 时候 时间 情况 问题 方面 相关 关于 对于 是否""".split())


def tokens(text):
    """粗粒度分词：中文按二元字串切分，数字/英文按整词，去停用词与单字。"""
    text = (text or "").strip()
    if not text:
        return []
    raw = re.findall(r"[0-9A-Za-z]+|[\u4e00-\u9fff]+", text)
    out = []
    for chunk in raw:
        if re.match(r"[0-9A-Za-z]+", chunk):
            out.append(chunk.lower())
            continue
        if len(chunk) == 1:
            continue
        for i in range(len(chunk) - 1):
            bg = chunk[i:i + 2]
            if bg not in STOPWORDS:
                out.append(bg)
    return out


SAMPLES = [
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
    ("能不能保证我们这批产品一定合格", None),
    ("你们招不招检测工程师", None),
    ("能不能当天出报告", None),
]


def score_cosine(query_tokens, docs, use_idf):
    qt = {}
    for t in query_tokens:
        qt[t] = qt.get(t, 0) + 1
    n = max(1, len(docs))
    df = {}
    doc_tf = []
    for d in docs:
        tf = {}
        for t in d["tokens_question"]:
            tf[t] = tf.get(t, 0) + 1
        for t in d["tokens_keywords"]:
            tf[t] = tf.get(t, 0) + 2
        doc_tf.append(tf)
        for t in tf:
            df[t] = df.get(t, 0) + 1
    idf = {t: math.log((n + 1) / (v + 1)) + 1 for t, v in df.items()}
    unknown = math.log(n + 1) + 1

    def w(t, tf):
        return tf * (idf.get(t, unknown) if use_idf else 1.0)

    qn = math.sqrt(sum(w(t, c) ** 2 for t, c in qt.items())) or 1.0
    results = []
    for i, d in enumerate(docs):
        tf = doc_tf[i]
        dot = sum(w(t, c) * w(t, tf.get(t, 0)) for t, c in qt.items() if t in tf)
        dn = math.sqrt(sum(w(t, c) ** 2 for t, c in tf.items())) or 1.0
        score = dot / (qn * dn)
        if score > 0:
            results.append((round(score, 4), d["question"]))
    results.sort(reverse=True)
    return results[:3]


def evaluate(docs, use_idf):
    hit1 = hit3 = pos = 0
    misses, wrongs = [], []
    for query, expect in SAMPLES:
        tops = score_cosine(tokens(query), docs, use_idf)
        questions = [q for _, q in tops]
        if expect:
            pos += 1
            rank = None
            for idx, q in enumerate(questions):
                if expect in q or q in expect:
                    rank = idx + 1
                    break
            if rank == 1:
                hit1 += 1
            if rank and rank <= 3:
                hit3 += 1
            else:
                misses.append((query, expect, tops))
        else:
            if tops:
                wrongs.append((query, tops[0]))
    return {
        "method": "TF-IDF（含 IDF）" if use_idf else "纯词频余弦（无 IDF）",
        "hit1": hit1, "hit3": hit3, "pos": pos,
        "rate1": round(hit1 / pos, 4) if pos else 0,
        "rate3": round(hit3 / pos, 4) if pos else 0,
        "wrong": wrongs, "miss": misses,
    }


def main():
    s = requests.Session()
    s.post(f"{BASE}/api/auth/login", json={"username": "agt01", "password": "123456"})
    arts = s.get(f"{BASE}/api/kb", params={"status": "PUBLISHED"}).json()
    arts = [a for a in arts if not a["question"].startswith("联调测试")]
    docs = [{"articleNo": a["articleNo"], "question": a["question"],
             "tokens_question": tokens(a["question"]),
             "tokens_keywords": tokens(a["keywords"])} for a in arts]
    print(f"正式知识库条目：{len(docs)} 条；样例：{len(SAMPLES)} 条"
          f"（正例 {sum(1 for _, e in SAMPLES if e)}，负例 {sum(1 for _, e in SAMPLES if not e)}）")
    results = [evaluate(docs, False), evaluate(docs, True)]
    for r in results:
        print(f"\n[{r['method']}] Top-1 {r['hit1']}/{r['pos']} = {r['rate1']:.1%}；"
              f"Top-3 {r['hit3']}/{r['pos']} = {r['rate3']:.1%}；误推荐 {len(r['wrong'])} 条")
        for q, tops in r["wrong"]:
            print(f"    误推荐：{q} -> {tops}")
        for q, exp, tops in r["miss"]:
            print(f"    错配：{q}（预期 {exp}）实际 {[t[1] for t in tops]}")

    out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                       "docs", "检索消融结果.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump({"corpus": len(docs), "samples": len(SAMPLES),
                   "results": [{k: v for k, v in r.items() if k not in ("wrong", "miss")}
                               | {"wrong": len(r["wrong"]), "miss": len(r["miss"])}
                               for r in results]}, fh, ensure_ascii=False, indent=2)
    print(f"\n已写入 {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
