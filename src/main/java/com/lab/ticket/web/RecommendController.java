package com.lab.ticket.web;

import com.lab.ticket.security.LoginUser;
import com.lab.ticket.service.AuditService;
import com.lab.ticket.service.RecommendService;
import lombok.RequiredArgsConstructor;
import org.springframework.web.bind.annotation.*;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * 知识推荐接口：输入咨询文本，返回前三条已审核知识及匹配得分。
 * 仅客服/管理员可用（候选条目只展示给客服，客服核对后再回复客户）。
 */
@RestController
@RequestMapping("/api/recommend")
@RequiredArgsConstructor
public class RecommendController {

    private final RecommendService recommendService;
    private final AuditService auditService;

    @GetMapping
    public Map<String, Object> suggest(@RequestParam("q") String query,
                                       @RequestParam(defaultValue = "3") int limit) {
        LoginUser me = auditService.currentUser();
        long start = System.nanoTime();
        List<RecommendService.Suggestion> items = recommendService.suggest(me, query, Math.min(limit, 10));
        long costMs = (System.nanoTime() - start) / 1_000_000;
        Map<String, Object> result = new LinkedHashMap<>();
        result.put("query", query);
        result.put("tokens", recommendService.tokens(query));
        result.put("items", items);
        result.put("candidateCount", items.size());
        result.put("costMs", costMs);
        result.put("note", "匹配得分只表示关键词匹配程度，不代表答案正确概率；请客服核对后再回复客户。");
        return result;
    }
}
