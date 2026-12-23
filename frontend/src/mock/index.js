import activityHandlers from './activity'
import authHandlers from './auth'
import checkinHandlers from './checkin'
import { MockError, db, mockState } from './db'
import registrationHandlers from './registration'
import statsHandlers from './stats'

const routeTable = []

function register(handlers) {
  for (const [key, handler] of Object.entries(handlers)) {
    const [method, path] = key.split(' ')
    routeTable.push({
      method: method.toUpperCase(),
      segments: path.split('/').filter(Boolean),
      handler,
    })
  }
}

register(authHandlers)
register(activityHandlers)
register(registrationHandlers)
register(checkinHandlers)
register(statsHandlers)

function match(method, url) {
  const segments = url.split('?')[0].split('/').filter(Boolean)
  for (const route of routeTable) {
    if (route.method !== method) continue
    if (route.segments.length !== segments.length) continue
    const params = {}
    let ok = true
    for (let i = 0; i < route.segments.length; i += 1) {
      const pattern = route.segments[i]
      if (pattern.startsWith(':')) {
        params[pattern.slice(1)] = decodeURIComponent(segments[i])
      } else if (pattern !== segments[i]) {
        ok = false
        break
      }
    }
    if (ok) return { handler: route.handler, params }
  }
  return null
}

function sleep(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms))
}

export async function mockRequest({ method, url, params = {}, data = null, token = null }) {
  if (mockState.delayMs > 0) await sleep(mockState.delayMs)
  const upperMethod = String(method).toUpperCase()
  const matched = match(upperMethod, url)
  if (!matched) {
    throw new MockError(40401, '资源不存在')
  }
  const currentUser = token ? db.users.find((u) => token === `mock-token-${u.id}`) || null : null
  const { handler, params: pathParams } = matched
  const result = handler({
    params: pathParams,
    query: params || {},
    body: data,
    currentUser,
    token,
  })
  return result
}
