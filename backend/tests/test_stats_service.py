from datetime import timedelta

import pytest

from app.core.constants import ErrorCode
from app.core.exceptions import AppError
from app.core.time import now
from app.models import Registration
from app.services import checkin_service, registration_service, stats_service


def test_empty_stats(db):
    overview = stats_service.get_overview_stats(db)
    assert overview == {
        "activity_total": 0,
        "draft_count": 0,
        "published_count": 0,
        "cancelled_count": 0,
        "registration_total": 0,
        "checkin_total": 0,
        "overall_checkin_rate": 0.0,
        "top_activities": [],
    }

    with pytest.raises(AppError) as exc:
        stats_service.get_activity_stats(db, 99999)
    assert exc.value.code == ErrorCode.NOT_FOUND


def test_activity_stats_like_seed(
    db, make_activity, make_registration, student_user, other_student, make_user, admin_user
):
    third = make_user("student_s3")
    activity = make_activity(status="published", capacity=3)
    r1 = make_registration(activity, student_user)
    make_registration(activity, other_student)
    make_registration(activity, third, status="cancelled")
    checkin_service.create_checkin(db, r1.id, admin_user.id)

    stats = stats_service.get_activity_stats(db, activity.id)
    assert stats["registered_count"] == 2
    assert stats["cancelled_count"] == 1
    assert stats["checked_in_count"] == 1
    assert stats["not_checked_in_count"] == 1
    assert stats["checkin_rate"] == 50.0
    assert stats["checked_in_count"] <= stats["registered_count"]


def test_cancel_then_reregister_and_cancelled_activity_stats(
    db, make_activity, student_user, admin_user
):
    activity = make_activity(status="published", capacity=2)
    reg = registration_service.register_activity(db, activity.id, student_user.id)
    registration_service.cancel_registration(db, reg["id"], student_user.id)
    stats = stats_service.get_activity_stats(db, activity.id)
    assert stats["registered_count"] == 0
    assert stats["cancelled_count"] == 1
    assert stats["checkin_rate"] == 0.0

    registration_service.register_activity(db, activity.id, student_user.id)
    stats = stats_service.get_activity_stats(db, activity.id)
    assert stats["registered_count"] == 1
    assert stats["cancelled_count"] == 0
    assert stats["not_checked_in_count"] == 1

    cancelled = make_activity(status="published", capacity=5)
    registration_service.register_activity(db, cancelled.id, student_user.id)
    cancelled.status = "cancelled"
    db.commit()
    # 取消活动的有效报名仍计入统计；取消活动不自动取消报名
    cstats = stats_service.get_activity_stats(db, cancelled.id)
    assert cstats["registered_count"] == 1
    assert cstats["status"] == "cancelled"


def test_checkin_rate_rounding(db, make_activity, make_registration, make_user, admin_user):
    users = [make_user(f"rate_u{i}") for i in range(3)]
    activity = make_activity(capacity=10)
    regs = [make_registration(activity, u) for u in users]
    checkin_service.create_checkin(db, regs[0].id, admin_user.id)
    stats = stats_service.get_activity_stats(db, activity.id)
    assert stats["registered_count"] == 3
    assert stats["checked_in_count"] == 1
    assert stats["checkin_rate"] == 33.33

    overview = stats_service.get_overview_stats(db)
    assert overview["overall_checkin_rate"] == 33.33


def test_overview_counts_and_top5_rules(
    db, make_activity, make_registration, make_user, admin_user
):
    users = [make_user(f"top_u{i}") for i in range(5)]
    make_activity(title="草稿", status="draft")
    cancelled = make_activity(title="取消", status="cancelled")

    # 创建 6 个非草稿活动，按 created_at 控制“最近创建 5 个”
    base_time = now()
    non_drafts = []
    for i in range(6):
        a = make_activity(title=f"活动{i}", status="published", capacity=10)
        a.created_at = base_time - timedelta(days=10 - i)
        non_drafts.append(a)
    # 另有 1 个取消活动也在最近 5 个中（比最早的那个新）
    cancelled.created_at = base_time - timedelta(days=3)
    db.commit()

    # 最近 5 个非草稿：cancelled, 活动2..5? 依据 created_at:
    # non_drafts[i].created_at = base - (10-i) days -> 活动5 最新(5天前)
    # cancelled = 3天前 -> 最近；草稿排除
    # 最近 5：cancelled(3d), 活动5(5d), 活动4(6d), 活动3(7d), 活动2(8d)
    for idx, count in [(2, 2), (3, 3), (4, 1), (5, 4)]:
        for u in users[:count]:
            make_registration(non_drafts[idx], u)
    for u in users[:2]:
        make_registration(cancelled, u)
    # 活动 4 签到 1 次
    reg4 = db.query(Registration).filter_by(activity_id=non_drafts[4].id).first()
    checkin_service.create_checkin(db, reg4.id, admin_user.id)

    overview = stats_service.get_overview_stats(db)
    assert overview["activity_total"] == 8
    assert overview["draft_count"] == 1
    assert overview["cancelled_count"] == 1
    assert overview["published_count"] == 6
    assert overview["registration_total"] == 2 + 3 + 1 + 4 + 2
    assert overview["checkin_total"] == 1

    top = overview["top_activities"]
    assert len(top) == 5
    # 排序：registered_count DESC, activity_id ASC
    assert [item["title"] for item in top] == ["活动5", "活动3", "取消", "活动2", "活动4"]
    assert top[0]["checkin_rate"] == 0.0
    assert top[4]["checkin_rate"] == 100.0
    # 最早的活动 0/1 不在 Top5
    assert "活动0" not in [item["title"] for item in top]
    assert "活动1" not in [item["title"] for item in top]


def test_stats_api(client, admin_headers, student_headers, make_activity):
    activity = make_activity(title="统计活动", capacity=5)
    res = client.get(f"/api/v1/stats/activities/{activity.id}", headers=admin_headers)
    assert res.status_code == 200
    assert res.json()["data"]["registered_count"] == 0

    forbidden = client.get("/api/v1/stats/overview", headers=student_headers)
    assert forbidden.status_code == 403
    assert forbidden.json()["code"] == 40301

    overview = client.get("/api/v1/stats/overview", headers=admin_headers)
    assert overview.status_code == 200
    assert overview.json()["data"]["activity_total"] == 1
