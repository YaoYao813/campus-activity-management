from datetime import datetime

from pydantic import BaseModel, field_validator

TIME_FORMAT = "%Y-%m-%d %H:%M:%S"


def parse_time(value: str) -> datetime:
    if not isinstance(value, str):
        raise ValueError("时间格式必须为 YYYY-MM-DD HH:mm:ss")
    try:
        return datetime.strptime(value, TIME_FORMAT)
    except ValueError as exc:
        raise ValueError("时间格式必须为 YYYY-MM-DD HH:mm:ss") from exc


class ActivityUpsert(BaseModel):
    title: str
    description: str | None = None
    location: str
    start_time: str
    end_time: str
    capacity: int

    @field_validator("title")
    @classmethod
    def validate_title(cls, v: str) -> str:
        v = v.strip()
        if not (1 <= len(v) <= 100):
            raise ValueError("活动标题长度须为 1–100 个字符")
        return v

    @field_validator("description")
    @classmethod
    def validate_description(cls, v: str | None) -> str | None:
        if v is None:
            return None
        v = v.strip()
        if v == "":
            return None
        if len(v) > 5000:
            raise ValueError("活动详情不能超过 5000 个字符")
        return v

    @field_validator("location")
    @classmethod
    def validate_location(cls, v: str) -> str:
        v = v.strip()
        if not (1 <= len(v) <= 200):
            raise ValueError("活动地点长度须为 1–200 个字符")
        return v

    @field_validator("capacity", mode="before")
    @classmethod
    def validate_capacity_type(cls, v: object) -> int:
        if isinstance(v, bool) or not isinstance(v, int):
            raise ValueError("人数上限必须为整数")
        if not (1 <= v <= 100000):
            raise ValueError("人数上限须为 1–100000 的整数")
        return v

    @field_validator("start_time", "end_time")
    @classmethod
    def validate_time(cls, v: str) -> str:
        parse_time(v)
        return v

    def parsed_start(self) -> datetime:
        return parse_time(self.start_time)

    def parsed_end(self) -> datetime:
        return parse_time(self.end_time)

    def model_post_init(self, __context: object) -> None:
        if self.parsed_end() <= self.parsed_start():
            raise ValueError("结束时间必须晚于开始时间")
