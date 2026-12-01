package com.lab.ticket.service;

import com.lab.ticket.domain.Enums;
import com.lab.ticket.domain.SlaPolicy;
import com.lab.ticket.repo.SlaPolicyRepository;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;

import java.math.BigDecimal;
import java.time.LocalDateTime;

/** 服务时限：按优先级读取策略表，计算出首次响应与办理截止时间。 */
@Service
@RequiredArgsConstructor
public class SlaService {

    private final SlaPolicyRepository slaPolicyRepository;

    public SlaPolicy policy(Enums.Priority priority) {
        return slaPolicyRepository.findByPriority(priority.name()).orElseGet(() -> {
            SlaPolicy fallback = new SlaPolicy();
            fallback.setPriority(priority.name());
            fallback.setFirstResponseHours(BigDecimal.valueOf(4));
            fallback.setResolveHours(BigDecimal.valueOf(24));
            fallback.setDescription("默认策略");
            return fallback;
        });
    }

    /** 截止时间 = 基准时间 + 办理时限（小时）。 */
    public LocalDateTime dueAt(LocalDateTime base, Enums.Priority priority) {
        double hours = policy(priority).getResolveHours().doubleValue();
        return base.plusSeconds((long) Math.round(hours * 3600));
    }

    /** 首次响应时限（小时）。 */
    public double firstResponseHours(Enums.Priority priority) {
        return policy(priority).getFirstResponseHours().doubleValue();
    }
}
