package com.lab.ticket.service;

import com.lab.ticket.domain.Ticket;
import com.lab.ticket.domain.TicketStatus;
import com.lab.ticket.repo.TicketAssignmentRepository;
import com.lab.ticket.repo.TicketRepository;
import com.lab.ticket.security.LoginUser;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.Duration;
import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * 统计：服务量（受理总量）、完结量、处理时长，以及未关闭工单的超时清单。
 *
 * 处理时长口径（与论文、测试记录一致）：
 *   - 工单处理时长 = 关闭时间 − 创建时间（自然时长，含等待客户时间）；
 *   - 有效处理时长 = 责任段 elapsed_seconds（扣除等待客户的暂停时间）；
 *   - 首次响应时长 = 首次回复时间 − 创建时间。
 */
@Service
@RequiredArgsConstructor
public class StatsService {

    private final TicketRepository ticketRepository;
    private final TicketAssignmentRepository assignmentRepository;
    private final TicketService ticketService;

    @Transactional(readOnly = true)
    public Map<String, Object> summary(LoginUser user, Long customerId, Long assigneeId) {
        List<Ticket> tickets = ticketService.search(user, null, customerId, assigneeId, false, null);
        long total = tickets.size();
        long open = tickets.stream().filter(t -> t.getStatus() != TicketStatus.CLOSED).count();
        long closed = tickets.stream().filter(t -> t.getStatus() == TicketStatus.CLOSED).count();
        long resolvedNotClosed = tickets.stream().filter(t -> t.getStatus() == TicketStatus.RESOLVED).count();
        long overdue = tickets.stream().filter(Ticket::isOverdue).count();

        List<Double> handleHours = new ArrayList<>();
        List<Double> firstRespHours = new ArrayList<>();
        List<Map<String, Object>> detail = new ArrayList<>();
        for (Ticket t : tickets) {
            Double handle = null;
            if (t.getClosedAt() != null) {
                handle = round2(seconds(t.getCreatedAt(), t.getClosedAt()) / 3600.0);
                handleHours.add(handle);
            }
            Double firstResp = null;
            if (t.getFirstResponseAt() != null) {
                firstResp = round2(seconds(t.getCreatedAt(), t.getFirstResponseAt()) / 3600.0);
                firstRespHours.add(firstResp);
            }
            long segSeconds = assignmentRepository.findByTicketIdOrderBySeqAsc(t.getId()).stream()
                    .filter(s -> s.getElapsedSeconds() != null)
                    .mapToLong(s -> s.getElapsedSeconds()).sum();
            Map<String, Object> row = new LinkedHashMap<>();
            row.put("ticketNo", t.getTicketNo());
            row.put("subject", t.getSubject());
            row.put("status", t.getStatus().name());
            row.put("priority", t.getPriority().name());
            row.put("createdAt", t.getCreatedAt());
            row.put("closedAt", t.getClosedAt());
            row.put("handleHours", handle);
            row.put("firstResponseHours", firstResp);
            row.put("segmentSeconds", segSeconds);
            row.put("overdue", t.isOverdue());
            detail.add(row);
        }

        Map<String, Object> result = new LinkedHashMap<>();
        result.put("serviceCount", total);           // 服务量：受理的工单总数
        result.put("openCount", open);               // 未关闭
        result.put("closedCount", closed);           // 完结量
        result.put("resolvedCount", resolvedNotClosed);
        result.put("overdueCount", overdue);         // 未关闭且超时
        result.put("avgHandleHours", average(handleHours));
        result.put("avgFirstResponseHours", average(firstRespHours));
        result.put("detail", detail);
        return result;
    }

    private long seconds(LocalDateTime from, LocalDateTime to) {
        if (from == null || to == null) {
            return 0;
        }
        return Math.max(0, Duration.between(from, to).getSeconds());
    }

    private Double average(List<Double> values) {
        if (values.isEmpty()) {
            return null;
        }
        return round2(values.stream().mapToDouble(Double::doubleValue).average().orElse(0));
    }

    private double round2(double v) {
        return Math.round(v * 100) / 100.0;
    }
}
