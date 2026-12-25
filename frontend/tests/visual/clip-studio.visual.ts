import { test, expect } from '@playwright/test';

test.use({ storageState: { cookies: [], origins: [] } });

test.describe('CLIP-009 — Visual Regression (Clip Studio)', () => {
  const EDITOR_URL = '/studio/drafts/draft-123';

  test.describe.configure({ timeout: 120000 });

  test.beforeEach(async ({ page }) => {
    test.setTimeout(120000);
    // Mock API routes for stable visual screenshots
    await page.route('**/api/v1/drafts/*', (route) => {
      return route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          id: 'draft-visual',
          name: 'Visual Regression Draft',
          version: 1,
          duration: 120,
          metadata: { total_clips: 5 },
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

    await page.route('**/api/v1/renders/*/variants', (route) => {
      return route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify([]),
      });
    });

    await page.goto(EDITOR_URL);
    await expect(page.getByRole('heading', { name: 'Visual Regression Draft' })).toBeVisible({ timeout: 60000 });
  });

  test('desktop viewport — full 4-pane editor layout', async ({ page }) => {
    await page.setViewportSize({ width: 1920, height: 1080 });

    // Capture full-page screenshot for visual regression baseline
    await expect(page).toHaveScreenshot('clip-studio-desktop.png', {
      fullPage: true,
    });
  });

  test('tablet viewport — preview + one sidebar', async ({ page }) => {
    await page.setViewportSize({ width: 1024, height: 768 });
    await expect(page.getByRole('banner')).toBeVisible();
    await expect(page.getByRole('main', { name: 'Video preview' })).toBeVisible();

    await expect(page).toHaveScreenshot('clip-studio-tablet.png', {
      fullPage: true,
    });
  });

  test('mobile viewport — single column layout', async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 667 });
    await expect(page.getByRole('banner')).toBeVisible();
    await expect(page.getByRole('main', { name: 'Video preview' })).toBeVisible();

    await expect(page).toHaveScreenshot('clip-studio-mobile.png', {
      fullPage: true,
    });
  });
});
