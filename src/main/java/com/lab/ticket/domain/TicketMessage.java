package com.lab.ticket.domain;

import jakarta.persistence.*;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;

import java.time.LocalDateTime;

/** 处理意见 / 客户沟通记录。 */
@Entity
@Table(name = "ticket_messages")
@Getter
@Setter
@NoArgsConstructor
public class TicketMessage {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(name = "ticket_id", nullable = false)
    private Long ticketId;

    @Column(name = "author_id", nullable = false)
    private Long authorId;

    @Enumerated(EnumType.STRING)
    @Column(name = "author_role", nullable = false, length = 16)
    private Role authorRole;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false, length = 16)
    private Enums.MessageKind kind;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false, length = 10)
    private Enums.Visibility visibility = Enums.Visibility.CUSTOMER;

    @Column(nullable = false, length = 4000)
    private String body;

    @Column(name = "created_at", nullable = false)
    private LocalDateTime createdAt = LocalDateTime.now();
}
