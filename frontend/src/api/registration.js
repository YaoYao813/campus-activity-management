import request from './request'

export function registerActivity(activityId) {
  return request({ method: 'post', url: `/activities/${activityId}/registrations` })
}

export function getMyRegistration(activityId) {
  return request({ method: 'get', url: `/activities/${activityId}/registrations/me` })
}

export function listMyRegistrations(params) {
  return request({ method: 'get', url: '/registrations/mine', params })
}

export function cancelRegistration(registrationId) {
  return request({ method: 'delete', url: `/registrations/${registrationId}` })
}
