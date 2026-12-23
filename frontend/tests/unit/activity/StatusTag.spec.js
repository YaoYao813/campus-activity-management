import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import StatusTag from '@/components/common/StatusTag.vue'

function render(props) {
  return mount(StatusTag, {
    props,
    global: {
      stubs: {
        'el-tag': {
          props: ['type'],
          template: '<span class="tag" :data-type="type"><slot /></span>',
        },
      },
    },
  })
}

describe('StatusTag', () => {
  it('渲染活动展示状态', () => {
    const wrapper = render({ type: 'activity', value: 'ended' })
    expect(wrapper.text()).toBe('已结束')
    expect(wrapper.find('.tag').attributes('data-type')).toBe('warning')
  })

  it('渲染报名状态', () => {
    const wrapper = render({ type: 'registration', value: 'cancelled' })
    expect(wrapper.text()).toBe('已取消')
    expect(wrapper.find('.tag').attributes('data-type')).toBe('info')
  })

  it('未知值有兜底', () => {
    const wrapper = render({ type: 'activity', value: 'unknown' })
    expect(wrapper.text()).toBe('unknown')
    expect(wrapper.find('.tag').attributes('data-type')).toBe('info')
  })
})
