package com.lab.ticket.domain;

import jakarta.persistence.*;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;

import java.time.LocalDateTime;

@Entity
@Table(name = "tickets")
@Getter
@Setter
@NoArgsConstructor
public class Ticket {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(name = "ticket_no", nullable = false, unique = true, length = 24)
    private String ticketNo;

    @Column(nullable = false, length = 100)
    private String subject;

    @Column(name = "question_text", nullable = false, length = 2000)
    private String questionText;

    @Column(nullable = false, length = 32)
    private String category = "其他咨询";

    @Enumerated(EnumType.STRING)
    @Column(nullable = false, length = 10)
    private Enums.Priority priority = Enums.Priority.NORMAL;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false, length = 10)
    private Enums.Channel channel = Enums.Channel.WEB;

    @Column(name = "customer_id", nullable = false)
    private Long customerId;

    @Column(name = "contact_name", nullable = false, length = 32)
    private String contactName = "";

    @Column(name = "contact_phone", nullable = false, length = 20)
    private String contactPhone = "";

    @Enumerated(EnumType.STRING)
    @Column(nullable = false, length = 20)
    private TicketStatus status = TicketStatus.PENDING_ASSIGN;

    @Column(name = "assignee_id")
    private Long assigneeId;

    @Column(name = "created_by", nullable = false)
    private Long createdBy;

    @Column(name = "created_at", nullable = false)
    private LocalDateTime createdAt = LocalDateTime.now();

    @Column(name = "updated_at", nullable = false)
    private LocalDateTime updatedAt = LocalDateTime.now();

    @Column(name = "due_at")
    private LocalDateTime dueAt;

    @Column(name = "paused_seconds", nullable = false)
    private Long pausedSeconds = 0L;

    @Column(name = "pause_started_at")
    private LocalDateTime pauseStartedAt;

    @Column(name = "accepted_at")
    private LocalDateTime acceptedAt;

    @Column(name = "first_response_at")
    private LocalDateTime firstResponseAt;

    @Column(name = "proposed_at")
    private LocalDateTime proposedAt;

    @Column(name = "resolved_at")
    private LocalDateTime resolvedAt;

    @Column(name = "closed_at")
    private LocalDateTime closedAt;

    @Column(name = "closed_by")
    private Long closedBy;

    @Column(name = "close_reason", nullable = false, length = 200)
    private String closeReason = "";

    @Column(name = "reopen_count", nullable = false)
    private Integer reopenCount = 0;

    private Integer satisfaction;

    @Column(name = "dedup_key", length = 64)
    private String dedupKey;

    /** 是否超时：仅对未关闭且已起算的工单有意义，暂停期间按暂停起点冻结。 */
    @Transient
    public boolean isOverdue() {
        if (dueAt == null || status == TicketStatus.CLOSED || status == TicketStatus.RESOLVED) {
            return false;
        }
        LocalDateTime anchor = pauseStartedAt != null ? pauseStartedAt : LocalDateTime.now();
        return dueAt.isBefore(anchor);
    }

    /** 剩余处理秒数（暂停时冻结）。 */
    @Transient
    public Long getRemainingSeconds() {
        if (dueAt == null) {
            return null;
        }
        LocalDateTime anchor = pauseStartedAt != null ? pauseStartedAt : LocalDateTime.now();
        return java.time.Duration.between(anchor, dueAt).getSeconds();
    }
}
