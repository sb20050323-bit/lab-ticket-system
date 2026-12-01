package com.lab.ticket.web;

import com.lab.ticket.domain.*;
import com.lab.ticket.repo.AttachmentRepository;
import com.lab.ticket.repo.CustomerRepository;
import com.lab.ticket.repo.TicketAssignmentRepository;
import com.lab.ticket.repo.TicketConfirmationRepository;
import com.lab.ticket.repo.TicketMessageRepository;
import com.lab.ticket.repo.TicketVisitRepository;
import com.lab.ticket.repo.UserRepository;
import com.lab.ticket.security.LoginUser;
import com.lab.ticket.service.AttachmentService;
import com.lab.ticket.service.AuditService;
import com.lab.ticket.service.TicketService;
import com.lab.ticket.support.BusinessException;
import com.lab.ticket.web.dto.Dtos;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.multipart.MultipartFile;

import java.time.Duration;
import java.util.*;

/** 工单接口：登记、派单/转派、处理意见、客户确认、回访关闭、附件。 */
@RestController
@RequestMapping("/api/tickets")
@RequiredArgsConstructor
public class TicketController {

    private final TicketService ticketService;
    private final AttachmentService attachmentService;
    private final AuditService auditService;
    private final UserRepository userRepository;
    private final CustomerRepository customerRepository;
    private final TicketMessageRepository messageRepository;
    private final TicketAssignmentRepository assignmentRepository;
    private final TicketConfirmationRepository confirmationRepository;
    private final TicketVisitRepository visitRepository;
    private final AttachmentRepository attachmentRepository;

    // ---------------------------------------------------------------- 查询
    @GetMapping
    public List<Map<String, Object>> list(
            @RequestParam(required = false) String status,
            @RequestParam(required = false) Long customerId,
            @RequestParam(required = false) Long assigneeId,
            @RequestParam(defaultValue = "false") boolean onlyOpen,
            @RequestParam(required = false) String keyword) {
        LoginUser me = auditService.currentUser();
        TicketStatus st = (status == null || status.isBlank()) ? null : TicketStatus.valueOf(status);
        return ticketService.search(me, st, customerId, assigneeId, onlyOpen, keyword)
                .stream().map(t -> rowView(me, t)).toList();
    }

    @GetMapping("/{id}")
    public Map<String, Object> detail(@PathVariable Long id) {
        LoginUser me = auditService.currentUser();
        Ticket ticket = ticketService.getVisible(me, id);
        Map<String, Object> view = new LinkedHashMap<>(rowView(me, ticket));
        view.put("questionText", ticket.getQuestionText());
        view.put("contactName", ticket.getContactName());
        view.put("contactPhone", ticket.getContactPhone());
        view.put("customerOrg", customerRepository.findById(ticket.getCustomerId())
                .map(Customer::getOrgName).orElse(""));
        view.put("pausedSeconds", ticket.getPausedSeconds());
        view.put("reopenCount", ticket.getReopenCount());
        view.put("satisfaction", ticket.getSatisfaction());
        view.put("closeReason", ticket.getCloseReason());
        view.put("proposedAt", ticket.getProposedAt());
        view.put("resolvedAt", ticket.getResolvedAt());
        view.put("closedAt", ticket.getClosedAt());
        view.put("firstResponseAt", ticket.getFirstResponseAt());

        view.put("messages", ticketService.messages(me, ticket).stream().map(m -> {
            Map<String, Object> mm = new LinkedHashMap<>();
            mm.put("id", m.getId());
            mm.put("authorName", userName(m.getAuthorId()));
            mm.put("authorRole", m.getAuthorRole().getLabel());
            mm.put("kind", m.getKind().name());
            mm.put("visibility", m.getVisibility().name());
            mm.put("body", m.getBody());
            mm.put("createdAt", m.getCreatedAt());
            return mm;
        }).toList());

        if (me.getRole() != Role.CUSTOMER) {
            view.put("assignments", ticketService.assignments(ticket.getId()).stream().map(a -> {
                Map<String, Object> am = new LinkedHashMap<>();
                am.put("seq", a.getSeq());
                am.put("fromName", a.getFromUserId() == null ? "—" : userName(a.getFromUserId()));
                am.put("toName", userName(a.getToUserId()));
                am.put("reason", a.getReason());
                am.put("assignedAt", a.getAssignedAt());
                am.put("dueAt", a.getDueAt());
                am.put("closedAt", a.getClosedAt());
                am.put("elapsedSeconds", a.getElapsedSeconds());
                am.put("overdue", a.getOverdue());
                return am;
            }).toList());
            view.put("visits", ticketService.visits(ticket.getId()));
        }
        view.put("confirmations", ticketService.confirmations(ticket.getId()).stream().map(c -> {
            Map<String, Object> cm = new LinkedHashMap<>();
            cm.put("result", c.getResult().name());
            cm.put("content", c.getContent());
            cm.put("satisfaction", c.getSatisfaction());
            cm.put("createdAt", c.getCreatedAt());
            cm.put("userName", userName(c.getUserId()));
            return cm;
        }).toList());
        view.put("attachments", attachmentRepository.findByTicketIdOrderByIdAsc(ticket.getId()).stream()
                .map(a -> Map.of("id", a.getId(), "filename", a.getFilename(),
                        "sizeBytes", a.getSizeBytes(), "createdAt", a.getCreatedAt())).toList());
        return view;
    }

    private Map<String, Object> rowView(LoginUser me, Ticket t) {
        Map<String, Object> map = new LinkedHashMap<>();
        map.put("id", t.getId());
        map.put("ticketNo", t.getTicketNo());
        map.put("subject", t.getSubject());
        map.put("category", t.getCategory());
        map.put("priority", t.getPriority().name());
        map.put("priorityLabel", t.getPriority().getLabel());
        map.put("channel", t.getChannel().name());
        map.put("channelLabel", t.getChannel().getLabel());
        map.put("status", t.getStatus().name());
        map.put("statusLabel", t.getStatus().getLabel());
        map.put("customerId", t.getCustomerId());
        map.put("assigneeId", t.getAssigneeId());
        map.put("assigneeName", t.getAssigneeId() == null ? "待分派" : userName(t.getAssigneeId()));
        map.put("createdAt", t.getCreatedAt());
        map.put("updatedAt", t.getUpdatedAt());
        map.put("dueAt", t.getDueAt());
        map.put("overdue", t.isOverdue());
        map.put("remainingSeconds", t.getRemainingSeconds());
        map.put("paused", t.getPauseStartedAt() != null);
        if (me.getRole() != Role.CUSTOMER) {
            map.put("customerOrg", customerRepository.findById(t.getCustomerId())
                    .map(Customer::getOrgName).orElse(""));
        }
        return map;
    }

    private String userName(Long id) {
        return userRepository.findById(id).map(User::getName).orElse("未知用户");
    }

    // ---------------------------------------------------------------- 登记
    @PostMapping
    public Map<String, Object> create(@Valid @RequestBody Dtos.CreateTicketRequest req) {
        LoginUser me = auditService.currentUser();
        Ticket ticket = ticketService.create(me, req);
        return Map.of("id", ticket.getId(), "ticketNo", ticket.getTicketNo(), "status", ticket.getStatus());
    }

    // ------------------------------------------------------- 派单 / 转派
    @PostMapping("/{id}/assign")
    public Map<String, Object> assign(@PathVariable Long id, @RequestBody Dtos.AssignRequest req) {
        LoginUser me = auditService.currentUser();
        Ticket t = ticketService.assign(me, id, req.assigneeId(), req.reason());
        return Map.of("id", t.getId(), "status", t.getStatus(), "assigneeName",
                t.getAssigneeId() == null ? "" : userName(t.getAssigneeId()));
    }

    @PostMapping("/{id}/transfer")
    public Map<String, Object> transfer(@PathVariable Long id, @RequestBody Dtos.AssignRequest req) {
        LoginUser me = auditService.currentUser();
        Ticket t = ticketService.transfer(me, id, req.assigneeId(), req.reason());
        return Map.of("id", t.getId(), "status", t.getStatus(), "assigneeName",
                t.getAssigneeId() == null ? "" : userName(t.getAssigneeId()));
    }

    // ---------------------------------------------------------- 处理意见
    @PostMapping("/{id}/reply")
    public Map<String, Object> reply(@PathVariable Long id, @Valid @RequestBody Dtos.BodyRequest req) {
        LoginUser me = auditService.currentUser();
        ticketService.reply(me, id, req.body());
        return Map.of("ok", true);
    }

    @PostMapping("/{id}/note")
    public Map<String, Object> note(@PathVariable Long id, @Valid @RequestBody Dtos.BodyRequest req) {
        LoginUser me = auditService.currentUser();
        ticketService.addNote(me, id, req.body());
        return Map.of("ok", true);
    }

    @PostMapping("/{id}/request-supplement")
    public Map<String, Object> requestSupplement(@PathVariable Long id,
                                                 @Valid @RequestBody Dtos.BodyRequest req) {
        LoginUser me = auditService.currentUser();
        ticketService.requestSupplement(me, id, req.body());
        return Map.of("ok", true);
    }

    @PostMapping("/{id}/supplement")
    public Map<String, Object> supplement(@PathVariable Long id,
                                          @Valid @RequestBody Dtos.BodyRequest req) {
        LoginUser me = auditService.currentUser();
        ticketService.customerSupplement(me, id, req.body());
        return Map.of("ok", true);
    }

    @PostMapping("/{id}/propose")
    public Map<String, Object> propose(@PathVariable Long id,
                                       @Valid @RequestBody Dtos.BodyRequest req) {
        LoginUser me = auditService.currentUser();
        ticketService.propose(me, id, req.body());
        return Map.of("ok", true);
    }

    // ---------------------------------------------------------- 客户确认
    @PostMapping("/{id}/confirm")
    public Map<String, Object> confirm(@PathVariable Long id,
                                       @RequestBody(required = false) Dtos.ConfirmRequest req) {
        LoginUser me = auditService.currentUser();
        ticketService.customerConfirm(me, id,
                req == null ? "" : req.content(),
                req == null ? null : req.satisfaction());
        return Map.of("ok", true);
    }

    @PostMapping("/{id}/reject")
    public Map<String, Object> reject(@PathVariable Long id,
                                      @RequestBody(required = false) Dtos.ConfirmRequest req) {
        LoginUser me = auditService.currentUser();
        ticketService.customerReject(me, id, req == null ? "" : req.content());
        return Map.of("ok", true);
    }

    // ------------------------------------------------------- 回访关闭
    @PostMapping("/{id}/close")
    public Map<String, Object> close(@PathVariable Long id,
                                     @RequestBody(required = false) Dtos.CloseRequest req) {
        LoginUser me = auditService.currentUser();
        Ticket t = ticketService.closeWithVisit(me, id,
                req == null ? "电话" : req.channel(),
                req == null ? "" : req.content(),
                req == null ? null : req.satisfaction());
        return Map.of("ok", true, "status", t.getStatus());
    }

    @PostMapping("/{id}/reopen")
    public Map<String, Object> reopen(@PathVariable Long id,
                                      @Valid @RequestBody Dtos.ReopenRequest req) {
        LoginUser me = auditService.currentUser();
        ticketService.reopen(me, id, req.reason());
        return Map.of("ok", true);
    }

    @PostMapping("/{id}/cancel")
    public Map<String, Object> cancel(@PathVariable Long id,
                                      @Valid @RequestBody Dtos.BodyRequest req) {
        LoginUser me = auditService.currentUser();
        ticketService.cancel(me, id, req.body());
        return Map.of("ok", true);
    }

    // ------------------------------------------------------------ 附件
    @PostMapping("/{id}/attachments")
    public Map<String, Object> upload(@PathVariable Long id,
                                      @RequestParam("file") MultipartFile file) {
        LoginUser me = auditService.currentUser();
        Ticket ticket = ticketService.getVisible(me, id);
        Attachment att = attachmentService.save(me, ticket.getId(), file);
        return Map.of("id", att.getId(), "filename", att.getFilename(), "sizeBytes", att.getSizeBytes());
    }

    @GetMapping("/{id}/attachments")
    public List<Map<String, Object>> attachments(@PathVariable Long id) {
        LoginUser me = auditService.currentUser();
        ticketService.getVisible(me, id);
        return attachmentRepository.findByTicketIdOrderByIdAsc(id).stream().map(a -> {
            Map<String, Object> row = new LinkedHashMap<>();
            row.put("id", a.getId());
            row.put("filename", a.getFilename());
            row.put("sizeBytes", a.getSizeBytes());
            row.put("createdAt", a.getCreatedAt());
            row.put("sha256", a.getSha256());
            return row;
        }).toList();
    }

    /** 处理时长辅助：返回指定工单的自然处理时长（小时，未关闭返回 null）。 */
    @GetMapping("/{id}/duration")
    public Map<String, Object> duration(@PathVariable Long id) {
        LoginUser me = auditService.currentUser();
        Ticket t = ticketService.getVisible(me, id);
        Double hours = null;
        if (t.getClosedAt() != null) {
            hours = Math.round(Duration.between(t.getCreatedAt(), t.getClosedAt()).getSeconds() / 36.0) / 100.0;
        }
        return Map.of("ticketNo", t.getTicketNo(), "handleHours", hours == null ? "未关闭" : hours);
    }
}
