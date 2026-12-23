from datetime import timedelta

import pytest

from app.core.constants import ErrorCode
from app.core.exceptions import AppError
from app.core.time import fmt, now
from app.models import Activity, Registration
from app.schemas.activity import ActivityUpsert
from app.services import activity_service


def _payload(start_delta: timedelta, end_delta: timedelta, **overrides) -> ActivityUpsert:
    t = now()
    data = {
        "title": "新活动",
        "description": "活动详情",
        "location": "大礼堂",
        "start_time": fmt(t + start_delta),
        "end_time": fmt(t + end_delta),
        "capacity": 10,
    }
    data.update(overrides)
    return ActivityUpsert(**data)


def test_create_activity_is_draft(db, admin_user):
    result = activity_service.create_activity(
        db, _payload(timedelta(days=2), timedelta(days=2, hours=1)), admin_user.id
    )
    assert result["status"] == "draft"
    assert result["registered_count"] == 0
    assert result["remaining_slots"] == 10
    assert result["is_ended"] is False
    assert result["description"] == "活动详情"


def test_create_activity_empty_description_becomes_null(db, admin_user):
    data = _payload(timedelta(days=2), timedelta(days=2, hours=1), description="   ")
    assert data.description is None
    result = activity_service.create_activity(db, data, admin_user.id)
    assert result["description"] is None


def test_create_activity_start_must_be_future(db, admin_user):
    with pytest.raises(AppError) as exc:
        activity_service.create_activity(
            db, _payload(timedelta(days=-1), timedelta(days=1)), admin_user.id
        )
    assert exc.value.code == ErrorCode.BAD_REQUEST


def test_activity_schema_validation():
    t = now()
    with pytest.raises(ValueError):
        _payload(timedelta(days=2), timedelta(days=1))
    with pytest.raises(ValueError):
        _payload(timedelta(days=2), timedelta(days=3), capacity=0)
    with pytest.raises(ValueError):
        _payload(timedelta(days=2), timedelta(days=3), capacity=100001)
    with pytest.raises(ValueError):
        _payload(timedelta(days=2), timedelta(days=3), capacity=True)
    with pytest.raises(ValueError):
        _payload(timedelta(days=2), timedelta(days=3), title="   ")
    with pytest.raises(ValueError):
        _payload(timedelta(days=2), timedelta(days=3), title="字" * 101)
    with pytest.raises(ValueError):
        _payload(timedelta(days=2), timedelta(days=3), location="")
    with pytest.raises(ValueError):
        _payload(timedelta(days=2), timedelta(days=3), description="字" * 5001)
    with pytest.raises(ValueError):
        ActivityUpsert(
            title="t",
            location="l",
            start_time="2026/01/01",
            end_time=fmt(t + timedelta(days=1)),
            capacity=1,
        )


def test_publish_state_machine(db, make_activity):
    draft = make_activity(status="draft")
    result = activity_service.publish_activity(db, draft.id)
    assert result["status"] == "published"

    with pytest.raises(AppError) as exc:
        activity_service.publish_activity(db, draft.id)
    assert exc.value.code == ErrorCode.STATUS_CONFLICT

    past_draft = make_activity(
        status="draft", start_delta=timedelta(hours=-1), end_delta=timedelta(hours=1)
    )
    with pytest.raises(AppError) as exc:
        activity_service.publish_activity(db, past_draft.id)
    assert exc.value.code == ErrorCode.STATUS_CONFLICT
    assert "开始时间" in exc.value.message


def test_cancel_activity_keeps_registrations(db, make_activity, make_registration, student_user):
    activity = make_activity(status="published")
    reg = make_registration(activity, student_user)
    result = activity_service.cancel_activity(db, activity.id)
    assert result["status"] == "cancelled"
    db.refresh(reg)
    assert reg.status == "registered"
    assert result["registered_count"] == 1

    with pytest.raises(AppError) as exc:
        activity_service.cancel_activity(db, activity.id)
    assert exc.value.code == ErrorCode.STATUS_CONFLICT

    ended = make_activity(
        status="published", start_delta=timedelta(days=-3), end_delta=timedelta(days=-1)
    )
    with pytest.raises(AppError) as exc:
        activity_service.cancel_activity(db, ended.id)
    assert exc.value.code == ErrorCode.STATUS_CONFLICT


def test_update_draft_rules(db, make_activity):
    draft = make_activity(status="draft")
    updated = activity_service.update_activity(
        db, draft.id, _payload(timedelta(days=3), timedelta(days=4), title="改过的标题")
    )
    assert updated["title"] == "改过的标题"
    assert updated["status"] == "draft"

    with pytest.raises(AppError) as exc:
        activity_service.update_activity(
            db, draft.id, _payload(timedelta(days=-1), timedelta(days=1))
        )
    assert exc.value.code == ErrorCode.BAD_REQUEST


def test_update_published_rules(db, make_activity, make_registration, student_user, other_student):
    activity = make_activity(status="published", capacity=3)
    make_registration(activity, student_user)
    make_registration(activity, other_student)
    original_start = fmt(activity.start_time)

    with pytest.raises(AppError) as exc:
        activity_service.update_activity(
            db,
            activity.id,
            _payload(timedelta(days=5), timedelta(days=6), capacity=3),
        )
    assert exc.value.code == ErrorCode.BAD_REQUEST
    assert "开始时间" in exc.value.message

    t = now()
    same_start = activity.start_time
    with pytest.raises(AppError) as exc:
        activity_service.update_activity(
            db,
            activity.id,
            ActivityUpsert(
                title=activity.title,
                location=activity.location,
                start_time=original_start,
                end_time=fmt(t + timedelta(days=3)),
                capacity=1,
            ),
        )
    assert exc.value.code == ErrorCode.CAPACITY_TOO_SMALL

    ongoing = make_activity(
        status="published", start_delta=timedelta(days=-2), end_delta=timedelta(days=2)
    )
    with pytest.raises(AppError) as exc:
        activity_service.update_activity(
            db,
            ongoing.id,
            ActivityUpsert(
                title=ongoing.title,
                location=ongoing.location,
                start_time=fmt(ongoing.start_time),
                end_time=fmt(t - timedelta(hours=1)),
                capacity=3,
            ),
        )
    assert exc.value.code == ErrorCode.BAD_REQUEST

    updated = activity_service.update_activity(
        db,
        activity.id,
        ActivityUpsert(
            title="已发布活动改名",
            location=activity.location,
            start_time=same_start.strftime("%Y-%m-%d %H:%M:%S"),
            end_time=fmt(t + timedelta(days=4)),
            capacity=5,
        ),
    )
    assert updated["title"] == "已发布活动改名"
    assert updated["capacity"] == 5


def test_update_cancelled_or_ended_rejected(db, make_activity):
    cancelled = make_activity(status="cancelled")
    with pytest.raises(AppError) as exc:
        activity_service.update_activity(
            db, cancelled.id, _payload(timedelta(days=2), timedelta(days=3))
        )
    assert exc.value.code == ErrorCode.STATUS_CONFLICT

    ended = make_activity(
        status="published", start_delta=timedelta(days=-3), end_delta=timedelta(days=-1)
    )
    with pytest.raises(AppError) as exc:
        activity_service.update_activity(
            db, ended.id, _payload(timedelta(days=2), timedelta(days=3))
        )
    assert exc.value.code == ErrorCode.STATUS_CONFLICT


def test_delete_rules(db, make_activity, make_registration, student_user):
    draft = make_activity(status="draft")
    activity_service.delete_activity(db, draft.id)
    assert db.get(Activity, draft.id) is None

    published = make_activity(status="published")
    with pytest.raises(AppError) as exc:
        activity_service.delete_activity(db, published.id)
    assert exc.value.code == ErrorCode.STATUS_CONFLICT

    draft_with_reg = make_activity(status="draft")
    t = now()
    db.add(
        Registration(
            activity_id=draft_with_reg.id,
            user_id=student_user.id,
            status="cancelled",
            registered_at=t,
            cancelled_at=t,
            created_at=t,
            updated_at=t,
        )
    )
    db.commit()
    with pytest.raises(AppError) as exc:
        activity_service.delete_activity(db, draft_with_reg.id)
    assert exc.value.code == ErrorCode.ACTIVITY_HAS_REGISTRATIONS


def test_list_visibility_and_filters(db, make_activity, make_registration, student_user):
    draft = make_activity(title="草稿活动", status="draft")
    pub = make_activity(title="公开活动 100%", status="published", capacity=3)
    make_activity(title="取消活动", status="cancelled")
    make_registration(pub, student_user)

    student_result = activity_service.list_activities(db, "student", 1, 10)
    assert {item["title"] for item in student_result["items"]} == {"公开活动 100%", "取消活动"}
    pub_item = next(item for item in student_result["items"] if item["title"] == "公开活动 100%")
    assert pub_item["registered_count"] == 1
    assert pub_item["remaining_slots"] == 2

    with pytest.raises(AppError) as exc:
        activity_service.list_activities(db, "student", 1, 10, status="draft")
    assert exc.value.code == ErrorCode.BAD_REQUEST

    admin_all = activity_service.list_activities(db, "admin", 1, 10)
    assert admin_all["total"] == 3

    admin_draft = activity_service.list_activities(db, "admin", 1, 10, status="draft")
    assert admin_draft["total"] == 1
    assert admin_draft["items"][0]["id"] == draft.id

    literal = activity_service.list_activities(db, "admin", 1, 10, keyword="100%")
    assert literal["total"] == 1
    assert literal["items"][0]["id"] == pub.id

    with pytest.raises(AppError) as exc:
        activity_service.list_activities(db, "admin", 1, 10, status="unknown")
    assert exc.value.code == ErrorCode.BAD_REQUEST


def test_get_activity_visibility_and_ended_flag(db, make_activity, student_user, admin_user):
    draft = make_activity(status="draft")
    with pytest.raises(AppError) as exc:
        activity_service.get_activity(db, draft.id, "student")
    assert exc.value.code == ErrorCode.NOT_FOUND
    assert activity_service.get_activity(db, draft.id, "admin")["id"] == draft.id

    ended = make_activity(
        status="published", start_delta=timedelta(days=-3), end_delta=timedelta(days=-1)
    )
    result = activity_service.get_activity(db, ended.id, "student")
    assert result["is_ended"] is True
    assert result["remaining_slots"] == ended.capacity

    with pytest.raises(AppError) as exc:
        activity_service.get_activity(db, 99999, "admin")
    assert exc.value.code == ErrorCode.NOT_FOUND


def test_activity_api_end_to_end(client, admin_headers, student_headers):
    t = now()
    payload = {
        "title": "接口活动",
        "description": "详情",
        "location": "地点",
        "start_time": fmt(t + timedelta(days=2)),
        "end_time": fmt(t + timedelta(days=2, hours=1)),
        "capacity": 5,
    }
    created = client.post("/api/v1/activities", json=payload, headers=admin_headers)
    assert created.status_code == 200
    activity_id = created.json()["data"]["id"]

    forbidden = client.post("/api/v1/activities", json=payload, headers=student_headers)
    assert forbidden.status_code == 403
    assert forbidden.json()["code"] == 40301

    hidden = client.get(f"/api/v1/activities/{activity_id}", headers=student_headers)
    assert hidden.status_code == 404
    assert hidden.json()["code"] == 40401

    published = client.post(f"/api/v1/activities/{activity_id}/publish", headers=admin_headers)
    assert published.json()["data"]["status"] == "published"

    visible = client.get(f"/api/v1/activities/{activity_id}", headers=student_headers)
    assert visible.status_code == 200
    assert visible.json()["data"]["remaining_slots"] == 5

    bad_update = client.put(
        f"/api/v1/activities/{activity_id}",
        json={**payload, "start_time": fmt(t + timedelta(days=3))},
        headers=admin_headers,
    )
    assert bad_update.status_code == 400
    assert bad_update.json()["code"] == 40001

    invalid = client.get("/api/v1/activities?page=0", headers=admin_headers)
    assert invalid.status_code == 400
    assert invalid.json()["code"] == 40001

    deleted = client.delete(f"/api/v1/activities/{activity_id}", headers=admin_headers)
    assert deleted.status_code == 409
    assert deleted.json()["code"] == 40907
