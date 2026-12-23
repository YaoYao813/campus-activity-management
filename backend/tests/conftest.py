import os
from datetime import timedelta

import pytest

os.environ.setdefault("APP_ENV", "test")
os.environ["DATABASE_URL"] = os.environ.get("TEST_DATABASE_URL") or "sqlite://"
os.environ.setdefault("JWT_SECRET", "test-secret-key-at-least-32-characters-long")

import app.models  # noqa: E402, F401
from app.core.security import create_token, hash_password  # noqa: E402
from app.core.time import now  # noqa: E402
from app.db.base import Base  # noqa: E402
from app.db.session import SessionLocal, engine  # noqa: E402
from app.models import Activity, Registration, User  # noqa: E402


@pytest.fixture(autouse=True)
def _fresh_database():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def db():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def client(_fresh_database):
    from fastapi.testclient import TestClient

    from app.main import app

    with TestClient(app) as test_client:
        yield test_client


def _create_user(db, username: str, role: str, password: str = "Pass@123456") -> User:
    t = now()
    user = User(
        username=username,
        password_hash=hash_password(password),
        real_name=f"测试{username}",
        role=role,
        created_at=t,
        updated_at=t,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@pytest.fixture
def make_user(db):
    def factory(username: str, role: str = "student", password: str = "Pass@123456") -> User:
        return _create_user(db, username, role, password)

    return factory


@pytest.fixture
def admin_user(make_user) -> User:
    return make_user("admin_t", "admin", "Admin@123456")


@pytest.fixture
def student_user(make_user) -> User:
    return make_user("student_t", "student", "Student@123456")


@pytest.fixture
def other_student(make_user) -> User:
    return make_user("student_o", "student", "Student@123456")


@pytest.fixture
def admin_headers(admin_user):
    return {"Authorization": f"Bearer {create_token(admin_user.id, admin_user.role)}"}


@pytest.fixture
def student_headers(student_user):
    return {"Authorization": f"Bearer {create_token(student_user.id, student_user.role)}"}


@pytest.fixture
def other_student_headers(other_student):
    return {"Authorization": f"Bearer {create_token(other_student.id, other_student.role)}"}


@pytest.fixture
def make_activity(db, admin_user):
    def factory(
        *,
        title: str = "测试活动",
        status: str = "published",
        start_delta: timedelta = timedelta(days=2),
        end_delta: timedelta = timedelta(days=2, hours=2),
        capacity: int = 3,
        description: str | None = "描述",
        location: str = "测试地点",
    ) -> Activity:
        t = now()
        activity = Activity(
            title=title,
            description=description,
            location=location,
            start_time=t + start_delta,
            end_time=t + end_delta,
            capacity=capacity,
            status=status,
            created_by=admin_user.id,
            created_at=t,
            updated_at=t,
        )
        db.add(activity)
        db.commit()
        db.refresh(activity)
        return activity

    return factory


@pytest.fixture
def make_registration(db):
    def factory(activity: Activity, user: User, status: str = "registered") -> Registration:
        t = now()
        reg = Registration(
            activity_id=activity.id,
            user_id=user.id,
            status=status,
            registered_at=t - timedelta(hours=1),
            cancelled_at=t - timedelta(hours=1) if status == "cancelled" else None,
            created_at=t - timedelta(hours=1),
            updated_at=t - timedelta(hours=1),
        )
        db.add(reg)
        db.commit()
        db.refresh(reg)
        return reg

    return factory
