import request from './request'

export function register(data) {
  return request({ method: 'post', url: '/auth/register', data })
}

export function login(data) {
  return request({ method: 'post', url: '/auth/login', data })
}

export function fetchMe() {
  return request({ method: 'get', url: '/auth/me' })
}
