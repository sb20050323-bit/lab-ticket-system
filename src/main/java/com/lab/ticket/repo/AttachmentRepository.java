package com.lab.ticket.repo;

import com.lab.ticket.domain.Attachment;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;

public interface AttachmentRepository extends JpaRepository<Attachment, Long> {

    List<Attachment> findByTicketIdOrderByIdAsc(Long ticketId);
}
