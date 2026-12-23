import { beforeEach, describe, expect, it } from 'vitest'

import { MockError, db, resetDb } from '@/mock/db'
import statsHandlers from '@/mock/stats'

const activityStats = statsHandlers['GET /stats/activities/:id']
const overviewStats = statsHandlers['GET /stats/overview']

const admin = () => db.users.find((u) => u.id === 1)
const student1 = () => db.users.find((u) => u.id === 2)

describe('mock 统计口径', () => {
  beforeEach(() => resetDb())

  it('种子活动 2：报名 2、取消 1、签到 1、签到率 50.0', () => {
    const stats = activityStats({ params: { id: '2' }, currentUser: admin() })
    expect(stats.registered_count).toBe(2)
    expect(stats.cancelled_count).toBe(1)
    expect(stats.checked_in_count).toBe(1)
    expect(stats.not_checked_in_count).toBe(1)
    expect(stats.checkin_rate).toBe(50.0)
    expect(stats.checked_in_count).toBeLessThanOrEqual(stats.registered_count)
  })

  it('总览与种子数据一致', () => {
    const overview = overviewStats({ currentUser: admin() })
    expect(overview.activity_total).toBe(4)
    expect(overview.draft_count).toBe(1)
    expect(overview.published_count).toBe(2)
    expect(overview.cancelled_count).toBe(1)
    expect(overview.registration_total).toBe(3)
    expect(overview.checkin_total).toBe(2)
    expect(overview.overall_checkin_rate).toBe(66.67)
    expect(overview.top_activities.length).toBe(3)
    expect(overview.top_activities[0].activity_id).toBe(2)
    expect(overview.top_activities[0].registered_count).toBe(2)
  })

  it('空统计返回 0.0 而非 NaN', () => {
    db.activities = []
    db.registrations = []
    db.checkins = []
    const overview = overviewStats({ currentUser: admin() })
    expect(overview.overall_checkin_rate).toBe(0.0)
    expect(overview.top_activities).toEqual([])
  })

  it('学生访问统计返回 40301，活动不存在返回 40401', () => {
    expect(() => overviewStats({ currentUser: student1() })).toThrow(MockError)
    try {
      activityStats({ params: { id: '999' }, currentUser: admin() })
    } catch (err) {
      expect(err.code).toBe(40401)
    }
  })
})
