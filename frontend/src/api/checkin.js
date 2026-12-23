import request from './request'

export function listRoster(activityId, params) {
  return request({ method: 'get', url: `/activities/${activityId}/registrations`, params })
}

export function createCheckin(registrationId) {
  return request({ method: 'post', url: '/checkins', data: { registration_id: registrationId } })
}
