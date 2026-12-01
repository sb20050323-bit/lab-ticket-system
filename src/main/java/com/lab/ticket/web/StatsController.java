package com.lab.ticket.web;

import com.lab.ticket.security.LoginUser;
import com.lab.ticket.service.AuditService;
import com.lab.ticket.service.StatsService;
import com.lab.ticket.service.TicketService;
import lombok.RequiredArgsConstructor;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;
import java.util.Map;

/** 统计接口：服务量、完结量、处理时长、超时清单。 */
@RestController
@RequestMapping("/api/stats")
@RequiredArgsConstructor
public class StatsController {

    private final StatsService statsService;
    private final TicketService ticketService;
    private final AuditService auditService;

    @GetMapping("/summary")
    public Map<String, Object> summary(@RequestParam(required = false) Long customerId,
                                       @RequestParam(required = false) Long assigneeId) {
        LoginUser me = auditService.currentUser();
        return statsService.summary(me, customerId, assigneeId);
    }

    /** 未关闭工单中的超时清单（页面超时标识与统计共用同一判定）。 */
    @GetMapping("/overdue")
    public List<Map<String, Object>> overdue() {
        LoginUser me = auditService.currentUser();
        return ticketService.overdueOpen(me).stream().map(t -> {
            Map<String, Object> row = new java.util.LinkedHashMap<>();
            row.put("ticketNo", t.getTicketNo());
            row.put("subject", t.getSubject());
            row.put("status", t.getStatus().name());
            row.put("dueAt", t.getDueAt());
            row.put("assigneeId", t.getAssigneeId() == null ? 0L : t.getAssigneeId());
            return row;
        }).toList();
    }
}
