package com.lab.ticket.service;

import com.lab.ticket.domain.Enums;
import com.lab.ticket.domain.KbArticle;
import com.lab.ticket.domain.KbReviewLog;
import com.lab.ticket.domain.Role;
import com.lab.ticket.domain.Ticket;
import com.lab.ticket.repo.KbArticleRepository;
import com.lab.ticket.repo.KbReviewLogRepository;
import com.lab.ticket.repo.NumberSequenceRepository;
import com.lab.ticket.repo.TicketRepository;
import com.lab.ticket.security.LoginUser;
import com.lab.ticket.support.BusinessException;
import com.lab.ticket.web.dto.Dtos;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDateTime;
import java.util.List;

/**
 * 知识条目：从已处理工单整理 → 提交审核 → 审核通过进入正式知识库（PUBLISHED）。
 *
 * 可见范围：
 *  - PUBLISHED：客服、业务人员、知识审核、管理员可查询（客户不可查询，属内部知识）；
 *  - DRAFT / PENDING / REJECTED：仅创建人与审核/管理员可见；
 *  - ARCHEIVED：不参与检索。
 */
@Service
@RequiredArgsConstructor
public class KnowledgeService {

    private final KbArticleRepository kbArticleRepository;
    private final KbReviewLogRepository reviewLogRepository;
    private final TicketRepository ticketRepository;
    private final NumberSequenceRepository numberSequence;
    private final AuditService auditService;

    @Transactional(readOnly = true)
    public List<KbArticle> list(LoginUser user, Enums.KbStatus status, String keyword) {
        requireStaff(user);
        String kw = (keyword == null || keyword.isBlank()) ? null : keyword.trim();
        if (status == null) {
            return kbArticleRepository.search(null, kw).stream()
                    .filter(a -> visible(user, a))
                    .toList();
        }
        return kbArticleRepository.search(status, kw).stream()
                .filter(a -> visible(user, a))
                .toList();
    }

    private boolean visible(LoginUser user, KbArticle article) {
        if (article.getStatus() == Enums.KbStatus.PUBLISHED) {
            return true;
        }
        return user.getRole() == Role.ADMIN || user.getRole() == Role.REVIEWER
                || user.getId().equals(article.getCreatedBy());
    }

    @Transactional(readOnly = true)
    public KbArticle get(LoginUser user, Long id) {
        requireStaff(user);
        KbArticle article = kbArticleRepository.findById(id)
                .orElseThrow(() -> BusinessException.notFound("知识条目不存在"));
        if (!visible(user, article)) {
            throw BusinessException.forbidden("该条目尚未审核发布，无权查看");
        }
        return article;
    }

    /** 从已处理工单整理：只能针对已解决或已关闭的工单，且记录来源工单。 */
    @Transactional
    public KbArticle createFromTicket(LoginUser user, Long ticketId, String question, String answer,
                                      String keywords) {
        requireStaff(user);
        Ticket ticket = ticketRepository.findById(ticketId)
                .orElseThrow(() -> BusinessException.notFound("工单不存在"));
        if (ticket.getStatus() != com.lab.ticket.domain.TicketStatus.RESOLVED
                && ticket.getStatus() != com.lab.ticket.domain.TicketStatus.CLOSED) {
            throw BusinessException.conflict("只有已解决或已关闭的工单可以整理为知识条目");
        }
        Dtos.KbCreateRequest req = new Dtos.KbCreateRequest(
                question == null || question.isBlank() ? ticket.getSubject() : question,
                answer, ticket.getCategory(), keywords, ticketId);
        return create(user, req);
    }

    @Transactional
    public KbArticle create(LoginUser user, Dtos.KbCreateRequest req) {
        requireStaff(user);
        if (req.question() == null || req.question().trim().length() < 6) {
            throw new BusinessException("标准问题至少 6 个字");
        }
        if (req.answer() == null || req.answer().trim().length() < 20) {
            throw new BusinessException("标准答案至少 20 个字");
        }
        KbArticle article = new KbArticle();
        article.setArticleNo(numberSequence.nextArticleNo());
        article.setQuestion(req.question().trim());
        article.setAnswer(req.answer().trim());
        article.setCategory(req.category() == null || req.category().isBlank() ? "其他咨询" : req.category());
        article.setKeywords(req.keywords() == null ? "" : req.keywords().trim());
        article.setSourceTicketId(req.sourceTicketId());
        article.setStatus(Enums.KbStatus.DRAFT);
        article.setCreatedBy(user.getId());
        article.setCreatedAt(LocalDateTime.now());
        article.setUpdatedAt(LocalDateTime.now());
        KbArticle saved = kbArticleRepository.save(article);
        auditService.record("KB_CREATE", "kb", saved.getArticleNo(),
                "来源工单 " + (req.sourceTicketId() == null ? "无" : req.sourceTicketId()), null);
        return saved;
    }

    @Transactional
    public KbArticle submit(LoginUser user, Long id) {
        requireStaff(user);
        KbArticle article = kbArticleRepository.findById(id)
                .orElseThrow(() -> BusinessException.notFound("知识条目不存在"));
        if (article.getStatus() != Enums.KbStatus.DRAFT && article.getStatus() != Enums.KbStatus.REJECTED) {
            throw BusinessException.conflict("只有草稿或已退回的条目可以提交审核");
        }
        article.setStatus(Enums.KbStatus.PENDING);
        article.setUpdatedAt(LocalDateTime.now());
        kbArticleRepository.save(article);
        auditService.record("KB_SUBMIT", "kb", article.getArticleNo(), "提交审核", null);
        return article;
    }

    /** 审核：通过后进入正式知识库（PUBLISHED），退回则留在 REJECTED，均留痕审核结果。 */
    @Transactional
    public KbArticle review(LoginUser user, Long id, String result, String comment) {
        if (user.getRole() != Role.REVIEWER && user.getRole() != Role.ADMIN) {
            throw BusinessException.forbidden("只有知识审核或管理员可以审核知识条目");
        }
        KbArticle article = kbArticleRepository.findById(id)
                .orElseThrow(() -> BusinessException.notFound("知识条目不存在"));
        if (article.getStatus() != Enums.KbStatus.PENDING) {
            throw BusinessException.conflict("只有待审核状态的条目可以审核");
        }
        Enums.ReviewResult reviewResult;
        try {
            reviewResult = Enums.ReviewResult.valueOf(result);
        } catch (IllegalArgumentException e) {
            throw new BusinessException("审核结果只能是 APPROVED 或 REJECTED");
        }
        LocalDateTime now = LocalDateTime.now();
        article.setReviewedBy(user.getId());
        article.setReviewedAt(now);
        article.setReviewResult(reviewResult);
        article.setReviewComment(comment == null ? "" : comment);
        if (reviewResult == Enums.ReviewResult.APPROVED) {
            article.setStatus(Enums.KbStatus.PUBLISHED);
            article.setPublishedAt(now);
        } else {
            if (comment == null || comment.isBlank()) {
                throw new BusinessException("退回必须填写审核意见");
            }
            article.setStatus(Enums.KbStatus.REJECTED);
        }
        article.setUpdatedAt(now);
        kbArticleRepository.save(article);

        KbReviewLog log = new KbReviewLog();
        log.setArticleId(article.getId());
        log.setReviewerId(user.getId());
        log.setResult(reviewResult.name());
        log.setComment(comment == null ? "" : comment);
        log.setCreatedAt(now);
        reviewLogRepository.save(log);
        auditService.record("KB_REVIEW", "kb", article.getArticleNo(),
                reviewResult.name() + "：" + (comment == null ? "" : comment), null);
        return article;
    }

    @Transactional
    public KbArticle archive(LoginUser user, Long id) {
        if (user.getRole() != Role.REVIEWER && user.getRole() != Role.ADMIN) {
            throw BusinessException.forbidden("只有知识审核或管理员可以下线知识条目");
        }
        KbArticle article = kbArticleRepository.findById(id)
                .orElseThrow(() -> BusinessException.notFound("知识条目不存在"));
        article.setStatus(Enums.KbStatus.ARCHIVED);
        article.setUpdatedAt(LocalDateTime.now());
        kbArticleRepository.save(article);
        auditService.record("KB_ARCHIVE", "kb", article.getArticleNo(), "下线", null);
        return article;
    }

    @Transactional
    public void markAdopted(LoginUser user, Long id) {
        requireStaff(user);
        kbArticleRepository.findById(id).ifPresent(a -> {
            a.setUsageCount(a.getUsageCount() + 1);
            kbArticleRepository.save(a);
        });
    }

    @Transactional(readOnly = true)
    public List<KbReviewLog> reviewLogs(LoginUser user, Long id) {
        requireStaff(user);
        return reviewLogRepository.findByArticleIdOrderByCreatedAtAsc(id);
    }

    /** 正式知识库（已发布）列表：供授权角色查询。 */
    @Transactional(readOnly = true)
    public List<KbArticle> published(LoginUser user) {
        requireStaff(user);
        return kbArticleRepository.findByStatus(Enums.KbStatus.PUBLISHED);
    }

    private void requireStaff(LoginUser user) {
        if (user.getRole() == Role.CUSTOMER) {
            throw BusinessException.forbidden("客户无权访问知识库管理功能");
        }
    }
}
