package com.lab.ticket.web.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;

/** 接口入参集中定义（record，字段即 JSON 字段）。 */
public final class Dtos {

    private Dtos() {
    }

    public record LoginRequest(@NotBlank String username, @NotBlank String password) {
    }

    public record CreateTicketRequest(
            @NotBlank @Size(min = 4, max = 100) String subject,
            @NotBlank @Size(min = 10, max = 2000) String questionText,
            String category,
            String priority,
            String channel,
            Long customerId,
            String contactName,
            String contactPhone,
            String dedupKey) {
    }

    public record AssignRequest(Long assigneeId, String reason) {
    }

    public record BodyRequest(@NotBlank String body) {
    }

    public record ConfirmRequest(String content, Integer satisfaction) {
    }

    public record CloseRequest(String channel, String content, Integer satisfaction) {
    }

    public record ReopenRequest(@NotBlank String reason) {
    }

    public record KbCreateRequest(
            @NotBlank String question,
            @NotBlank String answer,
            String category,
            String keywords,
            Long sourceTicketId) {
    }

    public record KbReviewRequest(@NotBlank String result, String comment) {
    }
}
