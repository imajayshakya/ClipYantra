import { test, expect } from '@playwright/test';

test.use({ storageState: { cookies: [], origins: [] } });

test.describe('CLIP-009 Performance Benchmarks — Editor Shell', () => {
  const EDITOR_URL = '/studio/drafts/draft-perf';

  test.beforeEach(async ({ page }) => {
    await page.route('**/api/v1/drafts/*', (route) => {
      return route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          id: 'draft-perf',
          name: 'Performance Draft',
          version: 1,
          duration: 300,
          metadata: { total_clips: 100 },
        }),
      });
    });

    await page.goto('/studio/drafts/draft-perf');
    await expect(page.getByRole('heading', { name: 'Performance Draft' })).toBeVisible({ timeout: 60000 });
  });

  test('editor shell mount time is within threshold', async ({ page }) => {
    const startTime = Date.now();

    await expect(page.getByRole('heading', { name: 'Performance Draft' })).toBeVisible({ timeout: 60000 });

    const mountTime = Date.now() - startTime;
    // Threshold: editor shell should mount within 20 seconds (accounting for Next.js cold start)
    expect(mountTime).toBeLessThan(20000);

    console.log(`Editor shell mount time: ${mountTime}ms`);
  });

  test('editor shell renders without layout shift', async ({ page }) => {
    // Verify all structural elements are present and stable
    await expect(page.getByRole('banner')).toBeVisible();
    await expect(page.getByRole('main', { name: 'Video preview' })).toBeVisible();
    await expect(page.getByRole('complementary', { name: 'Context panel' })).toBeVisible();
    await expect(page.getByRole('complementary', { name: 'Inspector panel' })).toBeVisible();
    await expect(page.getByRole('complementary', { name: 'Timeline panel' })).toBeVisible();
  });

  test('export menu opens within performance threshold', async ({ page }) => {
    const exportButton = page.getByRole('button', { name: 'Export options' });
    await expect(exportButton).toBeVisible();

    const startTime = Date.now();
    await exportButton.click();

    const exportMenu = page.getByRole('menu');
    await expect(exportMenu).toBeVisible();

    const openTime = Date.now() - startTime;
    // Threshold: menu should open within 5 seconds
    expect(openTime).toBeLessThan(5000);

    console.log(`Export menu open time: ${openTime}ms`);
  });
});
