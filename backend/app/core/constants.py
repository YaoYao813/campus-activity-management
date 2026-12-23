from enum import IntEnum, StrEnum


class UserRole(StrEnum):
    STUDENT = "student"
    ADMIN = "admin"


class ActivityStatus(StrEnum):
    DRAFT = "draft"
    PUBLISHED = "published"
    CANCELLED = "cancelled"


class RegistrationStatus(StrEnum):
    REGISTERED = "registered"
    CANCELLED = "cancelled"


class ErrorCode(IntEnum):
    OK = 0
    BAD_REQUEST = 40001
    UNAUTHORIZED = 40101
    LOGIN_FAILED = 40102
    FORBIDDEN = 40301
    NOT_FOUND = 40401
    METHOD_NOT_ALLOWED = 40501
    USERNAME_EXISTS = 40901
    ALREADY_REGISTERED = 40902
    CAPACITY_FULL = 40903
    ACTIVITY_ENDED = 40904
    ALREADY_CHECKED_IN = 40905
    NO_VALID_REGISTRATION = 40906
    STATUS_CONFLICT = 40907
    CAPACITY_TOO_SMALL = 40908
    CANNOT_CANCEL_CHECKED_IN = 40909
    ACTIVITY_HAS_REGISTRATIONS = 40910
    SERVER_ERROR = 50001


ERROR_MESSAGES: dict[int, str] = {
    ErrorCode.OK: "success",
    ErrorCode.BAD_REQUEST: "参数校验失败",
    ErrorCode.UNAUTHORIZED: "未登录或登录已过期",
    ErrorCode.LOGIN_FAILED: "用户名或密码错误",
    ErrorCode.FORBIDDEN: "无权限执行该操作",
    ErrorCode.NOT_FOUND: "资源不存在",
    ErrorCode.METHOD_NOT_ALLOWED: "请求方法不允许",
    ErrorCode.USERNAME_EXISTS: "用户名已存在",
    ErrorCode.ALREADY_REGISTERED: "已报名该活动，请勿重复报名",
    ErrorCode.CAPACITY_FULL: "报名名额已满",
    ErrorCode.ACTIVITY_ENDED: "活动已结束",
    ErrorCode.ALREADY_CHECKED_IN: "已签到，请勿重复签到",
    ErrorCode.NO_VALID_REGISTRATION: "无有效报名记录，无法签到",
    ErrorCode.STATUS_CONFLICT: "活动当前状态不允许该操作",
    ErrorCode.CAPACITY_TOO_SMALL: "人数上限不能小于当前已报名人数",
    ErrorCode.CANNOT_CANCEL_CHECKED_IN: "已签到，不可取消报名",
    ErrorCode.ACTIVITY_HAS_REGISTRATIONS: "该活动存在报名记录，不可删除",
    ErrorCode.SERVER_ERROR: "服务器内部错误",
}

ERROR_HTTP_STATUS: dict[int, int] = {
    ErrorCode.BAD_REQUEST: 400,
    ErrorCode.UNAUTHORIZED: 401,
    ErrorCode.LOGIN_FAILED: 401,
    ErrorCode.FORBIDDEN: 403,
    ErrorCode.NOT_FOUND: 404,
    ErrorCode.METHOD_NOT_ALLOWED: 405,
    ErrorCode.USERNAME_EXISTS: 409,
    ErrorCode.ALREADY_REGISTERED: 409,
    ErrorCode.CAPACITY_FULL: 409,
    ErrorCode.ACTIVITY_ENDED: 409,
    ErrorCode.ALREADY_CHECKED_IN: 409,
    ErrorCode.NO_VALID_REGISTRATION: 409,
    ErrorCode.STATUS_CONFLICT: 409,
    ErrorCode.CAPACITY_TOO_SMALL: 409,
    ErrorCode.CANNOT_CANCEL_CHECKED_IN: 409,
    ErrorCode.ACTIVITY_HAS_REGISTRATIONS: 409,
    ErrorCode.SERVER_ERROR: 500,
}
