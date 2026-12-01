package com.lab.ticket.domain;

import jakarta.persistence.*;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;

import java.time.LocalDateTime;

/** 知识条目：由已处理工单整理，审核通过后进入正式知识库。 */
@Entity
@Table(name = "kb_articles")
@Getter
@Setter
@NoArgsConstructor
public class KbArticle {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(name = "article_no", nullable = false, unique = true, length = 24)
    private String articleNo;

    @Column(nullable = false, length = 200)
    private String question;

    @Column(nullable = false, length = 3000)
    private String answer;

    @Column(nullable = false, length = 32)
    private String category = "其他咨询";

    @Column(nullable = false, length = 300)
    private String keywords = "";

    @Column(name = "source_ticket_id")
    private Long sourceTicketId;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false, length = 16)
    private Enums.KbStatus status = Enums.KbStatus.DRAFT;

    @Column(name = "created_by", nullable = false)
    private Long createdBy;

    @Column(name = "created_at", nullable = false)
    private LocalDateTime createdAt = LocalDateTime.now();

    @Column(name = "updated_at", nullable = false)
    private LocalDateTime updatedAt = LocalDateTime.now();

    @Column(name = "reviewed_by")
    private Long reviewedBy;

    @Column(name = "reviewed_at")
    private LocalDateTime reviewedAt;

    @Enumerated(EnumType.STRING)
    @Column(name = "review_result", length = 16)
    private Enums.ReviewResult reviewResult;

    @Column(name = "review_comment", nullable = false, length = 500)
    private String reviewComment = "";

    @Column(name = "published_at")
    private LocalDateTime publishedAt;

    @Column(name = "usage_count", nullable = false)
    private Integer usageCount = 0;
}
