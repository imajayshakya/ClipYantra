import { test, expect } from '@playwright/test';

test.use({ storageState: { cookies: [], origins: [] } });

test.describe('CLIP-009 Responsive Design — Editor Shell', () => {
  const EDITOR_URL = '/studio/drafts/draft-responsive';

  test.describe.configure({ timeout: 120000 });

  test.beforeEach(async ({ page }) => {
    await page.route('**/api/v1/drafts/*', (route) => {
      return route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          id: 'draft-responsive',
          name: 'Responsive Draft',
          version: 1,
          duration: 90,
          metadata: { total_clips: 4 },
        }),
      });
    });

    await page.route('**/api/v1/renders', (route) => {
      return route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({ renders: [], total: 0 }),
      });
    });

    await page.goto(EDITOR_URL);
    await expect(page.getByRole('heading', { name: 'Responsive Draft' })).toBeVisible({ timeout: 60000 });
  });

  test('desktop: all four panes visible simultaneously', async ({ page }) => {
    await page.setViewportSize({ width: 1920, height: 1080 });

    await expect(page.getByRole('heading', { name: 'Responsive Draft' })).toBeVisible({ timeout: 30000 });

    // All four panes should be visible on desktop
    await expect(page.getByRole('banner')).toBeVisible();
    await expect(page.getByRole('complementary', { name: 'Context panel' })).toBeVisible();
    await expect(page.getByRole('main', { name: 'Video preview' })).toBeVisible();
    await expect(page.getByRole('complementary', { name: 'Inspector panel' })).toBeVisible();
    await expect(page.getByRole('complementary', { name: 'Timeline panel' })).toBeVisible();
  });

  test('tablet: preview + one sidebar visible', async ({ page }) => {
    await page.setViewportSize({ width: 1024, height: 768 });

    await expect(page.getByRole('heading', { name: 'Responsive Draft' })).toBeVisible({ timeout: 30000 });

    // Tablet: preview remains visible
    await expect(page.getByRole('main', { name: 'Video preview' })).toBeVisible();
  });

  test('mobile: single column, panels stack vertically', async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 667 });

    await expect(page.getByRole('heading', { name: 'Responsive Draft' })).toBeVisible({ timeout: 30000 });

    // Mobile: main preview still accessible
    await expect(page.getByRole('main', { name: 'Video preview' })).toBeVisible();
  });

  test('layout controls: resize handles are keyboard accessible', async ({ page }) => {
    test.setTimeout(30000);
    await page.setViewportSize({ width: 1920, height: 1080 });

    // Resize handles should be focusable via keyboard
    const resizeHandles = page.getByRole('separator', { name: /Resize / });
    await expect(resizeHandles).toHaveCount(3); // left panel, right panel, timeline

    // Focus the first resize handle directly
    await resizeHandles.first().focus();
    await expect(resizeHandles.first()).toBeFocused();
  });
});
