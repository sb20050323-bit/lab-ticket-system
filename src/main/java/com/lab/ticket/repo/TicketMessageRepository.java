package com.lab.ticket.repo;

import com.lab.ticket.domain.Enums;
import com.lab.ticket.domain.TicketMessage;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;

public interface TicketMessageRepository extends JpaRepository<TicketMessage, Long> {

    List<TicketMessage> findByTicketIdOrderByCreatedAtAscIdAsc(Long ticketId);

    List<TicketMessage> findByTicketIdAndVisibilityOrderByCreatedAtAscIdAsc(
            Long ticketId, Enums.Visibility visibility);

    long countByTicketId(Long ticketId);
}
