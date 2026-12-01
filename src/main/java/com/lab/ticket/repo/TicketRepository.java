package com.lab.ticket.repo;

import com.lab.ticket.domain.Ticket;
import com.lab.ticket.domain.TicketStatus;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

import java.time.LocalDateTime;
import java.util.List;
import java.util.Optional;

public interface TicketRepository extends JpaRepository<Ticket, Long> {

    Optional<Ticket> findByTicketNo(String ticketNo);

    Optional<Ticket> findByDedupKey(String dedupKey);

    List<Ticket> findByCustomerIdOrderByUpdatedAtDesc(Long customerId);

    /** 未关闭工单（含超时标识由业务层计算）：按客户、责任人、关键字筛选。 */
    @Query("""
            select t from Ticket t
            where (:status is null or t.status = :status)
              and (:customerId is null or t.customerId = :customerId)
              and (:assigneeId is null or t.assigneeId = :assigneeId)
              and (:onlyOpen = false or t.status <> com.lab.ticket.domain.TicketStatus.CLOSED)
              and (:keyword is null or t.subject like %:keyword% or t.questionText like %:keyword%
                   or t.ticketNo like %:keyword%)
            order by t.updatedAt desc
            """)
    List<Ticket> search(@Param("status") TicketStatus status,
                        @Param("customerId") Long customerId,
                        @Param("assigneeId") Long assigneeId,
                        @Param("onlyOpen") boolean onlyOpen,
                        @Param("keyword") String keyword);

    long countByStatusNot(TicketStatus status);

    long countByCustomerIdAndStatusNot(Long customerId, TicketStatus status);

    long countByAssigneeIdAndStatusNot(Long assigneeId, TicketStatus status);

    long countByStatus(TicketStatus status);

    long countByResolvedAtBetween(LocalDateTime from, LocalDateTime to);

    long countByCreatedAtBetween(LocalDateTime from, LocalDateTime to);

    long countByDueAtBeforeAndStatusIn(LocalDateTime now, List<TicketStatus> statuses);

    @Query("select t from Ticket t where t.dueAt < :now and t.status in :statuses")
    List<Ticket> findOverdue(@Param("now") LocalDateTime now,
                             @Param("statuses") List<TicketStatus> statuses);

    @Query("select count(t) from Ticket t where t.closedAt >= :from")
    long countClosedSince(@Param("from") LocalDateTime from);
}
