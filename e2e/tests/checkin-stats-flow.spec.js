import { expect, test } from '@playwright/test'

import { formatDateTime, login, logout } from './helpers.js'

test('核心流程二：新建发布 → 报名 → 签到 → 统计 → 重复签到被拒', async ({ page, request }) => {
  const title = `E2E 签到流程活动 ${Date.now()}`
  const tomorrow = new Date(Date.now() + 24 * 3600 * 1000)
  const startTime = formatDateTime(new Date(tomorrow.setHours(10, 0, 0, 0)))
  const endTime = formatDateTime(new Date(tomorrow.setHours(12, 0, 0, 0)))

  // 1. 管理员新建并发布活动
  await login(page, 'admin', 'Admin@123456')
  await expect(page).toHaveURL(/\/admin\/activities/)
  await page.getByRole('button', { name: '新建活动' }).click()
  await expect(page).toHaveURL(/\/admin\/activities\/new/)

  await page.getByPlaceholder('请输入活动标题').fill(title)
  await page.getByPlaceholder('请输入活动地点').fill('E2E 测试教室')
  await page.getByPlaceholder('选择开始时间').fill(startTime)
  await page.getByPlaceholder('选择开始时间').press('Enter')
  await page.getByPlaceholder('选择结束时间').fill(endTime)
  await page.getByPlaceholder('选择结束时间').press('Enter')
  await page.getByRole('button', { name: '保存为草稿' }).click()
  await expect(page).toHaveURL(/\/admin\/activities$/)

  const manageRow = page.locator('.el-table__row', { hasText: title })
  await expect(manageRow).toBeVisible()
  await expect(manageRow.getByText('草稿', { exact: true })).toBeVisible()
  await manageRow.getByRole('button', { name: '发布' }).click()
  await expect(manageRow.getByText('已发布', { exact: true })).toBeVisible()
  await logout(page)

  // 2. student1 报名
  await login(page, 'student1', 'Student@123456')
  await page.getByRole('link', { name: title }).click()
  await expect(page.getByTestId('register-btn')).toBeVisible()
  await page.getByTestId('register-btn').click()
  await expect(page.getByTestId('registered-tag')).toHaveText('已报名')
  await logout(page)

  // 3. 管理员进入报名与签到，对 student1 签到
  await login(page, 'admin', 'Admin@123456')
  const rowAfterPublish = page.locator('.el-table__row', { hasText: title })
  await expect(rowAfterPublish).toBeVisible()
  await rowAfterPublish.getByRole('button', { name: '报名与签到' }).click()
  await expect(page).toHaveURL(/\/admin\/activities\/\d+\/attendance/)
  const activityId = Number(page.url().match(/\/admin\/activities\/(\d+)\/attendance/)[1])

  const rosterRow = page.locator('.el-table__row', { hasText: 'student1' })
  await expect(rosterRow).toBeVisible()
  const checkinButton = rosterRow.getByRole('button', { name: '签到' })
  await checkinButton.click()
  await page.getByRole('button', { name: '确认签到' }).click()
  await expect(rosterRow.locator('.el-tag', { hasText: '已签到' })).toBeVisible()
  await expect(rosterRow.getByRole('button', { name: '已签到' })).toBeDisabled()

  // 4. 统计页断言：有效报名 1、已签到 1、签到率 100%
  await page.getByRole('button', { name: '查看统计' }).click()
  await expect(page).toHaveURL(new RegExp(`/admin/stats\\?activity_id=${activityId}`))
  const activityStats = page.locator('.activity-stats-card')
  await expect(activityStats).toContainText(title)
  await expect(
    activityStats.locator('.el-card', { hasText: '有效报名' }).locator('.stat-value')
  ).toHaveText('1')
  await expect(
    activityStats.locator('.el-card', { hasText: '已签到' }).locator('.stat-value')
  ).toHaveText('1')
  await expect(
    activityStats.locator('.el-card', { hasText: '签到率' }).locator('.stat-value')
  ).toHaveText('100%')

  // 5. 再次调用签到接口验证重复签到返回 40905
  const token = await page.evaluate(() => localStorage.getItem('campus_hub_token'))
  const headers = { Authorization: `Bearer ${token}` }
  // 本地默认走 Vite 代理（相对路径）；线上可用 E2E_API_URL 指定后端地址
  const apiBase = (process.env.E2E_API_URL || '').replace(/\/$/, '')
  const rosterResp = await request.get(
    `${apiBase}/api/v1/activities/${activityId}/registrations?keyword=student1`,
    { headers }
  )
  expect(rosterResp.ok()).toBeTruthy()
  const rosterBody = await rosterResp.json()
  expect(rosterBody.code).toBe(0)
  expect(rosterBody.data.total).toBe(1)
  const registrationId = rosterBody.data.items[0].registration_id

  const duplicate = await request.post(`${apiBase}/api/v1/checkins`, {
    headers,
    data: { registration_id: registrationId },
  })
  expect(duplicate.status()).toBe(409)
  const duplicateBody = await duplicate.json()
  expect(duplicateBody.code).toBe(40905)
  expect(duplicateBody.message).toBe('已签到，请勿重复签到')
  expect(duplicateBody.data).toBeNull()
})
