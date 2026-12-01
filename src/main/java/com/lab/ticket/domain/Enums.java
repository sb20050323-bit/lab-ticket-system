package com.lab.ticket.domain;

/** 优先级与来源渠道、消息类型等基础枚举，集中在一个文件便于查阅。 */
public final class Enums {

    private Enums() {
    }

    public enum Priority {
        URGENT("紧急"), NORMAL("普通"), LOW("低");

        private final String label;

        Priority(String label) {
            this.label = label;
        }

        public String getLabel() {
            return label;
        }
    }

    public enum Channel {
        WEB("网页"), PHONE("电话"), EMAIL("邮件"), COUNTER("现场");

        private final String label;

        Channel(String label) {
            this.label = label;
        }

        public String getLabel() {
            return label;
        }
    }

    /** 处理意见的类型：正式回复、客户补充、内部备注、解决方案、客户确认、系统事件。 */
    public enum MessageKind {
        REPLY, SUPPLEMENT, NOTE, PROPOSAL, CONFIRM, SYSTEM
    }

    /** 可见性：客户可见 / 仅内部。 */
    public enum Visibility {
        CUSTOMER, INTERNAL
    }

    /** 知识条目状态：草稿、待审核、已发布、已退回、已下线。 */
    public enum KbStatus {
        DRAFT("草稿"), PENDING("待审核"), PUBLISHED("已发布"), REJECTED("已退回"), ARCHIVED("已下线");

        private final String label;

        KbStatus(String label) {
            this.label = label;
        }

        public String getLabel() {
            return label;
        }
    }

    /** 客户确认结果。 */
    public enum ConfirmResult {
        CONFIRM, REJECT
    }

    /** 审核结果。 */
    public enum ReviewResult {
        APPROVED, REJECTED
    }
}
