package com.lab.ticket.domain;

/** 角色：客户、客服、业务人员、知识审核、管理员。 */
public enum Role {
    CUSTOMER("客户"),
    AGENT("客服"),
    ENGINEER("业务人员"),
    REVIEWER("知识审核"),
    ADMIN("管理员");

    private final String label;

    Role(String label) {
        this.label = label;
    }

    public String getLabel() {
        return label;
    }

    public boolean isStaff() {
        return this != CUSTOMER;
    }
}
