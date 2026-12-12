import { test, expect } from '@playwright/test'

test('切换、筛选、独占、快捷键和删除确认', async ({ page }) => {
  const errors: string[] = []
  page.on('pageerror', (err) => errors.push(err.message))
  await page.goto('/')
  const cards = page.getByRole('article')
  await expect(cards).toHaveCount(8)
  await page.evaluate(() =>
    Promise.all(Array.from(document.images, (i) => i.decode().catch(() => {}))),
  )
  await page.screenshot({ path: 'build/library-dark.png' })
  await cards.nth(1).getByRole('switch').click()
  await expect(cards.nth(1).getByRole('switch')).toBeChecked()
  await page.getByText('已启用', { exact: true }).click()
  await expect(cards).toHaveCount(2)
  await cards.last().getByTitle('模组操作').click()
  await page.getByText('仅启用此项').click()
  await expect(cards).toHaveCount(1)
  await cards.first().click({ button: 'right' })
  await page.locator('.mod-menu').getByText('查看快捷键').click()
  await expect(page.getByText('切换样式')).toBeVisible()
  await page.keyboard.press('Escape')
  await cards.first().getByTitle('模组操作').click()
  await page.getByText('删除模组', { exact: true }).click()
  await page.getByText('取消', { exact: true }).click()
  await expect(cards).toHaveCount(1)
  await page.getByTitle('列表视图').click()
  await expect(page.locator('.list-view')).toBeVisible()
  await page.getByTitle('切换浅色模式').click()
  await page.setViewportSize({ width: 1020, height: 640 })
  await page.getByText('全部', { exact: true }).click()
  await page.evaluate(() =>
    Promise.all(document.getAnimations().map((a) => a.finished.catch(() => {}))),
  )
  await page.screenshot({ path: 'build/library-light.png' })
  expect(errors).toEqual([])
})

test('切换游戏、命令面板、仓库与首次配置', async ({ page }) => {
  await page.goto('/')
  await page.getByTitle('切换游戏', { exact: true }).click()
  await page.locator('.game-menu').getByText('绝区零').click()
  await page.getByText('前往设置').click()
  await expect(page.getByText('游戏管理与目录')).toBeVisible()
  await page.keyboard.press('Control+k')
  await page.getByRole('dialog').getByRole('textbox').fill('终末地')
  await page.keyboard.press('Enter')
  await expect(page.locator('h1')).toHaveText('管理员')
  await page.getByRole('navigation').getByText('仓库').click()
  await page.getByText('示例模组.zip').click()
  await page.getByText('删除', { exact: true }).click()
  await expect(page.getByRole('dialog')).toContainText('示例模组.zip')
  await page.keyboard.press('Escape')
  await expect(page.getByRole('dialog')).toHaveCount(0)
})

test('慢扫描不会覆盖当前角色', async ({ page }) => {
  await page.goto('/')
  await expect(page.getByRole('article')).toHaveCount(8)
  await page.evaluate(() => {
    const host = window as unknown as {
      __TAURI_INTERNALS__: {
        invoke: (name: string, args: Record<string, unknown>) => Promise<unknown>
      }
      release: () => void
      finished: boolean
    }
    const ipc = host.__TAURI_INTERNALS__
    const original = ipc.invoke
    ipc.invoke = async (name, args) => {
      if (name === 'get_mods' && args.character === 'Augusta') {
        await new Promise<void>((resolve) => {
          host.release = resolve
        })
        host.finished = true
      }
      return original(name, args)
    }
  })
  await page.locator('.roster').getByText('Augusta').click()
  await page.waitForFunction(() => 'release' in window)
  await page.locator('.roster').getByText('Baizhi').click()
  await expect(page.getByRole('article')).toHaveCount(2)
  await page.evaluate(() => (window as unknown as { release: () => void }).release())
  await page.waitForFunction(() => 'finished' in window)
  await page.evaluate(
    () => new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve))),
  )
  await expect(page.getByRole('article')).toHaveCount(2)
  await expect(page.getByRole('article').first()).toContainText('Baizhi')
})

test('最小窗口布局、预览选择与取消', async ({ page }) => {
  await page.setViewportSize({ width: 1020, height: 640 })
  await page.goto('/')
  const cards = page.getByRole('article')
  await expect(cards).toHaveCount(8)
  const rects = await cards.evaluateAll((list) =>
    list.map((item) => item.getBoundingClientRect().toJSON()),
  )
  expect(rects[0].y).toEqual(rects[2].y)
  expect(rects[3].y).toBeGreaterThan(rects[0].bottom)
  expect(rects[2].right).toBeLessThan(1020)
  await page.getByTitle('预览比例').click()
  await page.getByText('1:1', { exact: true }).click()
  await expect(page.locator('.gallery')).toHaveClass(/square/)
  await cards.first().getByTitle('模组操作').click()
  await page.getByText('更换预览图', { exact: true }).click()
  await page.locator('input[type=file]').setInputFiles('assets/icon.png')
  await expect(page.getByAltText('新预览图')).toBeVisible()
  await page.keyboard.press('Escape')
  await expect(page.getByRole('dialog')).toHaveCount(0)
  await page.getByRole('navigation').getByText('角色').click()
  await page.getByText('新建角色', { exact: true }).click()
  await page.keyboard.press('Escape')
  await expect(page.getByRole('dialog')).toHaveCount(0)
})
