package com.lab.ticket.support;

/** 业务异常：状态不允许、角色越权、对象不归属等，统一由全局处理器转成 JSON 错误。 */
public class BusinessException extends RuntimeException {

    private final int status;

    public BusinessException(String message) {
        this(message, 400);
    }

    public BusinessException(String message, int status) {
        super(message);
        this.status = status;
    }

    public int getStatus() {
        return status;
    }

    public static BusinessException forbidden(String message) {
        return new BusinessException(message, 403);
    }

    public static BusinessException conflict(String message) {
        return new BusinessException(message, 409);
    }

    public static BusinessException notFound(String message) {
        return new BusinessException(message, 404);
    }
}
