package com.lab.ticket.service;

import com.huaban.analysis.jieba.JiebaSegmenter;
import com.lab.ticket.domain.Enums;
import com.lab.ticket.domain.KbArticle;
import com.lab.ticket.domain.Role;
import com.lab.ticket.repo.KbArticleRepository;
import com.lab.ticket.support.BusinessException;
import com.lab.ticket.security.LoginUser;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.*;

/**
 * 知识推荐：对咨询文本分词后，在“已审核发布”的知识条目中做关键词匹配打分，返回最相关的前三条。
 *
 * 打分口径（可解释、无需训练）：
 *   1) 文档向量 = 标准问题分词（权重 1.0） + 检索关键词分词（权重 2.0），
 *      因为关键词是人工标注的检索入口，命中它比命中问题里的普通词更有指示性；
 *   2) 查询向量 = 咨询正文与主题分词（权重 1.0，去停用词与单字虚词）；
 *   3) 得分 = 两个 TF 向量的余弦相似度（0~1），并额外给出命中的关键词，便于客服核对。
 *
 * 注意：候选结果只返回给客服/管理员（客服核对后再回复客户），相似分数只表示文本匹配程度，
 * 不代表答案正确概率。
 */
@Service
@RequiredArgsConstructor
public class RecommendService {

    private static final Set<String> STOPWORDS = Set.of(
            "的", "了", "和", "与", "及", "或", "是", "在", "我", "我们", "你", "你们", "他", "她", "它",
            "有", "没有", "吗", "呢", "吧", "啊", "呀", "请", "请问", "想", "要", "需要", "怎么", "如何",
            "什么", "哪些", "哪个", "为什么", "能否", "可以", "一下", "一个", "这个", "那个", "还有",
            "就是", "以及", "如果", "因为", "所以", "已经", "还没", "现在", "目前", "具体", "一般",
            "大概", "多少", "时候", "时间", "情况", "问题", "方面", "相关", "关于", "对于", "是否");

    private final KbArticleRepository kbArticleRepository;
    private final JiebaSegmenter segmenter = new JiebaSegmenter();

    /** 分词：去停用词、去空白、去中文单字（信息量太低），保留数字与字母。 */
    public List<String> tokens(String text) {
        if (text == null || text.isBlank()) {
            return List.of();
        }
        List<String> out = new ArrayList<>();
        for (String w : segmenter.sentenceProcess(text)) {
            String t = w.trim().toLowerCase(Locale.ROOT);
            if (t.isEmpty() || STOPWORDS.contains(t)) {
                continue;
            }
            if (t.length() == 1) {
                char c = t.charAt(0);
                // 单个汉字（如“能/是/的”）几乎不携带区分度，直接丢弃；数字与英文字母保留
                if (Character.UnicodeScript.of(c) == Character.UnicodeScript.HAN) {
                    continue;
                }
                if (!Character.isDigit(c) && !Character.isLetter(c)) {
                    continue;
                }
            }
            out.add(t);
        }
        return out;
    }

    public record Suggestion(Long articleId, String articleNo, String question, String answer,
                             String category, Long sourceTicketId, String reviewResult,
                             double score, List<String> matchedKeywords) {
    }

    /**
     * 为咨询文本推荐前 k 条已审核知识（默认 3 条）。仅客服与管理员可调用。
     *
     * 打分在余弦基础上引入 IDF（逆文档频率）：语料中越少见的词权重越高，
     * 避免“能/准备/材料”这类高频词把真正有区分度的术语（送样、加急、复检…）淹没。
     */
    @Transactional(readOnly = true)
    public List<Suggestion> suggest(LoginUser user, String query, int limit) {
        if (user.getRole() != Role.AGENT && user.getRole() != Role.ADMIN) {
            throw BusinessException.forbidden("相似答案候选只对客服开放（客服核对后再回复客户）");
        }
        List<String> queryTokens = tokens(query);
        if (queryTokens.isEmpty()) {
            return List.of();
        }

        List<KbArticle> corpus = kbArticleRepository.findByStatus(Enums.KbStatus.PUBLISHED);
        // 1) 先统计文档频率，得到 IDF
        Map<String, Integer> docFreq = new HashMap<>();
        List<Map<String, Double>> docTfs = new ArrayList<>();
        for (KbArticle a : corpus) {
            Map<String, Double> tf = new HashMap<>();
            tokens(a.getQuestion()).forEach(t -> tf.merge(t, 1.0, Double::sum));
            tokens(a.getKeywords()).forEach(t -> tf.merge(t, 2.0, Double::sum));
            docTfs.add(tf);
            for (String t : tf.keySet()) {
                docFreq.merge(t, 1, Integer::sum);
            }
        }
        int n = Math.max(1, corpus.size());
        Map<String, Double> idf = new HashMap<>();
        docFreq.forEach((t, df) -> idf.put(t, Math.log((n + 1.0) / (df + 1.0)) + 1.0));
        double unknownIdf = Math.log(n + 1.0) + 1.0;

        // 2) 查询向量（TF-IDF 权重）
        Map<String, Integer> queryTf = new HashMap<>();
        queryTokens.forEach(t -> queryTf.merge(t, 1, Integer::sum));
        double queryNorm = Math.sqrt(queryTf.entrySet().stream()
                .mapToDouble(e -> {
                    double w = e.getValue() * idf.getOrDefault(e.getKey(), unknownIdf);
                    return w * w;
                }).sum());

        // 3) 逐条打分：TF-IDF 余弦
        List<Suggestion> scored = new ArrayList<>();
        for (int i = 0; i < corpus.size(); i++) {
            KbArticle a = corpus.get(i);
            Map<String, Double> tf = docTfs.get(i);
            if (tf.isEmpty()) {
                continue;
            }
            double dot = 0;
            List<String> matched = new ArrayList<>();
            for (Map.Entry<String, Integer> qe : queryTf.entrySet()) {
                Double docTf = tf.get(qe.getKey());
                if (docTf != null) {
                    double idfValue = idf.getOrDefault(qe.getKey(), unknownIdf);
                    dot += (qe.getValue() * idfValue) * (docTf * idfValue);
                    matched.add(qe.getKey());
                }
            }
            if (dot <= 0) {
                continue;
            }
            double docNorm = Math.sqrt(tf.entrySet().stream()
                    .mapToDouble(e -> {
                        double w = e.getValue() * idf.getOrDefault(e.getKey(), unknownIdf);
                        return w * w;
                    }).sum());
            double score = dot / (queryNorm * docNorm);
            scored.add(new Suggestion(a.getId(), a.getArticleNo(), a.getQuestion(), a.getAnswer(),
                    a.getCategory(), a.getSourceTicketId(),
                    a.getReviewResult() == null ? "" : a.getReviewResult().name(),
                    Math.round(score * 10000) / 10000.0, matched));
        }
        scored.sort(Comparator.comparingDouble(Suggestion::score).reversed());
        return scored.size() > limit ? scored.subList(0, limit) : scored;
    }
}
