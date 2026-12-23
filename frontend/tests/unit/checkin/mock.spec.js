import { beforeEach, describe, expect, it } from 'vitest'

import checkinHandlers from '@/mock/checkin'
import { MockError, db, resetDb } from '@/mock/db'

const createCheckin = checkinHandlers['POST /checkins']
const listRoster = checkinHandlers['GET /activities/:id/registrations']

const admin = () => db.users.find((u) => u.id === 1)
const student1 = () => db.users.find((u) => u.id === 2)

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

describe('mock 签到规则', () => {
  beforeEach(() => resetDb())

  it('有效报名签到成功，重复签到返回 40905', () => {
    const result = createCheckin({
      body: { registration_id: 2 },
      currentUser: admin(),
    })
    expect(result.registration_id).toBe(2)
    expect(result.activity_id).toBe(2)
    expect(result.user_id).toBe(3)
    expectCode(() => createCheckin({ body: { registration_id: 2 }, currentUser: admin() }), 40905)
  })

  it('已取消报名签到返回 40906', () => {
    expectCode(() => createCheckin({ body: { registration_id: 3 }, currentUser: admin() }), 40906)
  })

  it('不存在报名返回 40401，非管理员返回 40301', () => {
    expectCode(() => createCheckin({ body: { registration_id: 999 }, currentUser: admin() }), 40401)
    expectCode(
      () => createCheckin({ body: { registration_id: 2 }, currentUser: student1() }),
      40301
    )
  })

  it('名单只包含有效报名并支持筛选与搜索', () => {
    const all = listRoster({ params: { id: '2' }, query: {}, currentUser: admin() })
    expect(all.total).toBe(2)
    expect(all.items.map((i) => i.registration_id)).toEqual([1, 2])
    expect(all.items[0].checked_in).toBe(true)

    const checked = listRoster({
      params: { id: '2' },
      query: { checkin_status: 'checked_in' },
      currentUser: admin(),
    })
    expect(checked.total).toBe(1)

    const unchecked = listRoster({
      params: { id: '2' },
      query: { checkin_status: 'not_checked_in' },
      currentUser: admin(),
    })
    expect(unchecked.total).toBe(1)

    const searched = listRoster({
      params: { id: '2' },
      query: { keyword: '李四' },
      currentUser: admin(),
    })
    expect(searched.total).toBe(1)
    expect(searched.items[0].username).toBe('student2')
  })

  it('草稿活动名单为空', () => {
    const result = listRoster({ params: { id: '1' }, query: {}, currentUser: admin() })
    expect(result.total).toBe(0)
    expect(result.items).toEqual([])
  })
})
