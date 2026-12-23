import { flushPromises, mount } from '@vue/test-utils'
import { beforeEach, describe, expect, it, vi } from 'vitest'

vi.mock('@/api/registration', () => ({
  getMyRegistration: vi.fn(),
  registerActivity: vi.fn(),
  cancelRegistration: vi.fn(),
}))

vi.mock('element-plus', () => ({
  ElMessage: { success: vi.fn(), error: vi.fn() },
  ElMessageBox: { confirm: vi.fn().mockResolvedValue('confirm') },
}))

import { getMyRegistration } from '@/api/registration'
import RegistrationButton from '@/components/registration/RegistrationButton.vue'

function mountButton(activity) {
  return mount(RegistrationButton, {
    props: { activity },
    global: {
      stubs: {
        'el-button': {
          template: '<button :disabled="disabled"><slot /></button>',
          props: ['disabled', 'loading', 'type', 'plain', 'size'],
        },
        'el-tag': { template: '<span><slot /></span>', props: ['type', 'size'] },
      },
    },
  })
}

const baseActivity = {
  id: 2,
  status: 'published',
  is_ended: false,
  remaining_slots: 1,
  registered_count: 2,
  capacity: 3,
}

describe('RegistrationButton 状态渲染', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('未报名且有名额显示立即报名', async () => {
    getMyRegistration.mockResolvedValue(null)
    const wrapper = mountButton(baseActivity)
    await flushPromises()
    expect(wrapper.text()).toContain('立即报名')
  })

  it('已报名显示已报名与取消报名', async () => {
    getMyRegistration.mockResolvedValue({ id: 1, status: 'registered' })
    const wrapper = mountButton(baseActivity)
    await flushPromises()
    expect(wrapper.text()).toContain('已报名')
    expect(wrapper.text()).toContain('取消报名')
  })

  it('取消后显示重新报名', async () => {
    getMyRegistration.mockResolvedValue({ id: 1, status: 'cancelled' })
    const wrapper = mountButton(baseActivity)
    await flushPromises()
    expect(wrapper.text()).toContain('重新报名')
  })

  it('名额已满时禁用按钮', async () => {
    getMyRegistration.mockResolvedValue(null)
    const wrapper = mountButton({ ...baseActivity, remaining_slots: 0 })
    await flushPromises()
    const button = wrapper.find('[data-testid="register-btn"]')
    expect(button.exists()).toBe(false)
    expect(wrapper.text()).toContain('名额已满')
  })

  it('活动已取消与已结束显示不可操作文案', async () => {
    getMyRegistration.mockResolvedValue(null)
    const cancelled = mountButton({ ...baseActivity, status: 'cancelled' })
    await flushPromises()
    expect(cancelled.text()).toContain('活动已取消')
    const ended = mountButton({ ...baseActivity, is_ended: true })
    await flushPromises()
    expect(ended.text()).toContain('活动已结束')
  })
})
