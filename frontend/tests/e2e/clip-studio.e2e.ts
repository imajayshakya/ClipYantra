import { test, expect } from '@playwright/test';

test.use({ storageState: { cookies: [], origins: [] } });

test.describe('CLIP-009 Integration Polish — Full Editor Workflow', () => {
  const EDITOR_URL = '/studio/drafts/draft-123';

  test.describe.configure({ timeout: 120000 });

  test.beforeEach(async ({ page }) => {
    await page.route('**/api/v1/drafts/*', (route) => {
      return route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          id: 'draft-123',
          name: 'E2E Test Draft',
          version: 1,
          duration: 60,
          metadata: { total_clips: 3, media_asset_id: 'asset-1' },
          sourceVideoId: 'asset-1',
        }),
      });
    });

    await page.goto(EDITOR_URL);
      await expect(page).toHaveURL(EDITOR_URL);
  });

  test('full editor workflow: navigate → editor shell → 4 panes → export dropdown → keyboard navigation', async ({
    page,
  }) => {
    // 1. Navigate to the draft editor page (already done in beforeEach)
    await expect(page).toHaveURL(EDITOR_URL);

    // Wait for the editor shell to load (draft fetch completes)
    await expect(page.getByRole('heading', { name: 'E2E Test Draft' })).toBeVisible({ timeout: 60000 });

    // 2. Verify the editor shell loads with all four panes
    // TopBar — banner landmark
    await expect(page.getByRole('banner')).toBeVisible();

    // LeftContextPanel — complementary region
    await expect(page.getByRole('complementary', { name: 'Context panel' })).toBeVisible();

    // PreviewCanvas — main region with video preview
    await expect(page.getByRole('main', { name: 'Video preview' })).toBeVisible();

    // RightInspectorPanel — complementary region
    await expect(page.getByRole('complementary', { name: 'Inspector panel' })).toBeVisible();

    // BottomTimeline — complementary region
    await expect(page.getByRole('complementary', { name: 'Timeline panel' })).toBeVisible();

    // 3. Open the Export dropdown via the export button
    const exportButton = page.getByRole('button', { name: 'Export options' });
    await exportButton.click();

    const exportMenu = page.getByRole('menu');
    await expect(exportMenu).toBeVisible();

    // 4. Verify export options are visible
    await expect(page.getByRole('menuitem', { name: 'Export as MP4' })).toBeVisible();
    await expect(page.getByRole('menuitem', { name: 'Export as GIF' })).toBeVisible();
    await expect(page.getByRole('menuitem', { name: 'Export Project JSON' })).toBeVisible();

    // 5. Close the menu with Escape and verify state resets
    await page.keyboard.press('Escape');
    await expect(exportMenu).not.toBeVisible();

    // 6. Verify editor shell is still intact after menu closes
    await expect(page.getByRole('banner')).toBeVisible();
    await expect(page.getByRole('complementary', { name: 'Context panel' })).toBeVisible();
    await expect(page.getByRole('main', { name: 'Video preview' })).toBeVisible();
    await expect(page.getByRole('complementary', { name: 'Inspector panel' })).toBeVisible();
    await expect(page.getByRole('complementary', { name: 'Timeline panel' })).toBeVisible();

    // 7. Keyboard navigation through resize handles
    const resizeHandles = page.getByRole('separator', { name: /Resize / });
    await expect(resizeHandles).toHaveCount(3); // left panel, right panel, timeline

    // Directly focus the first resize handle and test keyboard resize
    const firstHandle = resizeHandles.first();
    await firstHandle.focus();
    await expect(firstHandle).toBeFocused();

    // Use arrow keys to resize left panel
    await firstHandle.press('ArrowRight');
    await firstHandle.press('ArrowLeft');

    // Verify shell still intact
    await expect(page.getByRole('heading', { name: 'E2E Test Draft' })).toBeVisible();
  });
});