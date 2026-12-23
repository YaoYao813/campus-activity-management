from datetime import timedelta

import pytest

from app.core.constants import ErrorCode
from app.core.exceptions import AppError
from app.core.time import now
from app.models import Checkin, Registration
from app.services import registration_service


def test_register_and_duplicate(db, make_activity, student_user):
    activity = make_activity(capacity=3)
    result = registration_service.register_activity(db, activity.id, student_user.id)
    assert result["status"] == "registered"
    assert result["cancelled_at"] is None

    with pytest.raises(AppError) as exc:
        registration_service.register_activity(db, activity.id, student_user.id)
    assert exc.value.code == ErrorCode.ALREADY_REGISTERED


def test_register_capacity_full(db, make_activity, student_user, other_student, make_user):
    third = make_user("student_third")
    activity = make_activity(capacity=1)
    registration_service.register_activity(db, activity.id, student_user.id)

    for user in (other_student, third):
        with pytest.raises(AppError) as exc:
            registration_service.register_activity(db, activity.id, user.id)
        assert exc.value.code == ErrorCode.CAPACITY_FULL


def test_register_cancelled_then_restore_reuses_record(db, make_activity, student_user):
    activity = make_activity(capacity=2)
    first = registration_service.register_activity(db, activity.id, student_user.id)
    registration_service.cancel_registration(db, first["id"], student_user.id)

    restored = registration_service.register_activity(db, activity.id, student_user.id)
    assert restored["id"] == first["id"]
    assert restored["status"] == "registered"
    assert restored["cancelled_at"] is None
    assert restored["registered_at"] >= first["registered_at"]
    count = db.query(Registration).filter_by(activity_id=activity.id).count()
    assert count == 1


def test_register_rejected_for_draft_cancelled_ended(db, make_activity, student_user):
    draft = make_activity(status="draft")
    with pytest.raises(AppError) as exc:
        registration_service.register_activity(db, draft.id, student_user.id)
    assert exc.value.code == ErrorCode.STATUS_CONFLICT
    assert "尚未发布" in exc.value.message

    cancelled = make_activity(status="cancelled")
    with pytest.raises(AppError) as exc:
        registration_service.register_activity(db, cancelled.id, student_user.id)
    assert exc.value.code == ErrorCode.STATUS_CONFLICT
    assert "已取消" in exc.value.message

    ended = make_activity(
        status="published", start_delta=timedelta(days=-3), end_delta=timedelta(days=-1)
    )
    with pytest.raises(AppError) as exc:
        registration_service.register_activity(db, ended.id, student_user.id)
    assert exc.value.code == ErrorCode.ACTIVITY_ENDED

    with pytest.raises(AppError) as exc:
        registration_service.register_activity(db, 99999, student_user.id)
    assert exc.value.code == ErrorCode.NOT_FOUND


def test_cancel_permissions_and_states(
    db, make_activity, student_user, other_student, make_registration
):
    activity = make_activity()
    reg = make_registration(activity, student_user)

    with pytest.raises(AppError) as exc:
        registration_service.cancel_registration(db, reg.id, other_student.id)
    assert exc.value.code == ErrorCode.FORBIDDEN

    with pytest.raises(AppError) as exc:
        registration_service.cancel_registration(db, 99999, student_user.id)
    assert exc.value.code == ErrorCode.NOT_FOUND

    registration_service.cancel_registration(db, reg.id, student_user.id)
    db.refresh(reg)
    assert reg.status == "cancelled"
    assert reg.cancelled_at is not None
    assert reg.registered_at is not None

    with pytest.raises(AppError) as exc:
        registration_service.cancel_registration(db, reg.id, student_user.id)
    assert exc.value.code == ErrorCode.STATUS_CONFLICT


def test_cancel_ended_or_checked_in_rejected(
    db, make_activity, student_user, make_registration, admin_user
):
    ended = make_activity(
        status="published", start_delta=timedelta(days=-3), end_delta=timedelta(days=-1)
    )
    ended_reg = make_registration(ended, student_user)
    with pytest.raises(AppError) as exc:
        registration_service.cancel_registration(db, ended_reg.id, student_user.id)
    assert exc.value.code == ErrorCode.ACTIVITY_ENDED

    activity = make_activity()
    reg = make_registration(activity, student_user)
    t = now()
    db.add(Checkin(registration_id=reg.id, operator_id=admin_user.id, checkin_time=t, created_at=t))
    db.commit()
    with pytest.raises(AppError) as exc:
        registration_service.cancel_registration(db, reg.id, student_user.id)
    assert exc.value.code == ErrorCode.CANNOT_CANCEL_CHECKED_IN


def test_cancel_allowed_after_activity_cancelled(
    db, make_activity, student_user, make_registration
):
    activity = make_activity(status="cancelled")
    reg = make_registration(activity, student_user)
    registration_service.cancel_registration(db, reg.id, student_user.id)
    db.refresh(reg)
    assert reg.status == "cancelled"


def test_get_my_registration(db, make_activity, student_user, make_registration):
    draft = make_activity(status="draft")
    with pytest.raises(AppError) as exc:
        registration_service.get_my_registration(db, draft.id, student_user.id)
    assert exc.value.code == ErrorCode.NOT_FOUND

    activity = make_activity()
    assert registration_service.get_my_registration(db, activity.id, student_user.id) is None
    reg = make_registration(activity, student_user, status="cancelled")
    result = registration_service.get_my_registration(db, activity.id, student_user.id)
    assert result["id"] == reg.id
    assert result["status"] == "cancelled"


def test_list_my_registrations(db, make_activity, student_user, make_registration):
    a1 = make_activity(title="活动一")
    a2 = make_activity(title="活动二", status="cancelled")
    r1 = make_registration(a1, student_user)
    r2 = make_registration(a2, student_user, status="cancelled")

    result = registration_service.list_my_registrations(db, student_user.id, 1, 10)
    assert result["total"] == 2
    assert [item["id"] for item in result["items"]] == [r2.id, r1.id]
    assert result["items"][0]["activity"]["title"] == "活动二"
    assert result["items"][0]["activity"]["status"] == "cancelled"

    filtered = registration_service.list_my_registrations(
        db, student_user.id, 1, 10, status="registered"
    )
    assert filtered["total"] == 1
    assert filtered["items"][0]["id"] == r1.id

    with pytest.raises(AppError) as exc:
        registration_service.list_my_registrations(db, student_user.id, 1, 10, status="bad")
    assert exc.value.code == ErrorCode.BAD_REQUEST


def test_registration_api_flow_and_roles(client, admin_headers, student_headers, make_activity):
    activity = make_activity(capacity=2)
    res = client.post(f"/api/v1/activities/{activity.id}/registrations", headers=student_headers)
    assert res.status_code == 200
    reg_id = res.json()["data"]["id"]

    mine = client.get(f"/api/v1/activities/{activity.id}/registrations/me", headers=student_headers)
    assert mine.json()["data"]["status"] == "registered"

    admin_forbidden = client.post(
        f"/api/v1/activities/{activity.id}/registrations", headers=admin_headers
    )
    assert admin_forbidden.status_code == 403

    listing = client.get("/api/v1/registrations/mine", headers=student_headers)
    assert listing.json()["data"]["total"] == 1

    cancelled = client.delete(f"/api/v1/registrations/{reg_id}", headers=student_headers)
    assert cancelled.status_code == 200
    assert cancelled.json()["data"] is None

    again = client.post(f"/api/v1/activities/{activity.id}/registrations", headers=student_headers)
    assert again.json()["data"]["id"] == reg_id
