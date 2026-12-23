import { MockError, db, registeredCount, requireAdmin } from './db'

function rate(checkedIn, registered) {
  if (registered <= 0) return 0.0
  return Math.round((checkedIn * 100 * 100) / registered) / 100
}

function cancelledCount(activityId) {
  return db.registrations.filter((r) => r.activity_id === activityId && r.status === 'cancelled')
    .length
}

function checkedInCount(activityId) {
  return db.checkins.filter((c) => {
    const reg = db.registrations.find((r) => r.id === c.registration_id)
    return reg && reg.activity_id === activityId && reg.status === 'registered'
  }).length
}

export default {
  'GET /stats/activities/:id': ({ params, currentUser }) => {
    requireAdmin(currentUser)
    const activityId = Number(params.id)
    const activity = db.activities.find((a) => a.id === activityId)
    if (!activity) throw new MockError(40401, '资源不存在')
    const registered = registeredCount(activityId)
    const checkedIn = checkedInCount(activityId)
    return {
      activity_id: activity.id,
      title: activity.title,
      status: activity.status,
      capacity: activity.capacity,
      registered_count: registered,
      cancelled_count: cancelledCount(activityId),
      checked_in_count: checkedIn,
      not_checked_in_count: registered - checkedIn,
      checkin_rate: rate(checkedIn, registered),
    }
  },

  'GET /stats/overview': ({ currentUser }) => {
    requireAdmin(currentUser)
    const statusCount = (status) => db.activities.filter((a) => a.status === status).length
    const draftCount = statusCount('draft')
    const publishedCount = statusCount('published')
    const cancelledCnt = statusCount('cancelled')
    const registrationTotal = db.registrations.filter((r) => r.status === 'registered').length
    const checkinTotal = db.checkins.length

    const recent = db.activities
      .filter((a) => a.status !== 'draft')
      .sort((a, b) => b.created_at.getTime() - a.created_at.getTime() || b.id - a.id)
      .slice(0, 5)
      .map((activity) => {
        const registered = registeredCount(activity.id)
        const checkedIn = checkedInCount(activity.id)
        return {
          activity_id: activity.id,
          title: activity.title,
          status: activity.status,
          capacity: activity.capacity,
          registered_count: registered,
          checked_in_count: checkedIn,
          checkin_rate: rate(checkedIn, registered),
        }
      })
    recent.sort((a, b) => b.registered_count - a.registered_count || a.activity_id - b.activity_id)

    return {
      activity_total: db.activities.length,
      draft_count: draftCount,
      published_count: publishedCount,
      cancelled_count: cancelledCnt,
      registration_total: registrationTotal,
      checkin_total: checkinTotal,
      overall_checkin_rate: rate(checkinTotal, registrationTotal),
      top_activities: recent,
    }
  },
}
