package com.lab.ticket.domain;

/**
 * 工单状态。
 *
 * <pre>
 * 待分派 --派单/认领--> 处理中 --请客户补充--> 待补充 --客户补充--> 处理中
 *                       处理中 --提交方案--> 待确认 --客户确认--> 已解决 --回访关闭--> 已关闭
 *                                              待确认 --客户未解决--> 处理中
 * 已解决/已关闭 --重新开启--> 处理中
 * </pre>
 */
public enum TicketStatus {
    PENDING_ASSIGN("待分派"),
    PROCESSING("处理中"),
    WAITING_CUSTOMER("待补充"),
    WAITING_CONFIRM("待确认"),
    RESOLVED("已解决"),
    CLOSED("已关闭");

    private final String label;

    TicketStatus(String label) {
        this.label = label;
    }

    public String getLabel() {
        return label;
    }

    /** 计时暂停状态：等待客户期间不计入工作人员处理时长。 */
    public boolean isPaused() {
        return this == WAITING_CUSTOMER || this == WAITING_CONFIRM;
    }

    public boolean isOpen() {
        return this != CLOSED;
    }

    public boolean isFinished() {
        return this == RESOLVED || this == CLOSED;
    }
}
