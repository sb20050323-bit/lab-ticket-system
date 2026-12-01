# 实验室客户咨询与服务工单管理系统（Java 版）

> 毕业设计实现：客服受理咨询并建立工单，业务人员处理问题，客户确认结果，审核人员把可复用答复整理为知识条目；
> 后台 Spring Boot + MySQL，前端 Vue3 + JavaScript，本机部署运行。
>
> **数据声明**：系统内客户、工单、知识条目均为作者人工编写的**教学模拟数据**，不含任何真实客户信息。

## 快速开始

```powershell
cd "F:\实验室工单系统\02-系统-Java"
.\一键启动.bat           # 一步到位：起数据库 + 起系统 + 打开浏览器（约 20 秒）
# 也可分步：.\start-mysql.bat 再 .\start-app.bat
```

首次部署需先建库并载入教学数据（只需一次）：

```powershell
$mysql = "F:\MySQL\8.0.29\mysql-8.0.29-winx64\bin\mysql.exe"
& $mysql -u root -p123456 -h 127.0.0.1 --default-character-set=utf8mb4 -e "source sql/01-schema.sql"
& $mysql -u root -p123456 -h 127.0.0.1 --default-character-set=utf8mb4 -e "source sql/02-teaching-data.sql"
```

演示账号（密码统一 `123456`，登录页已标注姓名）：`cus01` 赵工、`cus02` 钱主任、`cus03` 孙老师、`cus04` 李经理（客户）；`agt01` 张丽、`agt02` 周敏（客服）；`eng01` 王强、`eng02` 李敏、`eng03` 陈磊（业务人员）；`rev01` 刘洋（知识审核）；`adm01` 系统管理员（管理员）。

## 功能对照（题目要求）

| 要求 | 实现 |
|---|---|
| 咨询登记 | 客户端提交（WEB）+ 客服人工登记（电话/邮件/现场），带附件，幂等防重复 |
| 派单与转派 | 生成责任段、记录责任人与理由，转派关闭旧段并结算有效时长 |
| 处理时限 | 按优先级策略生成 `due_at`；等待客户期间暂停计时并顺延 |
| 处理意见 | `ticket_messages` 记录回复/内部备注/解决方案，客户仅见可见消息 |
| 未关闭工单筛选 | 按客户、责任人、关键字筛选，超时工单列表与详情双重标识 |
| 统计 | 服务量、完结量、平均处理时长、平均首次响应、超时数、逐单明细 |
| 关闭前置条件 | 无客户确认记录时接口返回 409，页面按钮同时禁用 |
| 知识条目 | 从已处理工单整理，记录来源工单与审核结果；审核通过才进正式知识库 |
| 授权查询 | 正式知识库仅客服/业务/审核/管理员可查（客户 403） |
| 相似答案推荐 | jieba 分词 + TF-IDF 关键词匹配，Top-3 候选**仅客服可见**，客服核对后回复 |
| 联调与测试 | `tools/verify_flow.py`：36 项检查（流程/权限/关闭条件/审核可见性/检索/统计核对） |

## 目录与文档

| 内容 | 位置 |
|---|---|
| 建库脚本 / 教学数据脚本 | `sql/01-schema.sql`、`sql/02-teaching-data.sql` |
| 数据库设计文档 | `docs/数据库设计.md` |
| 部署与使用说明 | `docs/部署与使用说明.md` |
| 工单流程与检索测试记录 | `docs/工单流程与检索测试记录.md`（由 `tools/verify_flow.py` 生成） |
| 前端源码 | `frontend/src/`（Vue3、Vue Router、Axios，无重型 UI 库） |
| 后端源码 | `src/main/java/com/lab/ticket/` |
| 构建 / 启动 | `build.bat`、`start-mysql.bat`、`start-app.bat` |

## 关键实现说明

- **状态机**：`PENDING_ASSIGN → PROCESSING → WAITING_CUSTOMER/WAITING_CONFIRM → RESOLVED → CLOSED`，支持 `RESOLVED/CLOSED → PROCESSING` 重新开启；所有迁移集中在 `TicketService`，路由只调用服务。
- **三重校验**：Spring Security 角色 + `TicketService` 对象归属（客户仅本单位、业务仅本人名下）+ 状态前置条件。
- **计时与归责**：责任段独立结算 `elapsed_seconds` 与 `overdue`；暂停时长累加到 `paused_seconds` 并顺延 `due_at`。
- **关闭前置**：`closeWithVisit` 先查 `ticket_confirmations` 是否存在 `CONFIRM` 记录，不存在直接抛 409。
- **检索**：`RecommendService` 对问题与关键词分词，引入 IDF 抑制高频词，TF-IDF 余弦取前 3；只查 `PUBLISHED` 条目；接口层限制为客服/管理员。
- **审计**：登录、登记、派单、转派、回复、确认、关闭、重开、审核、下载均写 `audit_log`。

## 环境

JDK 21.0.2 · Maven 3.9.11 · MySQL 8.0.29（便携版）· Node 24.19 / npm 11.17 · Spring Boot 3.3.5 · Vue 3.5
