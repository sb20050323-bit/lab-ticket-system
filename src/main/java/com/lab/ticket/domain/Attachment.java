package com.lab.ticket.domain;

import jakarta.persistence.*;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;

import java.time.LocalDateTime;

/** 附件元数据（文件本体存磁盘 upload-dir）。 */
@Entity
@Table(name = "attachments")
@Getter
@Setter
@NoArgsConstructor
public class Attachment {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(name = "ticket_id", nullable = false)
    private Long ticketId;

    @Column(name = "message_id")
    private Long messageId;

    @Column(nullable = false, length = 200)
    private String filename;

    @Column(name = "stored_name", nullable = false, length = 120)
    private String storedName;

    @Column(name = "size_bytes", nullable = false)
    private Long sizeBytes = 0L;

    @Column(name = "content_type", nullable = false, length = 120)
    private String contentType = "";

    @Column(nullable = false, length = 64)
    private String sha256 = "";

    @Column(name = "uploaded_by", nullable = false)
    private Long uploadedBy;

    @Column(name = "created_at", nullable = false)
    private LocalDateTime createdAt = LocalDateTime.now();
}
