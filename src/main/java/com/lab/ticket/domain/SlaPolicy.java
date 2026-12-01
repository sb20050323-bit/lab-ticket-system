package com.lab.ticket.domain;

import jakarta.persistence.*;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;

import java.math.BigDecimal;

/** 服务时限策略（按优先级配置，教学数据随库初始化）。 */
@Entity
@Table(name = "sla_policies")
@Getter
@Setter
@NoArgsConstructor
public class SlaPolicy {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(nullable = false, unique = true, length = 10)
    private String priority;

    @Column(name = "first_response_hours", nullable = false, precision = 5, scale = 1)
    private BigDecimal firstResponseHours;

    @Column(name = "resolve_hours", nullable = false, precision = 5, scale = 1)
    private BigDecimal resolveHours;

    @Column(nullable = false, length = 100)
    private String description = "";
}
