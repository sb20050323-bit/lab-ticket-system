package com.lab.ticket;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;

/**
 * 实验室客户咨询与服务工单管理系统 启动类。
 *
 * 启动前请先执行 sql/01-schema.sql 与 sql/02-teaching-data.sql（或使用 deploy 脚本），
 * 数据库连接见 src/main/resources/application.yml。
 */
@SpringBootApplication
public class TicketApplication {
    public static void main(String[] args) {
        SpringApplication.run(TicketApplication.class, args);
    }
}
