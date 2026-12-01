package com.lab.ticket.service;

import com.lab.ticket.domain.*;
import com.lab.ticket.repo.*;
import com.lab.ticket.security.LoginUser;
import com.lab.ticket.support.BusinessException;
import com.lab.ticket.web.dto.Dtos;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.Duration;
import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.List;

/**
 * 工单业务核心：状态机、责任段计时、对象级权限、关闭前置校验。
 *
 * 关键规则：
 * 1) 派单/转派都开启新的责任段，转派时关闭旧段并结算有效处理时长与是否超时；
 * 2) 进入“待补充/待确认”暂停计时，客户回填后按暂停时长顺延截止时间；
 * 3) 关闭工单（close）必须有客户确认记录（ticket_confirmations.result = CONFIRM）；
 * 4) 业务人员只能处理指派给自己的工单，客户只能看自己单位的工单。
 */
@Service
@RequiredArgsConstructor
public class TicketService {

    private final TicketRepository ticketRepository;
    private final TicketAssignmentRepository assignmentRepository;
    private final TicketMessageRepository messageRepository;
    private final TicketConfirmationRepository confirmationRepository;
    private final TicketVisitRepository visitRepository;
    private final CustomerRepository customerRepository;
    private final UserRepository userRepository;
    private final SlaService slaService;
    private final NumberSequenceRepository numberSequence;
    private final AuditService auditService;

    // ----------------------------------------------------------- 查询
    @Transactional(readOnly = true)
    public List<Ticket> search(LoginUser user, TicketStatus status, Long customerId, Long assigneeId,
                               boolean onlyOpen, String keyword) {
        Long effectiveCustomer = customerId;
        Long effectiveAssignee = assigneeId;
        if (user.getRole() == Role.CUSTOMER) {
            effectiveCustomer = user.getCustomerId();
            if (effectiveCustomer == null) {
                throw BusinessException.forbidden("当前账号未绑定客户档案");
            }
        } else if (user.getRole() == Role.ENGINEER) {
            // 业务人员只看自己的工单（未结案时也允许看到待分派池由客服派单，此处仅看本人名下）
            effectiveAssignee = user.getId();
        }
        String kw = (keyword == null || keyword.isBlank()) ? null : keyword.trim();
        return ticketRepository.search(status, effectiveCustomer, effectiveAssignee, onlyOpen, kw);
    }

    @Transactional(readOnly = true)
    public Ticket get(Long id) {
        return ticketRepository.findById(id)
                .orElseThrow(() -> BusinessException.notFound("工单不存在"));
    }

    @Transactional(readOnly = true)
    public Ticket getVisible(LoginUser user, Long id) {
        Ticket ticket = get(id);
        requireVisible(user, ticket);
        return ticket;
    }

    private void requireVisible(LoginUser user, Ticket ticket) {
        switch (user.getRole()) {
            case ADMIN, AGENT, REVIEWER -> {
                return;
            }
            case CUSTOMER -> {
                if (!ticket.getCustomerId().equals(user.getCustomerId())) {
                    throw BusinessException.forbidden("只能查看本单位的工单");
                }
            }
            case ENGINEER -> {
                if (ticket.getAssigneeId() == null || !ticket.getAssigneeId().equals(user.getId())) {
                    throw BusinessException.forbidden("只能查看指派给自己的工单");
                }
            }
            default -> throw BusinessException.forbidden("无权查看该工单");
        }
    }

    @Transactional(readOnly = true)
    public List<TicketMessage> messages(LoginUser user, Ticket ticket) {
        if (user.getRole() == Role.CUSTOMER) {
            return messageRepository.findByTicketIdAndVisibilityOrderByCreatedAtAscIdAsc(
                    ticket.getId(), Enums.Visibility.CUSTOMER);
        }
        return messageRepository.findByTicketIdOrderByCreatedAtAscIdAsc(ticket.getId());
    }

    // ----------------------------------------------------------- 登记
    @Transactional
    public Ticket create(LoginUser user, Dtos.CreateTicketRequest req) {
        Long customerId;
        Enums.Channel channel;
        if (user.getRole() == Role.CUSTOMER) {
            if (user.getCustomerId() == null) {
                throw BusinessException.forbidden("当前账号未绑定客户档案");
            }
            customerId = user.getCustomerId();
            channel = Enums.Channel.WEB;
        } else if (user.getRole() == Role.AGENT || user.getRole() == Role.ADMIN) {
            if (req.customerId() == null) {
                throw new BusinessException("人工登记必须选择委托单位");
            }
            customerRepository.findById(req.customerId())
                    .orElseThrow(() -> new BusinessException("委托单位不存在"));
            customerId = req.customerId();
            channel = req.channel() == null ? Enums.Channel.PHONE : Enums.Channel.valueOf(req.channel());
        } else {
            throw BusinessException.forbidden("只有客户或客服可以登记咨询");
        }

        if (req.dedupKey() != null && !req.dedupKey().isBlank()) {
            Ticket existing = ticketRepository.findByDedupKey(req.dedupKey()).orElse(null);
            if (existing != null) {
                return existing;   // 幂等：同一提交令牌直接返回原工单
            }
        }

        Customer customer = customerRepository.findById(customerId).orElseThrow();
        Ticket ticket = new Ticket();
        ticket.setTicketNo(numberSequence.nextTicketNo());
        ticket.setSubject(req.subject().trim());
        ticket.setQuestionText(req.questionText().trim());
        ticket.setCategory(req.category() == null || req.category().isBlank() ? "其他咨询" : req.category());
        ticket.setPriority(parsePriority(req.priority(), user));
        ticket.setChannel(channel);
        ticket.setCustomerId(customerId);
        ticket.setContactName(req.contactName() == null || req.contactName().isBlank()
                ? customer.getContactName() : req.contactName());
        ticket.setContactPhone(req.contactPhone() == null || req.contactPhone().isBlank()
                ? customer.getPhone() : req.contactPhone());
        ticket.setStatus(TicketStatus.PENDING_ASSIGN);
        ticket.setCreatedBy(user.getId());
        ticket.setCreatedAt(LocalDateTime.now());
        ticket.setUpdatedAt(LocalDateTime.now());
        ticket.setDedupKey(req.dedupKey());
        Ticket saved = ticketRepository.save(ticket);

        addMessage(saved, user, Enums.MessageKind.SUPPLEMENT,
                Enums.Visibility.CUSTOMER, saved.getQuestionText());
        auditService.record("TICKET_CREATE", "ticket", saved.getTicketNo(),
                "登记来源 " + channel.name() + "：" + saved.getSubject(), null);
        return saved;
    }

    private Enums.Priority parsePriority(String raw, LoginUser user) {
        if (raw == null || raw.isBlank()) {
            return Enums.Priority.NORMAL;
        }
        Enums.Priority p;
        try {
            p = Enums.Priority.valueOf(raw);
        } catch (IllegalArgumentException e) {
            throw new BusinessException("非法的优先级");
        }
        // 客户不能自行把工单标为紧急，需客服确认
        if (user.getRole() == Role.CUSTOMER && p == Enums.Priority.URGENT) {
            return Enums.Priority.NORMAL;
        }
        return p;
    }

    // ----------------------------------------------------------- 派单 / 转派
    @Transactional
    public Ticket assign(LoginUser user, Long ticketId, Long assigneeId, String reason) {
        requireRole(user, Role.AGENT, Role.ADMIN);
        Ticket ticket = get(ticketId);
        if (ticket.getStatus() != TicketStatus.PENDING_ASSIGN) {
            throw BusinessException.conflict("只有“待分派”状态的工单可以派单");
        }
        if (assigneeId == null) {
            throw new BusinessException("请选择处理人");
        }
        User assignee = requireHandler(assigneeId);
        LocalDateTime now = LocalDateTime.now();
        openSegment(ticket, assignee.getId(), user.getId(),
                reason == null || reason.isBlank() ? "首次派单" : reason.trim(), now);
        ticket.setStatus(TicketStatus.PROCESSING);
        ticket.setAssigneeId(assignee.getId());
        ticket.setAcceptedAt(now);
        ticket.setUpdatedAt(now);
        ticketRepository.save(ticket);
        auditService.record("TICKET_ASSIGN", "ticket", ticket.getTicketNo(),
                "派单给 " + assignee.getName() + "（" + reason + "）", null);
        return ticket;
    }

    @Transactional
    public Ticket transfer(LoginUser user, Long ticketId, Long assigneeId, String reason) {
        requireRole(user, Role.AGENT, Role.ADMIN, Role.ENGINEER);
        Ticket ticket = get(ticketId);
        if (reason == null || reason.isBlank()) {
            throw new BusinessException("转派必须填写转派理由");
        }
        if (ticket.getStatus() == TicketStatus.CLOSED || ticket.getStatus() == TicketStatus.RESOLVED) {
            throw BusinessException.conflict("已结案的工单不能转派");
        }
        if (user.getRole() == Role.ENGINEER && !user.getId().equals(ticket.getAssigneeId())) {
            throw BusinessException.forbidden("只能转派自己负责的工单");
        }
        if (assigneeId == null) {
            throw new BusinessException("请选择转派对象");
        }
        if (assigneeId.equals(ticket.getAssigneeId())) {
            throw new BusinessException("转派对象与当前责任人相同");
        }
        User assignee = requireHandler(assigneeId);
        LocalDateTime now = LocalDateTime.now();
        String oldName = ticket.getAssigneeId() == null ? "未分派"
                : userRepository.findById(ticket.getAssigneeId()).map(User::getName).orElse("未知");
        closeSegment(ticket, now);
        if (ticket.getStatus().isPaused()) {
            resumeClock(ticket, now);
        }
        openSegment(ticket, assignee.getId(), user.getId(), "转派：" + reason.trim(), now);
        ticket.setStatus(TicketStatus.PROCESSING);
        ticket.setAssigneeId(assignee.getId());
        ticket.setUpdatedAt(now);
        ticketRepository.save(ticket);
        auditService.record("TICKET_TRANSFER", "ticket", ticket.getTicketNo(),
                "由 " + oldName + " 转派给 " + assignee.getName() + "，理由：" + reason, null);
        return ticket;
    }

    private User requireHandler(Long userId) {
        User u = userRepository.findById(userId)
                .orElseThrow(() -> new BusinessException("处理人不存在"));
        if (!Boolean.TRUE.equals(u.getActive())) {
            throw new BusinessException("处理人已停用");
        }
        if (u.getRole() != Role.ENGINEER && u.getRole() != Role.AGENT) {
            throw new BusinessException("只能指派给业务人员或客服");
        }
        return u;
    }

    // ----------------------------------------------------------- 处理意见
    @Transactional
    public Ticket reply(LoginUser user, Long ticketId, String body) {
        requireRole(user, Role.AGENT, Role.ENGINEER, Role.ADMIN);
        Ticket ticket = get(ticketId);
        requireAssignee(user, ticket);
        if (ticket.getStatus() != TicketStatus.PROCESSING
                && ticket.getStatus() != TicketStatus.WAITING_CUSTOMER) {
            throw BusinessException.conflict("当前状态不能回复客户");
        }
        LocalDateTime now = LocalDateTime.now();
        TicketMessage msg = addMessage(ticket, user, Enums.MessageKind.REPLY,
                Enums.Visibility.CUSTOMER, body);
        if (ticket.getFirstResponseAt() == null) {
            ticket.setFirstResponseAt(now);
        }
        ticket.setUpdatedAt(now);
        ticketRepository.save(ticket);
        auditService.record("TICKET_REPLY", "ticket", ticket.getTicketNo(), body, null);
        return ticket;
    }

    @Transactional
    public Ticket addNote(LoginUser user, Long ticketId, String body) {
        requireRole(user, Role.AGENT, Role.ENGINEER, Role.ADMIN);
        Ticket ticket = get(ticketId);
        addMessage(ticket, user, Enums.MessageKind.NOTE, Enums.Visibility.INTERNAL, body);
        ticket.setUpdatedAt(LocalDateTime.now());
        ticketRepository.save(ticket);
        return ticket;
    }

    @Transactional
    public Ticket requestSupplement(LoginUser user, Long ticketId, String body) {
        requireRole(user, Role.AGENT, Role.ENGINEER, Role.ADMIN);
        Ticket ticket = get(ticketId);
        requireAssignee(user, ticket);
        LocalDateTime now = LocalDateTime.now();
        pauseClock(ticket, now);
        addMessage(ticket, user, Enums.MessageKind.SUPPLEMENT, Enums.Visibility.CUSTOMER,
                "【需要补充】" + body);
        ticket.setStatus(TicketStatus.WAITING_CUSTOMER);
        ticket.setUpdatedAt(now);
        ticketRepository.save(ticket);
        auditService.record("TICKET_REQUEST_SUPPLEMENT", "ticket", ticket.getTicketNo(),
                "转待补充，计时暂停：" + body, null);
        return ticket;
    }

    @Transactional
    public Ticket customerSupplement(LoginUser user, Long ticketId, String body) {
        requireRole(user, Role.CUSTOMER);
        Ticket ticket = get(ticketId);
        requireOwner(user, ticket);
        if (ticket.getStatus() != TicketStatus.WAITING_CUSTOMER) {
            throw BusinessException.conflict("当前状态不是待补充");
        }
        LocalDateTime now = LocalDateTime.now();
        addMessage(ticket, user, Enums.MessageKind.SUPPLEMENT, Enums.Visibility.CUSTOMER, body);
        resumeClock(ticket, now);
        ticket.setStatus(TicketStatus.PROCESSING);
        ticket.setUpdatedAt(now);
        ticketRepository.save(ticket);
        auditService.record("TICKET_SUPPLEMENT", "ticket", ticket.getTicketNo(),
                "客户补充资料，恢复计时", null);
        return ticket;
    }

    @Transactional
    public Ticket propose(LoginUser user, Long ticketId, String body) {
        requireRole(user, Role.AGENT, Role.ENGINEER, Role.ADMIN);
        Ticket ticket = get(ticketId);
        requireAssignee(user, ticket);
        LocalDateTime now = LocalDateTime.now();
        pauseClock(ticket, now);
        addMessage(ticket, user, Enums.MessageKind.PROPOSAL, Enums.Visibility.CUSTOMER, body);
        ticket.setStatus(TicketStatus.WAITING_CONFIRM);
        ticket.setProposedAt(now);
        ticket.setUpdatedAt(now);
        ticketRepository.save(ticket);
        auditService.record("TICKET_PROPOSE", "ticket", ticket.getTicketNo(),
                "提交解决方案，等待客户确认", null);
        return ticket;
    }

    // ----------------------------------------------------------- 客户确认
    @Transactional
    public Ticket customerConfirm(LoginUser user, Long ticketId, String content, Integer satisfaction) {
        requireRole(user, Role.CUSTOMER);
        Ticket ticket = get(ticketId);
        requireOwner(user, ticket);
        if (ticket.getStatus() != TicketStatus.WAITING_CONFIRM) {
            throw BusinessException.conflict("当前状态不是待客户确认");
        }
        LocalDateTime now = LocalDateTime.now();
        TicketConfirmation conf = new TicketConfirmation();
        conf.setTicketId(ticket.getId());
        conf.setUserId(user.getId());
        conf.setResult(Enums.ConfirmResult.CONFIRM);
        conf.setContent(content == null ? "" : content);
        conf.setSatisfaction(satisfaction);
        conf.setCreatedAt(now);
        confirmationRepository.save(conf);

        resumeClock(ticket, now);
        closeSegment(ticket, now);
        ticket.setStatus(TicketStatus.RESOLVED);
        ticket.setResolvedAt(now);
        ticket.setSatisfaction(satisfaction);
        ticket.setUpdatedAt(now);
        ticketRepository.save(ticket);
        addMessage(ticket, user, Enums.MessageKind.CONFIRM, Enums.Visibility.CUSTOMER,
                "【客户确认解决】" + (content == null ? "" : content));
        auditService.record("TICKET_CONFIRM", "ticket", ticket.getTicketNo(),
                "客户确认解决（客户确认记录已生成）", null);
        return ticket;
    }

    @Transactional
    public Ticket customerReject(LoginUser user, Long ticketId, String content) {
        requireRole(user, Role.CUSTOMER);
        Ticket ticket = get(ticketId);
        requireOwner(user, ticket);
        if (ticket.getStatus() != TicketStatus.WAITING_CONFIRM) {
            throw BusinessException.conflict("当前状态不是待客户确认");
        }
        LocalDateTime now = LocalDateTime.now();
        TicketConfirmation conf = new TicketConfirmation();
        conf.setTicketId(ticket.getId());
        conf.setUserId(user.getId());
        conf.setResult(Enums.ConfirmResult.REJECT);
        conf.setContent(content == null ? "" : content);
        conf.setCreatedAt(now);
        confirmationRepository.save(conf);

        resumeClock(ticket, now);
        ticket.setStatus(TicketStatus.PROCESSING);
        ticket.setProposedAt(null);
        ticket.setUpdatedAt(now);
        ticketRepository.save(ticket);
        addMessage(ticket, user, Enums.MessageKind.CONFIRM, Enums.Visibility.CUSTOMER,
                "【客户表示未解决】" + (content == null ? "" : content));
        auditService.record("TICKET_REJECT", "ticket", ticket.getTicketNo(),
                "客户表示未解决，退回处理中", null);
        return ticket;
    }

    // ----------------------------------------------------------- 回访关闭
    @Transactional
    public Ticket closeWithVisit(LoginUser user, Long ticketId, String channel, String content,
                                 Integer satisfaction) {
        requireRole(user, Role.AGENT, Role.ADMIN);
        Ticket ticket = get(ticketId);
        if (ticket.getStatus() != TicketStatus.RESOLVED
                && ticket.getStatus() != TicketStatus.WAITING_CONFIRM) {
            throw BusinessException.conflict("只有“已解决”或“待确认”的工单可以回访关闭");
        }
        // 关闭前置条件：必须存在客户确认记录
        if (!confirmationRepository.existsByTicketIdAndResult(ticket.getId(), Enums.ConfirmResult.CONFIRM)) {
            throw BusinessException.conflict("工单关闭前必须先有客户确认记录（请客户在门户确认解决）");
        }
        LocalDateTime now = LocalDateTime.now();
        resumeClock(ticket, now);
        closeSegment(ticket, now);
        ticket.setStatus(TicketStatus.CLOSED);
        ticket.setClosedAt(now);
        ticket.setClosedBy(user.getId());
        ticket.setCloseReason(content == null || content.isBlank() ? "客户确认解决，回访关闭" : content);
        if (satisfaction != null) {
            ticket.setSatisfaction(satisfaction);
        }
        if (ticket.getResolvedAt() == null) {
            ticket.setResolvedAt(now);
        }
        ticket.setUpdatedAt(now);
        ticketRepository.save(ticket);

        TicketVisit visit = new TicketVisit();
        visit.setTicketId(ticket.getId());
        visit.setAgentId(user.getId());
        visit.setChannel(channel == null || channel.isBlank() ? "电话" : channel);
        visit.setContent(content == null ? "" : content);
        visit.setSatisfaction(satisfaction);
        visit.setCreatedAt(now);
        visitRepository.save(visit);
        auditService.record("TICKET_CLOSE", "ticket", ticket.getTicketNo(),
                "回访关闭：" + visit.getContent(), null);
        return ticket;
    }

    @Transactional
    public Ticket reopen(LoginUser user, Long ticketId, String reason) {
        Ticket ticket = get(ticketId);
        if (ticket.getStatus() != TicketStatus.CLOSED && ticket.getStatus() != TicketStatus.RESOLVED) {
            throw BusinessException.conflict("只有已解决或已关闭的工单可以重新开启");
        }
        if (user.getRole() == Role.CUSTOMER) {
            requireOwner(user, ticket);
        } else if (user.getRole() != Role.AGENT && user.getRole() != Role.ADMIN) {
            throw BusinessException.forbidden("无权重新开启工单");
        }
        if (ticket.getAssigneeId() == null) {
            throw BusinessException.conflict("该工单没有原责任人，请由客服重新派单");
        }
        LocalDateTime now = LocalDateTime.now();
        openSegment(ticket, ticket.getAssigneeId(), user.getId(), "重新开启：" + reason, now);
        ticket.setStatus(TicketStatus.PROCESSING);
        ticket.setResolvedAt(null);
        ticket.setClosedAt(null);
        ticket.setClosedBy(null);
        ticket.setCloseReason("");
        ticket.setProposedAt(null);
        ticket.setPauseStartedAt(null);
        ticket.setReopenCount(ticket.getReopenCount() + 1);
        ticket.setUpdatedAt(now);
        ticketRepository.save(ticket);
        addMessage(ticket, user, Enums.MessageKind.SYSTEM, Enums.Visibility.CUSTOMER,
                "工单重新开启，原因：" + reason);
        auditService.record("TICKET_REOPEN", "ticket", ticket.getTicketNo(), reason, null);
        return ticket;
    }

    @Transactional
    public Ticket cancel(LoginUser user, Long ticketId, String reason) {
        requireRole(user, Role.AGENT, Role.ADMIN);
        Ticket ticket = get(ticketId);
        if (ticket.getStatus() == TicketStatus.CLOSED) {
            throw BusinessException.conflict("工单已关闭");
        }
        LocalDateTime now = LocalDateTime.now();
        resumeClock(ticket, now);
        closeSegment(ticket, now);
        ticket.setStatus(TicketStatus.CLOSED);
        ticket.setClosedAt(now);
        ticket.setClosedBy(user.getId());
        ticket.setCloseReason("作废：" + reason);
        ticket.setUpdatedAt(now);
        ticketRepository.save(ticket);
        auditService.record("TICKET_CANCEL", "ticket", ticket.getTicketNo(), reason, null);
        return ticket;
    }

    // ----------------------------------------------------------- 计时与责任段
    private void openSegment(Ticket ticket, Long toUserId, Long operatorId, String reason,
                             LocalDateTime now) {
        int seq = (int) assignmentRepository.countByTicketId(ticket.getId()) + 1;
        LocalDateTime due = slaService.dueAt(now, ticket.getPriority());
        TicketAssignment seg = new TicketAssignment();
        seg.setTicketId(ticket.getId());
        seg.setSeq(seq);
        seg.setFromUserId(ticket.getAssigneeId());
        seg.setToUserId(toUserId);
        seg.setReason(reason);
        seg.setAssignedBy(operatorId);
        seg.setAssignedAt(now);
        seg.setDueAt(due);
        assignmentRepository.save(seg);
        ticket.setDueAt(due);
    }

    private void closeSegment(Ticket ticket, LocalDateTime now) {
        TicketAssignment seg = assignmentRepository
                .findFirstByTicketIdAndClosedAtIsNullOrderBySeqDesc(ticket.getId()).orElse(null);
        if (seg == null) {
            return;
        }
        long pausedInSegment = ticket.getPausedSeconds() == null ? 0 : ticket.getPausedSeconds();
        if (ticket.getPauseStartedAt() != null) {
            pausedInSegment += Duration.between(ticket.getPauseStartedAt(), now).getSeconds();
        }
        long elapsed = Math.max(0, Duration.between(seg.getAssignedAt(), now).getSeconds() - pausedInSegment);
        long window = Math.max(1, Duration.between(seg.getAssignedAt(), seg.getDueAt()).getSeconds());
        seg.setClosedAt(now);
        seg.setElapsedSeconds(elapsed);
        seg.setOverdue(elapsed > window);
        assignmentRepository.save(seg);
    }

    private void pauseClock(Ticket ticket, LocalDateTime now) {
        if (ticket.getPauseStartedAt() == null) {
            ticket.setPauseStartedAt(now);
        }
    }

    private void resumeClock(Ticket ticket, LocalDateTime now) {
        if (ticket.getPauseStartedAt() == null) {
            return;
        }
        long paused = Duration.between(ticket.getPauseStartedAt(), now).getSeconds();
        ticket.setPausedSeconds((ticket.getPausedSeconds() == null ? 0 : ticket.getPausedSeconds()) + paused);
        if (ticket.getDueAt() != null) {
            ticket.setDueAt(ticket.getDueAt().plusSeconds(paused));
        }
        ticket.setPauseStartedAt(null);
    }

    // ----------------------------------------------------------- 权限与工具
    private void requireRole(LoginUser user, Role... roles) {
        for (Role r : roles) {
            if (user.getRole() == r) {
                return;
            }
        }
        throw BusinessException.forbidden("当前角色（" + user.getRole().getLabel() + "）无权执行该操作");
    }

    private void requireAssignee(LoginUser user, Ticket ticket) {
        if (user.getRole() == Role.ADMIN) {
            return;
        }
        if (ticket.getAssigneeId() == null || !ticket.getAssigneeId().equals(user.getId())) {
            throw BusinessException.forbidden("该工单当前责任人不是你");
        }
    }

    private void requireOwner(LoginUser user, Ticket ticket) {
        if (!ticket.getCustomerId().equals(user.getCustomerId())) {
            throw BusinessException.forbidden("只能操作本单位的工单");
        }
    }

    private TicketMessage addMessage(Ticket ticket, LoginUser user, Enums.MessageKind kind,
                                     Enums.Visibility visibility, String body) {
        TicketMessage msg = new TicketMessage();
        msg.setTicketId(ticket.getId());
        msg.setAuthorId(user.getId());
        msg.setAuthorRole(user.getRole());
        msg.setKind(kind);
        msg.setVisibility(visibility);
        msg.setBody(body);
        msg.setCreatedAt(LocalDateTime.now());
        return messageRepository.save(msg);
    }

    public List<TicketAssignment> assignments(Long ticketId) {
        return assignmentRepository.findByTicketIdOrderBySeqAsc(ticketId);
    }

    public List<TicketConfirmation> confirmations(Long ticketId) {
        return confirmationRepository.findByTicketIdOrderByCreatedAtAsc(ticketId);
    }

    public List<TicketVisit> visits(Long ticketId) {
        return visitRepository.findByTicketIdOrderByCreatedAtAsc(ticketId);
    }

    /** 未关闭工单中的超时清单（供统计与页面标识）。 */
    @Transactional(readOnly = true)
    public List<Ticket> overdueOpen(LoginUser user) {
        List<Ticket> all = search(user, null, null, null, true, null);
        List<Ticket> result = new ArrayList<>();
        for (Ticket t : all) {
            if (t.isOverdue()) {
                result.add(t);
            }
        }
        return result;
    }
}
