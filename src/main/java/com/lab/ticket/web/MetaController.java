package com.lab.ticket.web;

import com.lab.ticket.domain.Customer;
import com.lab.ticket.domain.Role;
import com.lab.ticket.domain.SlaPolicy;
import com.lab.ticket.domain.User;
import com.lab.ticket.repo.CustomerRepository;
import com.lab.ticket.repo.SlaPolicyRepository;
import com.lab.ticket.repo.UserRepository;
import com.lab.ticket.service.AuditService;
import com.lab.ticket.security.LoginUser;
import lombok.RequiredArgsConstructor;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** 下拉数据：处理人、委托单位、时限策略、分类枚举。 */
@RestController
@RequestMapping("/api/meta")
@RequiredArgsConstructor
public class MetaController {

    private final UserRepository userRepository;
    private final CustomerRepository customerRepository;
    private final SlaPolicyRepository slaPolicyRepository;
    private final AuditService auditService;

    @GetMapping
    public Map<String, Object> meta() {
        LoginUser me = auditService.currentUser();
        Map<String, Object> map = new LinkedHashMap<>();
        List<User> handlers = userRepository.findByRoleInAndActiveTrueOrderByIdAsc(
                List.of(Role.ENGINEER, Role.AGENT));
        map.put("handlers", handlers.stream().map(u -> Map.of(
                "id", u.getId(), "name", u.getName(), "role", u.getRole().name(),
                "dept", u.getDept())).toList());
        if (me.getRole() != Role.CUSTOMER) {
            List<Customer> customers = customerRepository.findAllByOrderByIdAsc();
            map.put("customers", customers.stream().map(c -> Map.of(
                    "id", c.getId(), "orgName", c.getOrgName(),
                    "contactName", c.getContactName(), "phone", c.getPhone())).toList());
        }
        List<SlaPolicy> policies = slaPolicyRepository.findAll();
        map.put("slaPolicies", policies.stream().map(p -> Map.of(
                "priority", p.getPriority(),
                "firstResponseHours", p.getFirstResponseHours(),
                "resolveHours", p.getResolveHours(),
                "description", p.getDescription())).toList());
        map.put("categories", List.of("送样与委托", "资料与材料", "费用与合同", "周期与进度",
                "报告与结论", "方法标准", "样品保存与处置", "资质与认可", "其他咨询"));
        map.put("priorities", List.of(
                Map.of("value", "URGENT", "label", "紧急"),
                Map.of("value", "NORMAL", "label", "普通"),
                Map.of("value", "LOW", "label", "低")));
        map.put("channels", List.of(
                Map.of("value", "WEB", "label", "网页"),
                Map.of("value", "PHONE", "label", "电话"),
                Map.of("value", "EMAIL", "label", "邮件"),
                Map.of("value", "COUNTER", "label", "现场")));
        map.put("statuses", List.of(
                Map.of("value", "PENDING_ASSIGN", "label", "待分派"),
                Map.of("value", "PROCESSING", "label", "处理中"),
                Map.of("value", "WAITING_CUSTOMER", "label", "待补充"),
                Map.of("value", "WAITING_CONFIRM", "label", "待确认"),
                Map.of("value", "RESOLVED", "label", "已解决"),
                Map.of("value", "CLOSED", "label", "已关闭")));
        return map;
    }
}
