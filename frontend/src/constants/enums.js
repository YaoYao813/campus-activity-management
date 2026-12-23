export const ROLE = { STUDENT: 'student', ADMIN: 'admin' }
export const ACTIVITY_STATUS = { DRAFT: 'draft', PUBLISHED: 'published', CANCELLED: 'cancelled' }
export const REGISTRATION_STATUS = { REGISTERED: 'registered', CANCELLED: 'cancelled' }

export function getActivityDisplayStatus(activity) {
  if (!activity) return ''
  if (activity.status === 'cancelled') return 'cancelled'
  if (activity.is_ended) return 'ended'
  return activity.status // 'draft' | 'published'
}

export const ACTIVITY_DISPLAY_META = {
  draft: { label: '草稿', tagType: 'info' },
  published: { label: '已发布', tagType: 'success' },
  ended: { label: '已结束', tagType: 'warning' },
  cancelled: { label: '已取消', tagType: 'danger' },
}

export const REGISTRATION_STATUS_META = {
  registered: { label: '已报名', tagType: 'success' },
  cancelled: { label: '已取消', tagType: 'info' },
}

export const ROLE_META = {
  student: { label: '学生', tagType: 'primary' },
  admin: { label: '管理员', tagType: 'danger' },
}
