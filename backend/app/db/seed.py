from datetime import timedelta

from app.core.config import settings
from app.core.security import hash_password
from app.core.time import now
from app.db.base import Base
from app.db.session import SessionLocal, engine
from app.models import Activity, Checkin, Registration, User


def seed() -> None:
    if settings.APP_ENV.lower() == "production":
        raise SystemExit("APP_ENV=production，拒绝执行 seed（会清空数据）")

    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    t = now()
    hour = timedelta(hours=1)
    day = timedelta(days=1)

    db = SessionLocal()
    try:
        admin_pw = hash_password(settings.ADMIN_PASSWORD)
        student_pw = hash_password("Student@123456")
        db.add_all(
            [
                User(
                    id=1,
                    username=settings.ADMIN_USERNAME,
                    password_hash=admin_pw,
                    real_name="系统管理员",
                    role="admin",
                    created_at=t - 10 * day,
                    updated_at=t - 10 * day,
                ),
                User(
                    id=2,
                    username="student1",
                    password_hash=student_pw,
                    real_name="张三",
                    role="student",
                    created_at=t - 9 * day,
                    updated_at=t - 9 * day,
                ),
                User(
                    id=3,
                    username="student2",
                    password_hash=student_pw,
                    real_name="李四",
                    role="student",
                    created_at=t - 9 * day,
                    updated_at=t - 9 * day,
                ),
                User(
                    id=4,
                    username="student3",
                    password_hash=student_pw,
                    real_name="王五",
                    role="student",
                    created_at=t - 9 * day,
                    updated_at=t - 9 * day,
                ),
            ]
        )
        db.flush()

        activities = [
            Activity(
                id=1,
                title="社团招新宣讲会",
                description="各大社团介绍与现场招新，欢迎同学们参加。",
                location="大学生活动中心 101",
                start_time=t + 5 * day,
                end_time=t + 5 * day + 2 * hour,
                capacity=100,
                status="draft",
                created_by=1,
                created_at=t - 4 * day,
                updated_at=t - 4 * day,
            ),
            Activity(
                id=2,
                title="校园歌手大赛初赛",
                description="校园歌手大赛初赛，欢迎围观与报名。",
                location="大学生活动中心 201",
                start_time=t + 2 * day,
                end_time=t + 2 * day + 3 * hour,
                capacity=3,
                status="published",
                created_by=1,
                created_at=t - 3 * day,
                updated_at=t - 3 * day,
            ),
            Activity(
                id=3,
                title="秋季篮球联赛",
                description="秋季篮球联赛已结束。",
                location="东区篮球场",
                start_time=t - 3 * day,
                end_time=t - 1 * day,
                capacity=20,
                status="published",
                created_by=1,
                created_at=t - 5 * day,
                updated_at=t - 5 * day,
            ),
            Activity(
                id=4,
                title="电影放映夜",
                description="电影放映夜因故取消。",
                location="图书馆报告厅",
                start_time=t + 1 * day,
                end_time=t + 1 * day + 2 * hour,
                capacity=50,
                status="cancelled",
                created_by=1,
                created_at=t - 2 * day,
                updated_at=t - 2 * day,
            ),
        ]
        db.add_all(activities)
        db.flush()

        db.add_all(
            [
                Registration(
                    id=1,
                    activity_id=2,
                    user_id=2,
                    status="registered",
                    registered_at=t - 1 * day,
                    cancelled_at=None,
                    created_at=t - 1 * day,
                    updated_at=t - 1 * day,
                ),
                Registration(
                    id=2,
                    activity_id=2,
                    user_id=3,
                    status="registered",
                    registered_at=t - 1 * day,
                    cancelled_at=None,
                    created_at=t - 1 * day,
                    updated_at=t - 1 * day,
                ),
                Registration(
                    id=3,
                    activity_id=2,
                    user_id=4,
                    status="cancelled",
                    registered_at=t - 2 * day,
                    cancelled_at=t - 1 * day,
                    created_at=t - 2 * day,
                    updated_at=t - 1 * day,
                ),
                Registration(
                    id=4,
                    activity_id=3,
                    user_id=2,
                    status="registered",
                    registered_at=t - 4 * day,
                    cancelled_at=None,
                    created_at=t - 4 * day,
                    updated_at=t - 4 * day,
                ),
            ]
        )
        db.flush()

        db.add_all(
            [
                Checkin(
                    id=1,
                    registration_id=1,
                    operator_id=1,
                    checkin_time=t - 2 * hour,
                    created_at=t - 2 * hour,
                ),
                Checkin(
                    id=2,
                    registration_id=4,
                    operator_id=1,
                    checkin_time=t - 2 * day,
                    created_at=t - 2 * day,
                ),
            ]
        )
        db.commit()
        print("种子数据写入完成：4 个用户、4 个活动、4 条报名、2 条签到")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
