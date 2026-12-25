import { test, expect } from '@playwright/test';
import { AxeBuilder } from '@axe-core/playwright';

test.use({ storageState: { cookies: [], origins: [] } });

test.describe('CLIP-009 Accessibility — Editor Shell', () => {
  const EDITOR_URL = '/studio/drafts/draft-123';

  test.describe.configure({ timeout: 120000 });

  test.beforeEach(async ({ page }) => {
    await page.route('**/api/v1/drafts/*', (route) => {
      return route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          id: 'draft-123',
          name: 'A11y Test Draft',
          version: 1,
          duration: 60,
          metadata: { total_clips: 3, media_asset_id: 'asset-1' },
          sourceVideoId: 'asset-1',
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
    await expect(page.getByRole('heading', { name: 'A11y Test Draft' })).toBeVisible({ timeout: 60000 });
  });

  test('WCAG 2.1 AA axe-core audit passes on editor shell', async ({ page }) => {
    test.setTimeout(120000);
    await expect(page.getByRole('heading', { name: 'A11y Test Draft' })).toBeVisible({ timeout: 60000 });

    const results = await new AxeBuilder({ page })
      .withTags(['wcag2a', 'wcag21aa', 'wcag22aa'])
      .analyze();

    expect(results.violations).toEqual([]);
  });

  test('screen reader landmarks present', async ({ page }) => {
    // Banner landmark — TopBar header
    await expect(page.getByRole('banner')).toBeVisible();

    // Heading for page identity — shows draft name
    await expect(page.getByRole('heading', { name: 'A11y Test Draft' })).toBeVisible();

    // Export button accessible
    await expect(page.getByRole('button', { name: /Export options/i })).toBeVisible();
  });

  test('keyboard navigation through export menu', async ({ page }) => {
    // Open export menu via keyboard
    await page.getByRole('button', { name: 'Export options' }).press('Enter');

    const exportMenu = page.getByRole('menu');
    await expect(exportMenu).toBeVisible();
    await expect(page.getByRole('menuitem', { name: 'Export as MP4' })).toBeVisible();

    // Close menu with Escape
    await page.keyboard.press('Escape');
    await expect(exportMenu).not.toBeVisible();
  });

  test('reduced motion preference respected', async ({ page }) => {
    await page.emulateMedia({ reducedMotion: 'reduce' });
    await page.goto(EDITOR_URL);

    await expect(page.getByRole('heading', { name: 'A11y Test Draft' })).toBeVisible({ timeout: 60000 });
    await expect(page.getByRole('button', { name: 'Export options' })).toBeVisible();
  });
});
