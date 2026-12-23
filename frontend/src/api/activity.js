import request from './request'

export function listActivities(params) {
  return request({ method: 'get', url: '/activities', params })
}

export function getActivity(id) {
  return request({ method: 'get', url: `/activities/${id}` })
}

export function createActivity(data) {
  return request({ method: 'post', url: '/activities', data })
}

export function updateActivity(id, data) {
  return request({ method: 'put', url: `/activities/${id}`, data })
}

export function deleteActivity(id) {
  return request({ method: 'delete', url: `/activities/${id}` })
}

export function publishActivity(id) {
  return request({ method: 'post', url: `/activities/${id}/publish` })
}

export function cancelActivity(id) {
  return request({ method: 'post', url: `/activities/${id}/cancel` })
}
