package com.lab.ticket.web;

import com.lab.ticket.domain.Attachment;
import com.lab.ticket.domain.Role;
import com.lab.ticket.domain.Ticket;
import com.lab.ticket.security.LoginUser;
import com.lab.ticket.service.AttachmentService;
import com.lab.ticket.service.AuditService;
import com.lab.ticket.service.TicketService;
import com.lab.ticket.support.BusinessException;
import lombok.RequiredArgsConstructor;
import org.springframework.core.io.FileSystemResource;
import org.springframework.core.io.Resource;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.io.UnsupportedEncodingException;
import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;

/** 附件下载：按工单的对象级权限校验后才允许下载。 */
@RestController
@RequestMapping("/api/attachments")
@RequiredArgsConstructor
public class AttachmentController {

    private final AttachmentService attachmentService;
    private final TicketService ticketService;
    private final AuditService auditService;

    @GetMapping("/{id}")
    public ResponseEntity<Resource> download(@PathVariable Long id) throws UnsupportedEncodingException {
        LoginUser me = auditService.currentUser();
        Attachment att = attachmentService.get(id);
        Ticket ticket = ticketService.getVisible(me, att.getTicketId());
        if (me.getRole() == Role.CUSTOMER && !ticket.getCustomerId().equals(me.getCustomerId())) {
            throw BusinessException.forbidden("无权下载该附件");
        }
        var path = attachmentService.pathOf(att);
        if (!Files.exists(path)) {
            throw BusinessException.notFound("附件文件缺失");
        }
        auditService.record("ATTACHMENT_DOWNLOAD", "attachment", String.valueOf(id), att.getFilename(), null);
        String encoded = URLEncoder.encode(att.getFilename(), StandardCharsets.UTF_8).replace("+", "%20");
        return ResponseEntity.ok()
                .header(HttpHeaders.CONTENT_DISPOSITION, "attachment; filename*=UTF-8''" + encoded)
                .contentType(MediaType.APPLICATION_OCTET_STREAM)
                .body(new FileSystemResource(path));
    }
}
