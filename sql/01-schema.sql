-- =====================================================================
-- 实验室客户咨询与服务工单管理系统 —— 建库脚本（MySQL 8.0，字符集 utf8mb4）
-- 说明：
--   1) 本脚本是数据库结构的唯一权威来源（应用侧 ddl-auto=none，不改表）；
--   2) 时间字段统一 DATETIME，业务计算在 Java 侧完成；
--   3) 工单"当前状态"存于 tickets.status，全部历史变化存 ticket_assignments
--      与 ticket_messages，可追溯责任变更与处理意见；
--   4) 工单进入 CLOSED 前必须存在一条 ticket_confirmations（客户确认记录）。
-- =====================================================================

DROP DATABASE IF EXISTS ticketdb;
CREATE DATABASE ticketdb DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci;
USE ticketdb;

-- --------------------------------------------------------------------- 用户
CREATE TABLE users (
    id            BIGINT       NOT NULL AUTO_INCREMENT,
    username      VARCHAR(32)  NOT NULL COMMENT '登录账号：角色英文缩写+序号，如 agt01',
    password_hash VARCHAR(100) NOT NULL COMMENT 'BCrypt 散列，不存明文',
    name          VARCHAR(32)  NOT NULL COMMENT '姓名',
    role          VARCHAR(16)  NOT NULL COMMENT 'CUSTOMER/AGENT/ENGINEER/REVIEWER/ADMIN',
    dept          VARCHAR(64)  NOT NULL DEFAULT '' COMMENT '部门/单位',
    phone         VARCHAR(20)  NOT NULL DEFAULT '',
    email         VARCHAR(64)  NOT NULL DEFAULT '',
    active        TINYINT      NOT NULL DEFAULT 1 COMMENT '1 启用 0 停用',
    created_at    DATETIME     NOT NULL,
    PRIMARY KEY (id),
    UNIQUE KEY uk_users_username (username),
    KEY idx_users_role (role)
) ENGINE=InnoDB COMMENT='用户（五类角色）';

-- --------------------------------------------------------------------- 客户
CREATE TABLE customers (
    id           BIGINT      NOT NULL AUTO_INCREMENT,
    user_id      BIGINT      NULL COMMENT '客户登录账号（可为空：仅建档未开账号）',
    org_name     VARCHAR(100) NOT NULL COMMENT '委托单位名称',
    contact_name VARCHAR(32) NOT NULL,
    phone        VARCHAR(20) NOT NULL DEFAULT '',
    email        VARCHAR(64) NOT NULL DEFAULT '',
    address      VARCHAR(200) NOT NULL DEFAULT '',
    org_type     VARCHAR(16) NOT NULL DEFAULT '企业' COMMENT '企业/高校/医院/监管/其他',
    created_at   DATETIME    NOT NULL,
    PRIMARY KEY (id),
    UNIQUE KEY uk_customers_user (user_id),
    CONSTRAINT fk_customers_user FOREIGN KEY (user_id) REFERENCES users (id)
) ENGINE=InnoDB COMMENT='客户档案（与对外知识分离保存）';

-- --------------------------------------------------------------- 服务时限
CREATE TABLE sla_policies (
    id                   BIGINT       NOT NULL AUTO_INCREMENT,
    priority             VARCHAR(10)  NOT NULL COMMENT 'URGENT/NORMAL/LOW',
    first_response_hours DECIMAL(5,1) NOT NULL COMMENT '首次响应时限（小时）',
    resolve_hours        DECIMAL(5,1) NOT NULL COMMENT '办理时限（小时）',
    description          VARCHAR(100) NOT NULL DEFAULT '',
    PRIMARY KEY (id),
    UNIQUE KEY uk_sla_priority (priority)
) ENGINE=InnoDB COMMENT='服务时限策略（教学数据）';

-- --------------------------------------------------------------------- 工单
CREATE TABLE tickets (
    id                BIGINT       NOT NULL AUTO_INCREMENT,
    ticket_no         VARCHAR(24)  NOT NULL COMMENT '业务单号 LT+日期+日流水',
    subject           VARCHAR(100) NOT NULL,
    question_text     VARCHAR(2000) NOT NULL COMMENT '咨询正文',
    category          VARCHAR(32)  NOT NULL DEFAULT '其他咨询',
    priority          VARCHAR(10)  NOT NULL DEFAULT 'NORMAL',
    channel           VARCHAR(10)  NOT NULL DEFAULT 'WEB' COMMENT 'WEB/PHONE/EMAIL/COUNTER',
    customer_id       BIGINT       NOT NULL,
    contact_name      VARCHAR(32)  NOT NULL DEFAULT '',
    contact_phone     VARCHAR(20)  NOT NULL DEFAULT '',
    status            VARCHAR(20)  NOT NULL
        COMMENT 'PENDING_ASSIGN/PROCESSING/WAITING_CUSTOMER/WAITING_CONFIRM/RESOLVED/CLOSED',
    assignee_id       BIGINT       NULL COMMENT '当前责任人（每次转派覆盖）',
    created_by        BIGINT       NOT NULL COMMENT '登记人（客户或客服）',
    created_at        DATETIME     NOT NULL,
    updated_at        DATETIME     NOT NULL,
    due_at            DATETIME     NULL COMMENT '当前办理截止时间；等待客户时冻结',
    paused_seconds    BIGINT       NOT NULL DEFAULT 0 COMMENT '累计暂停秒数',
    pause_started_at  DATETIME     NULL,
    accepted_at       DATETIME     NULL COMMENT '受理时间',
    first_response_at DATETIME     NULL COMMENT '首次实质性回复时间',
    proposed_at       DATETIME     NULL COMMENT '提交解决方案时间',
    resolved_at       DATETIME     NULL,
    closed_at         DATETIME     NULL,
    closed_by         BIGINT       NULL,
    close_reason      VARCHAR(200) NOT NULL DEFAULT '',
    reopen_count      INT          NOT NULL DEFAULT 0,
    satisfaction      INT          NULL COMMENT '1~5 满意度',
    dedup_key         VARCHAR(64)  NULL COMMENT '幂等键，防重复提交',
    PRIMARY KEY (id),
    UNIQUE KEY uk_tickets_no (ticket_no),
    UNIQUE KEY uk_tickets_dedup (dedup_key),
    KEY idx_tickets_status (status),
    KEY idx_tickets_customer (customer_id, created_at),
    KEY idx_tickets_assignee (assignee_id, status),
    CONSTRAINT fk_tickets_customer FOREIGN KEY (customer_id) REFERENCES customers (id),
    CONSTRAINT fk_tickets_assignee FOREIGN KEY (assignee_id) REFERENCES users (id),
    CONSTRAINT fk_tickets_creator FOREIGN KEY (created_by) REFERENCES users (id)
) ENGINE=InnoDB COMMENT='工单主表';

-- ------------------------------------------------------------- 责任段（派单/转派）
CREATE TABLE ticket_assignments (
    id              BIGINT      NOT NULL AUTO_INCREMENT,
    ticket_id       BIGINT      NOT NULL,
    seq             INT         NOT NULL COMMENT '第几段责任期',
    from_user_id    BIGINT      NULL COMMENT '原责任人（首次派单为空）',
    to_user_id      BIGINT      NOT NULL COMMENT '新责任人',
    reason          VARCHAR(200) NOT NULL DEFAULT '' COMMENT '派单/转派理由',
    assigned_by     BIGINT      NOT NULL COMMENT '操作人（客服或管理员）',
    assigned_at     DATETIME    NOT NULL,
    due_at          DATETIME    NOT NULL COMMENT '本段截止时间',
    closed_at       DATETIME    NULL COMMENT '本段结束时间',
    elapsed_seconds BIGINT      NULL COMMENT '本段有效处理秒数（扣除暂停）',
    overdue         TINYINT     NOT NULL DEFAULT 0 COMMENT '本段是否超时',
    PRIMARY KEY (id),
    UNIQUE KEY uk_assign_ticket_seq (ticket_id, seq),
    KEY idx_assign_to (to_user_id),
    CONSTRAINT fk_assign_ticket FOREIGN KEY (ticket_id) REFERENCES tickets (id) ON DELETE CASCADE,
    CONSTRAINT fk_assign_from FOREIGN KEY (from_user_id) REFERENCES users (id),
    CONSTRAINT fk_assign_to FOREIGN KEY (to_user_id) REFERENCES users (id),
    CONSTRAINT fk_assign_by FOREIGN KEY (assigned_by) REFERENCES users (id)
) ENGINE=InnoDB COMMENT='责任段：每段独立计时与超时判定，转派关闭旧段';

-- --------------------------------------------------------------- 处理意见/消息
CREATE TABLE ticket_messages (
    id          BIGINT      NOT NULL AUTO_INCREMENT,
    ticket_id   BIGINT      NOT NULL,
    author_id   BIGINT      NOT NULL,
    author_role VARCHAR(16) NOT NULL,
    kind        VARCHAR(16) NOT NULL COMMENT 'REPLY/SUPPLEMENT/NOTE/PROPOSAL/CONFIRM/SYSTEM',
    visibility  VARCHAR(10) NOT NULL DEFAULT 'CUSTOMER' COMMENT 'CUSTOMER 客户可见 / INTERNAL 内部',
    body        VARCHAR(4000) NOT NULL COMMENT '处理意见/回复正文',
    created_at  DATETIME    NOT NULL,
    PRIMARY KEY (id),
    KEY idx_msg_ticket (ticket_id, created_at),
    CONSTRAINT fk_msg_ticket FOREIGN KEY (ticket_id) REFERENCES tickets (id) ON DELETE CASCADE,
    CONSTRAINT fk_msg_author FOREIGN KEY (author_id) REFERENCES users (id)
) ENGINE=InnoDB COMMENT='处理意见与客户沟通记录';

-- ------------------------------------------------------- 客户确认记录（关闭前置）
CREATE TABLE ticket_confirmations (
    id           BIGINT      NOT NULL AUTO_INCREMENT,
    ticket_id    BIGINT      NOT NULL,
    user_id      BIGINT      NOT NULL COMMENT '确认人（客户账号）',
    result       VARCHAR(16) NOT NULL COMMENT 'CONFIRM 确认解决 / REJECT 未解决',
    content      VARCHAR(500) NOT NULL DEFAULT '',
    satisfaction INT         NULL,
    created_at   DATETIME    NOT NULL,
    PRIMARY KEY (id),
    KEY idx_confirm_ticket (ticket_id, result),
    CONSTRAINT fk_confirm_ticket FOREIGN KEY (ticket_id) REFERENCES tickets (id) ON DELETE CASCADE,
    CONSTRAINT fk_confirm_user FOREIGN KEY (user_id) REFERENCES users (id)
) ENGINE=InnoDB COMMENT='客户确认记录：关闭工单前必须存在 result=CONFIRM 的记录';

-- --------------------------------------------------------------------- 回访
CREATE TABLE ticket_visits (
    id           BIGINT      NOT NULL AUTO_INCREMENT,
    ticket_id    BIGINT      NOT NULL,
    agent_id     BIGINT      NOT NULL,
    channel      VARCHAR(16) NOT NULL DEFAULT '电话',
    content      VARCHAR(500) NOT NULL DEFAULT '',
    satisfaction INT         NULL,
    created_at   DATETIME    NOT NULL,
    PRIMARY KEY (id),
    KEY idx_visit_ticket (ticket_id),
    CONSTRAINT fk_visit_ticket FOREIGN KEY (ticket_id) REFERENCES tickets (id) ON DELETE CASCADE,
    CONSTRAINT fk_visit_agent FOREIGN KEY (agent_id) REFERENCES users (id)
) ENGINE=InnoDB COMMENT='回访记录（客服关闭工单时登记）';

-- --------------------------------------------------------------------- 附件
CREATE TABLE attachments (
    id           BIGINT      NOT NULL AUTO_INCREMENT,
    ticket_id    BIGINT      NOT NULL,
    message_id   BIGINT      NULL,
    filename     VARCHAR(200) NOT NULL COMMENT '原始文件名',
    stored_name  VARCHAR(120) NOT NULL COMMENT '磁盘随机文件名',
    size_bytes   BIGINT      NOT NULL DEFAULT 0,
    content_type VARCHAR(120) NOT NULL DEFAULT '',
    sha256       VARCHAR(64) NOT NULL DEFAULT '',
    uploaded_by  BIGINT      NOT NULL,
    created_at   DATETIME    NOT NULL,
    PRIMARY KEY (id),
    KEY idx_attach_ticket (ticket_id),
    CONSTRAINT fk_attach_ticket FOREIGN KEY (ticket_id) REFERENCES tickets (id) ON DELETE CASCADE,
    CONSTRAINT fk_attach_user FOREIGN KEY (uploaded_by) REFERENCES users (id)
) ENGINE=InnoDB COMMENT='咨询/处理附件元数据（文件存磁盘）';

-- ----------------------------------------------------------------- 知识条目
CREATE TABLE kb_articles (
    id              BIGINT       NOT NULL AUTO_INCREMENT,
    article_no      VARCHAR(24)  NOT NULL COMMENT '知识编号 KB+日期+流水',
    question        VARCHAR(200) NOT NULL COMMENT '标准问题',
    answer          VARCHAR(3000) NOT NULL COMMENT '标准答案',
    category        VARCHAR(32)  NOT NULL DEFAULT '其他咨询',
    keywords        VARCHAR(300) NOT NULL DEFAULT '' COMMENT '检索关键词（逗号分隔）',
    source_ticket_id BIGINT      NULL COMMENT '来源工单（从已处理工单整理）',
    status          VARCHAR(16)  NOT NULL DEFAULT 'DRAFT'
        COMMENT 'DRAFT/PENDING/PUBLISHED/REJECTED/ARCHIVED',
    created_by      BIGINT       NOT NULL,
    created_at      DATETIME     NOT NULL,
    updated_at      DATETIME     NOT NULL,
    reviewed_by     BIGINT       NULL,
    reviewed_at     DATETIME     NULL,
    review_result   VARCHAR(16)  NULL COMMENT 'APPROVED/REJECTED',
    review_comment  VARCHAR(500) NOT NULL DEFAULT '',
    published_at    DATETIME     NULL,
    usage_count     INT          NOT NULL DEFAULT 0 COMMENT '客服采纳次数',
    PRIMARY KEY (id),
    UNIQUE KEY uk_kb_no (article_no),
    KEY idx_kb_status (status),
    CONSTRAINT fk_kb_ticket FOREIGN KEY (source_ticket_id) REFERENCES tickets (id)
) ENGINE=InnoDB COMMENT='知识条目：审核通过后进入正式知识库';

CREATE TABLE kb_review_logs (
    id          BIGINT      NOT NULL AUTO_INCREMENT,
    article_id  BIGINT      NOT NULL,
    reviewer_id BIGINT      NOT NULL,
    result      VARCHAR(16) NOT NULL COMMENT 'APPROVED/REJECTED/ARCHIVED',
    comment     VARCHAR(500) NOT NULL DEFAULT '',
    created_at  DATETIME    NOT NULL,
    PRIMARY KEY (id),
    KEY idx_kbr_article (article_id),
    CONSTRAINT fk_kbr_article FOREIGN KEY (article_id) REFERENCES kb_articles (id) ON DELETE CASCADE,
    CONSTRAINT fk_kbr_reviewer FOREIGN KEY (reviewer_id) REFERENCES users (id)
) ENGINE=InnoDB COMMENT='知识审核结果留痕（审核前/后的可见范围依据）';

-- ------------------------------------------------------------------ 审计/计数
CREATE TABLE audit_log (
    id          BIGINT      NOT NULL AUTO_INCREMENT,
    actor_id    BIGINT      NULL,
    actor_role  VARCHAR(16) NOT NULL DEFAULT '',
    action      VARCHAR(40) NOT NULL,
    target_type VARCHAR(20) NOT NULL DEFAULT '',
    target_id   VARCHAR(40) NOT NULL DEFAULT '',
    detail      VARCHAR(500) NOT NULL DEFAULT '',
    ip          VARCHAR(64) NOT NULL DEFAULT '',
    created_at  DATETIME    NOT NULL,
    PRIMARY KEY (id),
    KEY idx_audit_time (created_at)
) ENGINE=InnoDB COMMENT='操作审计';

CREATE TABLE counters (
    name  VARCHAR(40) NOT NULL,
    value BIGINT      NOT NULL DEFAULT 0,
    PRIMARY KEY (name)
) ENGINE=InnoDB COMMENT='业务单号日流水计数';
