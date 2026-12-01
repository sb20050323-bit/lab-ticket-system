package com.lab.ticket.repo;

import com.lab.ticket.domain.Enums;
import com.lab.ticket.domain.TicketConfirmation;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;
import java.util.Optional;

public interface TicketConfirmationRepository extends JpaRepository<TicketConfirmation, Long> {

    List<TicketConfirmation> findByTicketIdOrderByCreatedAtAsc(Long ticketId);

    boolean existsByTicketIdAndResult(Long ticketId, Enums.ConfirmResult result);

    Optional<TicketConfirmation> findFirstByTicketIdAndResultOrderByCreatedAtDesc(
            Long ticketId, Enums.ConfirmResult result);
}
