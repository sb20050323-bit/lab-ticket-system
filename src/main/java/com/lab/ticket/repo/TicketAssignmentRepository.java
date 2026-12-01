package com.lab.ticket.repo;

import com.lab.ticket.domain.TicketAssignment;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;
import java.util.Optional;

public interface TicketAssignmentRepository extends JpaRepository<TicketAssignment, Long> {

    List<TicketAssignment> findByTicketIdOrderBySeqAsc(Long ticketId);

    Optional<TicketAssignment> findFirstByTicketIdAndClosedAtIsNullOrderBySeqDesc(Long ticketId);

    long countByTicketId(Long ticketId);
}
