package com.lab.ticket.web;

import com.lab.ticket.domain.Enums;
import com.lab.ticket.domain.KbArticle;
import com.lab.ticket.security.LoginUser;
import com.lab.ticket.service.AuditService;
import com.lab.ticket.service.KnowledgeService;
import com.lab.ticket.web.dto.Dtos;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.web.bind.annotation.*;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** 知识条目接口：整理、提交审核、审核（进入正式知识库）、下线、查询。 */
@RestController
@RequestMapping("/api/kb")
@RequiredArgsConstructor
public class KnowledgeController {

    private final KnowledgeService knowledgeService;
    private final AuditService auditService;

    @GetMapping
    public List<Map<String, Object>> list(@RequestParam(required = false) String status,
                                          @RequestParam(required = false) String keyword) {
        LoginUser me = auditService.currentUser();
        Enums.KbStatus st = (status == null || status.isBlank()) ? null : Enums.KbStatus.valueOf(status);
        return knowledgeService.list(me, st, keyword).stream().map(this::view).toList();
    }

    /** 正式知识库（已审核发布）—供授权角色查询。 */
    @GetMapping("/published")
    public List<Map<String, Object>> published() {
        LoginUser me = auditService.currentUser();
        return knowledgeService.published(me).stream().map(this::view).toList();
    }

    @GetMapping("/{id}")
    public Map<String, Object> get(@PathVariable Long id) {
        LoginUser me = auditService.currentUser();
        Map<String, Object> map = view(knowledgeService.get(me, id));
        map.put("reviewLogs", knowledgeService.reviewLogs(me, id));
        return map;
    }

    @PostMapping
    public Map<String, Object> create(@Valid @RequestBody Dtos.KbCreateRequest req) {
        LoginUser me = auditService.currentUser();
        return view(knowledgeService.create(me, req));
    }

    @PostMapping("/from-ticket/{ticketId}")
    public Map<String, Object> createFromTicket(@PathVariable Long ticketId,
                                                @RequestBody(required = false) Dtos.KbCreateRequest req) {
        LoginUser me = auditService.currentUser();
        return view(knowledgeService.createFromTicket(me, ticketId,
                req == null ? null : req.question(),
                req == null ? null : req.answer(),
                req == null ? null : req.keywords()));
    }

    @PostMapping("/{id}/submit")
    public Map<String, Object> submit(@PathVariable Long id) {
        LoginUser me = auditService.currentUser();
        return view(knowledgeService.submit(me, id));
    }

    @PostMapping("/{id}/review")
    public Map<String, Object> review(@PathVariable Long id,
                                      @Valid @RequestBody Dtos.KbReviewRequest req) {
        LoginUser me = auditService.currentUser();
        return view(knowledgeService.review(me, id, req.result(), req.comment()));
    }

    @PostMapping("/{id}/archive")
    public Map<String, Object> archive(@PathVariable Long id) {
        LoginUser me = auditService.currentUser();
        return view(knowledgeService.archive(me, id));
    }

    @PostMapping("/{id}/adopt")
    public Map<String, Object> adopt(@PathVariable Long id) {
        LoginUser me = auditService.currentUser();
        knowledgeService.markAdopted(me, id);
        return Map.of("ok", true);
    }

    private Map<String, Object> view(KbArticle a) {
        Map<String, Object> map = new LinkedHashMap<>();
        map.put("id", a.getId());
        map.put("articleNo", a.getArticleNo());
        map.put("question", a.getQuestion());
        map.put("answer", a.getAnswer());
        map.put("category", a.getCategory());
        map.put("keywords", a.getKeywords());
        map.put("sourceTicketId", a.getSourceTicketId());
        map.put("status", a.getStatus().name());
        map.put("statusLabel", a.getStatus().getLabel());
        map.put("createdBy", a.getCreatedBy());
        map.put("createdAt", a.getCreatedAt());
        map.put("updatedAt", a.getUpdatedAt());
        map.put("reviewedBy", a.getReviewedBy());
        map.put("reviewedAt", a.getReviewedAt());
        map.put("reviewResult", a.getReviewResult() == null ? null : a.getReviewResult().name());
        map.put("reviewComment", a.getReviewComment());
        map.put("publishedAt", a.getPublishedAt());
        map.put("usageCount", a.getUsageCount());
        return map;
    }
}
