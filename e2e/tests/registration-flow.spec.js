import { expect, test } from '@playwright/test'

import { login, logout } from './helpers.js'

const ACTIVITY_TITLE = '校园歌手大赛初赛'

test('核心流程一：报名 → 我的报名 → 取消 → 重新报名', async ({ page }) => {
  // student3（王五）在种子数据中有一条已取消的报名，可从“重新报名”入口走完整闭环
  await login(page, 'student3', 'Student@123456')
  await expect(page).toHaveURL(/\/activities/)

  await page.getByRole('link', { name: ACTIVITY_TITLE }).click()
  await expect(page).toHaveURL(/\/activities\/\d+/)
  await expect(page.getByTestId('reregister-btn')).toBeVisible()

  await page.getByTestId('reregister-btn').click()
  await expect(page.getByTestId('registered-tag')).toHaveText('已报名')
  await expect(page.getByTestId('cancel-registration-btn')).toBeVisible()

  await page.getByRole('menuitem', { name: '我的报名' }).click()
  await expect(page).toHaveURL(/\/my\/registrations/)
  const row = page.locator('.el-table__row', { hasText: ACTIVITY_TITLE })
  await expect(row).toBeVisible()
  await expect(row.getByText('已报名', { exact: true })).toBeVisible()

  await row.getByRole('button', { name: '取消报名' }).click()
  await page.getByRole('button', { name: '确定取消' }).click()
  await expect(row.getByText('已取消', { exact: true })).toBeVisible()

  await row.getByRole('button', { name: '查看活动' }).click()
  await expect(page).toHaveURL(/\/activities\/\d+/)
  await expect(page.getByTestId('reregister-btn')).toBeVisible()
  await page.getByTestId('reregister-btn').click()
  await expect(page.getByTestId('registered-tag')).toHaveText('已报名')

  // 清理：恢复种子中 student3 的已取消状态，避免影响后续用例
  await page.getByTestId('cancel-registration-btn').click()
  await page.getByRole('button', { name: '确定取消' }).click()
  await expect(page.getByTestId('reregister-btn')).toBeVisible()

  await logout(page)
})
