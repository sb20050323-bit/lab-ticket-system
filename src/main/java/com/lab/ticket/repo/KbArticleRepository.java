package com.lab.ticket.repo;

import com.lab.ticket.domain.Enums;
import com.lab.ticket.domain.KbArticle;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

import java.util.List;
import java.util.Optional;

public interface KbArticleRepository extends JpaRepository<KbArticle, Long> {

    Optional<KbArticle> findByArticleNo(String articleNo);

    List<KbArticle> findByStatusOrderByUpdatedAtDesc(Enums.KbStatus status);

    List<KbArticle> findAllByOrderByUpdatedAtDesc();

    List<KbArticle> findByStatus(Enums.KbStatus status);

    List<KbArticle> findBySourceTicketId(Long sourceTicketId);

    long countByStatus(Enums.KbStatus status);

    @Query("""
            select a from KbArticle a
            where (:status is null or a.status = :status)
              and (:keyword is null or a.question like %:keyword% or a.answer like %:keyword%
                   or a.articleNo like %:keyword%)
            order by a.updatedAt desc
            """)
    List<KbArticle> search(@Param("status") Enums.KbStatus status,
                           @Param("keyword") String keyword);
}
