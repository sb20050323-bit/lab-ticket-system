package com.lab.ticket.domain;

import jakarta.persistence.*;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;

import java.time.LocalDateTime;

/** 知识审核留痕（记录审核结果，可追溯到审核人）。 */
@Entity
@Table(name = "kb_review_logs")
@Getter
@Setter
@NoArgsConstructor
public class KbReviewLog {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(name = "article_id", nullable = false)
    private Long articleId;

    @Column(name = "reviewer_id", nullable = false)
    private Long reviewerId;

    @Column(nullable = false, length = 16)
    private String result;

    @Column(nullable = false, length = 500)
    private String comment = "";

    @Column(name = "created_at", nullable = false)
    private LocalDateTime createdAt = LocalDateTime.now();
}
