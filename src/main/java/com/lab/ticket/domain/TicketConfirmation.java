package com.lab.ticket.domain;

import jakarta.persistence.*;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;

import java.time.LocalDateTime;

/** 客户确认记录：工单进入 CLOSED 前必须存在一条 result=CONFIRM 的记录。 */
@Entity
@Table(name = "ticket_confirmations")
@Getter
@Setter
@NoArgsConstructor
public class TicketConfirmation {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(name = "ticket_id", nullable = false)
    private Long ticketId;

    @Column(name = "user_id", nullable = false)
    private Long userId;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false, length = 16)
    private Enums.ConfirmResult result;

    @Column(nullable = false, length = 500)
    private String content = "";

    private Integer satisfaction;

    @Column(name = "created_at", nullable = false)
    private LocalDateTime createdAt = LocalDateTime.now();
}
