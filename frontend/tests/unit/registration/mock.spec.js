import { beforeEach, describe, expect, it } from 'vitest'

import { MockError, db, resetDb } from '@/mock/db'
import registrationHandlers from '@/mock/registration'

const register = registrationHandlers['POST /activities/:id/registrations']
const cancel = registrationHandlers['DELETE /registrations/:id']
const getMine = registrationHandlers['GET /activities/:id/registrations/me']

const student1 = () => db.users.find((u) => u.id === 2)
const student3 = () => db.users.find((u) => u.id === 4)
const admin = () => db.users.find((u) => u.id === 1)

function expectCode(fn, code) {
  try {
    fn()
  } catch (err) {
    expect(err).toBeInstanceOf(MockError)
    expect(err.code).toBe(code)
    return
  }
  throw new Error(`expected MockError ${code}`)
}

describe('mock 报名规则', () => {
  beforeEach(() => resetDb())

  it('重复报名返回 40902', () => {
    expectCode(() => register({ params: { id: '2' }, currentUser: student1() }), 40902)
  })

  it('取消后可复用同一记录重新报名', () => {
    const first = getMine({ params: { id: '2' }, currentUser: student3() })
    expect(first.status).toBe('cancelled')
    const restored = register({ params: { id: '2' }, currentUser: student3() })
    expect(restored.id).toBe(first.id)
    expect(restored.status).toBe('registered')
    expect(restored.cancelled_at).toBeNull()
    const rows = db.registrations.filter((r) => r.activity_id === 2 && r.user_id === 4)
    expect(rows).toHaveLength(1)
  })

  it('名额已满返回 40903', () => {
    register({ params: { id: '2' }, currentUser: student3() })
    db.users.push({
      id: 99,
      username: 'student_x',
      password: 'Student@123456',
      real_name: '新同学',
      role: 'student',
      created_at: new Date(),
      updated_at: new Date(),
    })
    const extra = db.users.find((u) => u.id === 99)
    expectCode(() => register({ params: { id: '2' }, currentUser: extra }), 40903)
  })

  it('活动已结束/已取消/草稿不能报名', () => {
    expectCode(() => register({ params: { id: '3' }, currentUser: student3() }), 40904)
    expectCode(() => register({ params: { id: '4' }, currentUser: student3() }), 40907)
    expectCode(() => register({ params: { id: '1' }, currentUser: student3() }), 40907)
  })

  it('非本人取消返回 40301，管理员报名返回 40301', () => {
    expectCode(() => cancel({ params: { id: '2' }, currentUser: student1() }), 40301)
    expectCode(() => register({ params: { id: '2' }, currentUser: admin() }), 40301)
  })

  it('已签到不可取消返回 40909', () => {
    expectCode(() => cancel({ params: { id: '1' }, currentUser: student1() }), 40909)
  })

  it('取消后再取消返回 40907', () => {
    expectCode(() => cancel({ params: { id: '3' }, currentUser: student3() }), 40907)
  })
})
