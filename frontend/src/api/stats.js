import request from './request'

export function getActivityStats(activityId) {
  return request({ method: 'get', url: `/stats/activities/${activityId}` })
}

export function getOverviewStats() {
  return request({ method: 'get', url: '/stats/overview' })
}
