package com.lab.ticket.repo;

import com.lab.ticket.domain.Attachment;
import com.lab.ticket.domain.TicketVisit;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;

public interface TicketVisitRepository extends JpaRepository<TicketVisit, Long> {

    List<TicketVisit> findByTicketIdOrderByCreatedAtAsc(Long ticketId);
}
