import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { Providers } from '@/components/providers';
import DashboardLayout from '@/app/(dashboard)/layout';
import DashboardPage from '@/app/(dashboard)/page';
import LibraryPage from '@/app/(dashboard)/library/page';
import EditorIndexPage from '@/app/(dashboard)/editor/page';
import LoginPage from '@/app/(auth)/login/page';

const paths = [
  '/',
  '/library',
  '/editor',
  '/editor/1',
  '/settings',
  '/settings?tab=profile',
  '/settings?tab=account',
];

describe('preview navigation', () => {
  test('existing shell and screen links target implemented preview routes', () => {
    const { container } = render(
      <>
        <DashboardLayout>
          <DashboardPage />
        </DashboardLayout>
        <LibraryPage />
        <EditorIndexPage />
        <LoginPage />
      </>
    );

    const links = Array.from(container.querySelectorAll<HTMLAnchorElement>('a[href]'));
    expect(links.length).toBeGreaterThan(15);
    for (const link of links) {
      expect(paths).toContain(link.getAttribute('href'));
    }
  });

  test('unimplemented creation action explains its preview state', async () => {
    const user = userEvent.setup();
    render(
      <DashboardLayout>
        <LibraryPage />
      </DashboardLayout>
    );

    const actions = screen.getAllByRole('button', { name: 'New Project' });
    await user.click(actions[0]);

    expect(screen.getByRole('status', { name: 'Preview workflow availability' })).toHaveTextContent(
      'Creation, uploads, editing and publishing are not connected in this preview.'
    );
  });
});

describe('provider integration', () => {
  test('the root provider supplies a stable React Query client', () => {
    const queryClients = new Set();

    function Consumer() {
      const { useQueryClient } = require('@tanstack/react-query');
      queryClients.add(useQueryClient());
      return null;
    }

    const { rerender } = render(
      <Providers>
        <Consumer />
      </Providers>
    );
    rerender(
      <Providers>
        <Consumer />
      </Providers>
    );

    expect(queryClients.size).toBe(1);
  });
});
