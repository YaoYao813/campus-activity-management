from datetime import timedelta

import pytest

from app.core.constants import ErrorCode
from app.core.exceptions import AppError
from app.services import checkin_service


def test_create_checkin_success(db, make_activity, make_registration, student_user, admin_user):
    activity = make_activity()
    reg = make_registration(activity, student_user)
    result = checkin_service.create_checkin(db, reg.id, admin_user.id)
    assert result["registration_id"] == reg.id
    assert result["activity_id"] == activity.id
    assert result["user_id"] == student_user.id
    assert result["operator_id"] == admin_user.id
    assert result["checkin_time"] is not None


def test_create_checkin_duplicate(db, make_activity, make_registration, student_user, admin_user):
    activity = make_activity()
    reg = make_registration(activity, student_user)
    checkin_service.create_checkin(db, reg.id, admin_user.id)
    with pytest.raises(AppError) as exc:
        checkin_service.create_checkin(db, reg.id, admin_user.id)
    assert exc.value.code == ErrorCode.ALREADY_CHECKED_IN


def test_create_checkin_cancelled_registration(
    db, make_activity, make_registration, student_user, admin_user
):
    activity = make_activity()
    reg = make_registration(activity, student_user, status="cancelled")
    with pytest.raises(AppError) as exc:
        checkin_service.create_checkin(db, reg.id, admin_user.id)
    assert exc.value.code == ErrorCode.NO_VALID_REGISTRATION


def test_create_checkin_not_found(db, admin_user):
    with pytest.raises(AppError) as exc:
        checkin_service.create_checkin(db, 99999, admin_user.id)
    assert exc.value.code == ErrorCode.NOT_FOUND


def test_create_checkin_activity_state_and_time(
    db, make_activity, make_registration, student_user, admin_user
):
    draft = make_activity(status="draft")
    draft_reg = make_registration(draft, student_user)
    with pytest.raises(AppError) as exc:
        checkin_service.create_checkin(db, draft_reg.id, admin_user.id)
    assert exc.value.code == ErrorCode.STATUS_CONFLICT

    cancelled = make_activity(status="cancelled")
    cancelled_reg = make_registration(cancelled, student_user)
    with pytest.raises(AppError) as exc:
        checkin_service.create_checkin(db, cancelled_reg.id, admin_user.id)
    assert exc.value.code == ErrorCode.STATUS_CONFLICT

    ended = make_activity(
        status="published", start_delta=timedelta(days=-3), end_delta=timedelta(days=-1)
    )
    ended_reg = make_registration(ended, student_user)
    with pytest.raises(AppError) as exc:
        checkin_service.create_checkin(db, ended_reg.id, admin_user.id)
    assert exc.value.code == ErrorCode.ACTIVITY_ENDED


def test_roster_filters_and_only_registered(
    db, make_activity, make_registration, student_user, other_student, make_user, admin_user
):
    third = make_user("student_c", "student")
    activity = make_activity(status="published")
    r1 = make_registration(activity, student_user)
    make_registration(activity, other_student)
    make_registration(activity, third, status="cancelled")
    checkin_service.create_checkin(db, r1.id, admin_user.id)

    result = checkin_service.list_roster(db, activity.id, 1, 10)
    assert result["total"] == 2
    assert all(item["checked_in"] in (True, False) for item in result["items"])
    assert result["items"][0]["checked_in"] is True
    assert result["items"][0]["checkin_time"] is not None
    assert result["items"][1]["checked_in"] is False
    assert result["items"][1]["checkin_time"] is None

    checked = checkin_service.list_roster(db, activity.id, 1, 10, checkin_status="checked_in")
    assert checked["total"] == 1
    unchecked = checkin_service.list_roster(db, activity.id, 1, 10, checkin_status="not_checked_in")
    assert unchecked["total"] == 1

    by_username = checkin_service.list_roster(db, activity.id, 1, 10, keyword="student_o")
    assert by_username["total"] == 1
    by_real_name = checkin_service.list_roster(db, activity.id, 1, 10, keyword="测试student_t")
    assert by_real_name["total"] == 1

    paged = checkin_service.list_roster(db, activity.id, 2, 1)
    assert paged["total"] == 2
    assert len(paged["items"]) == 1

    with pytest.raises(AppError) as exc:
        checkin_service.list_roster(db, activity.id, 1, 10, checkin_status="bad")
    assert exc.value.code == ErrorCode.BAD_REQUEST


def test_roster_draft_empty_and_missing(db, make_activity):
    draft = make_activity(status="draft")
    result = checkin_service.list_roster(db, draft.id, 1, 10)
    assert result["total"] == 0
    assert result["items"] == []

    with pytest.raises(AppError) as exc:
        checkin_service.list_roster(db, 99999, 1, 10)
    assert exc.value.code == ErrorCode.NOT_FOUND


def test_checkin_api(
    client, admin_headers, student_headers, make_activity, make_registration, student_user
):
    activity = make_activity()
    reg = make_registration(activity, student_user)

    forbidden = client.post(
        "/api/v1/checkins", json={"registration_id": reg.id}, headers=student_headers
    )
    assert forbidden.status_code == 403

    ok = client.post("/api/v1/checkins", json={"registration_id": reg.id}, headers=admin_headers)
    assert ok.status_code == 200
    assert ok.json()["data"]["registration_id"] == reg.id

    dup = client.post("/api/v1/checkins", json={"registration_id": reg.id}, headers=admin_headers)
    assert dup.status_code == 409
    assert dup.json()["code"] == 40905

    roster = client.get(f"/api/v1/activities/{activity.id}/registrations", headers=admin_headers)
    assert roster.status_code == 200
    assert roster.json()["data"]["items"][0]["checked_in"] is True

    bad = client.post("/api/v1/checkins", json={"registration_id": "x"}, headers=admin_headers)
    assert bad.status_code == 400
    assert bad.json()["code"] == 40001
