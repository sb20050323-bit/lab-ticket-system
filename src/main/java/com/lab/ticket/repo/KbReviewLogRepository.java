package com.lab.ticket.repo;

import com.lab.ticket.domain.KbReviewLog;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;

public interface KbReviewLogRepository extends JpaRepository<KbReviewLog, Long> {

    List<KbReviewLog> findByArticleIdOrderByCreatedAtAsc(Long articleId);
}
