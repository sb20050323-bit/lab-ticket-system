package com.lab.ticket.repo;

import jakarta.persistence.EntityManager;
import jakarta.persistence.PersistenceContext;
import org.springframework.stereotype.Repository;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDate;
import java.time.format.DateTimeFormatter;

/**
 * 业务单号生成：counters 表按“类型:日期”原子自增，避免并发重号。
 * 工单号形如 LT202611130001，知识编号形如 KB20261113001。
 */
@Repository
public class NumberSequenceRepository {

    private static final DateTimeFormatter DAY = DateTimeFormatter.ofPattern("yyyyMMdd");

    @PersistenceContext
    private EntityManager em;

    @Transactional
    public String nextTicketNo() {
        return "LT" + next("ticket", 4);
    }

    @Transactional
    public String nextArticleNo() {
        return "KB" + next("kb", 3);
    }

    private String next(String type, int width) {
        String day = LocalDate.now().format(DAY);
        String name = type + ":" + day;
        em.createNativeQuery("""
                        INSERT INTO counters(name, value) VALUES (:name, 1)
                        ON DUPLICATE KEY UPDATE value = value + 1
                        """)
                .setParameter("name", name)
                .executeUpdate();
        Object value = em.createNativeQuery("SELECT value FROM counters WHERE name = :name")
                .setParameter("name", name)
                .getSingleResult();
        long seq = ((Number) value).longValue();
        return day + String.format("%0" + width + "d", seq);
    }
}
