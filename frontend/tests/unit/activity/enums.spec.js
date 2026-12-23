import { describe, expect, it } from 'vitest'

import {
  ACTIVITY_DISPLAY_META,
  REGISTRATION_STATUS_META,
  getActivityDisplayStatus,
} from '@/constants/enums'

describe('getActivityDisplayStatus', () => {
  it('已取消优先于已结束', () => {
    expect(getActivityDisplayStatus({ status: 'cancelled', is_ended: true })).toBe('cancelled')
  })

  it('未结束的草稿与已发布保持原状态', () => {
    expect(getActivityDisplayStatus({ status: 'draft', is_ended: false })).toBe('draft')
    expect(getActivityDisplayStatus({ status: 'published', is_ended: false })).toBe('published')
  })

  it('已发布且已结束显示 ended', () => {
    expect(getActivityDisplayStatus({ status: 'published', is_ended: true })).toBe('ended')
  })

  it('展示状态都有对应文案与标签类型', () => {
    for (const key of ['draft', 'published', 'ended', 'cancelled']) {
      expect(ACTIVITY_DISPLAY_META[key]).toBeTruthy()
      expect(ACTIVITY_DISPLAY_META[key].label).toBeTruthy()
      expect(ACTIVITY_DISPLAY_META[key].tagType).toBeTruthy()
    }
    expect(REGISTRATION_STATUS_META.registered.label).toBe('已报名')
    expect(REGISTRATION_STATUS_META.cancelled.label).toBe('已取消')
  })
})
