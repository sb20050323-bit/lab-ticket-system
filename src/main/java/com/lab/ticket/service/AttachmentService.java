package com.lab.ticket.service;

import com.lab.ticket.domain.Attachment;
import com.lab.ticket.repo.AttachmentRepository;
import com.lab.ticket.security.LoginUser;
import com.lab.ticket.support.BusinessException;
import lombok.RequiredArgsConstructor;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.multipart.MultipartFile;

import java.io.IOException;
import java.io.InputStream;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.nio.file.StandardCopyOption;
import java.security.MessageDigest;
import java.time.LocalDateTime;
import java.util.List;
import java.util.Locale;
import java.util.Set;
import java.util.UUID;

/** 附件：白名单校验 + 随机文件名落盘 + 元数据入库。 */
@Service
@RequiredArgsConstructor
public class AttachmentService {

    private final AttachmentRepository attachmentRepository;

    @Value("${lab.upload-dir:./data/uploads}")
    private String uploadDir;

    @Value("${lab.attachment-ext:pdf,doc,docx,xls,xlsx,jpg,jpeg,png,txt}")
    private String allowedExt;

    @Value("${lab.max-attachment-bytes:5242880}")
    private long maxBytes;

    @Transactional
    public Attachment save(LoginUser user, Long ticketId, MultipartFile file) {
        if (file == null || file.isEmpty()) {
            throw new BusinessException("附件为空");
        }
        if (file.getSize() > maxBytes) {
            throw new BusinessException("附件超过 5MB 限制");
        }
        String original = Paths.get(file.getOriginalFilename() == null ? "attachment" : file.getOriginalFilename())
                .getFileName().toString();
        String ext = "";
        int dot = original.lastIndexOf('.');
        if (dot >= 0) {
            ext = original.substring(dot + 1).toLowerCase(Locale.ROOT);
        }
        Set<String> allowed = Set.of(allowedExt.split(","));
        if (!allowed.contains(ext)) {
            throw new BusinessException("不支持的附件类型：" + (ext.isEmpty() ? "无扩展名" : ext));
        }
        try {
            Path dir = Paths.get(uploadDir).toAbsolutePath().normalize();
            Files.createDirectories(dir);
            String stored = UUID.randomUUID().toString().replace("-", "") + "." + ext;
            Path target = dir.resolve(stored);
            try (InputStream in = file.getInputStream()) {
                Files.copy(in, target, StandardCopyOption.REPLACE_EXISTING);
            }
            Attachment att = new Attachment();
            att.setTicketId(ticketId);
            att.setFilename(original);
            att.setStoredName(stored);
            att.setSizeBytes(file.getSize());
            att.setContentType(file.getContentType() == null ? "" : file.getContentType());
            att.setSha256(sha256(target));
            att.setUploadedBy(user.getId());
            att.setCreatedAt(LocalDateTime.now());
            return attachmentRepository.save(att);
        } catch (IOException e) {
            throw new BusinessException("附件保存失败：" + e.getMessage());
        }
    }

    @Transactional(readOnly = true)
    public List<Attachment> list(Long ticketId) {
        return attachmentRepository.findByTicketIdOrderByIdAsc(ticketId);
    }

    @Transactional(readOnly = true)
    public Attachment get(Long id) {
        return attachmentRepository.findById(id)
                .orElseThrow(() -> BusinessException.notFound("附件不存在"));
    }

    public Path pathOf(Attachment att) {
        return Paths.get(uploadDir).toAbsolutePath().normalize().resolve(att.getStoredName());
    }

    private String sha256(Path path) throws IOException {
        try {
            MessageDigest md = MessageDigest.getInstance("SHA-256");
            byte[] digest = md.digest(Files.readAllBytes(path));
            StringBuilder sb = new StringBuilder();
            for (byte b : digest) {
                sb.append(String.format("%02x", b));
            }
            return sb.toString();
        } catch (Exception e) {
            return "";
        }
    }
}
