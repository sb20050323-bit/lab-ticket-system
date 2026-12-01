package com.lab.ticket.service;

import com.lab.ticket.domain.AuditLog;
import com.lab.ticket.repo.AuditLogRepository;
import com.lab.ticket.security.LoginUser;
import lombok.RequiredArgsConstructor;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.stereotype.Service;

import java.time.LocalDateTime;

/** 审计留痕与当前登录用户的取用。 */
@Service
@RequiredArgsConstructor
public class AuditService {

    private final AuditLogRepository auditLogRepository;

    public LoginUser currentUser() {
        Object principal = SecurityContextHolder.getContext().getAuthentication() == null
                ? null : SecurityContextHolder.getContext().getAuthentication().getPrincipal();
        if (principal instanceof LoginUser lu) {
            return lu;
        }
        throw new com.lab.ticket.support.BusinessException("请先登录", 401);
    }

    public void record(String action, String targetType, String targetId, String detail, String ip) {
        LoginUser user = null;
        try {
            user = currentUser();
        } catch (RuntimeException ignored) {
            // 匿名事件（如登录失败）不要求有登录主体
        }
        AuditLog log = new AuditLog();
        log.setActorId(user == null ? null : user.getId());
        log.setActorRole(user == null ? "" : user.getRole().name());
        log.setAction(action);
        log.setTargetType(targetType);
        log.setTargetId(targetId);
        log.setDetail(detail == null ? "" : detail);
        log.setIp(ip == null ? "" : ip);
        log.setCreatedAt(LocalDateTime.now());
        auditLogRepository.save(log);
    }
}
