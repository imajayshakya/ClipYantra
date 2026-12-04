import { createElement } from 'react';
import { render, screen, within } from '@testing-library/react';
import LibraryPage from '../../app/(dashboard)/library/page';

test('names the duplicate action for the project in its library row', () => {
  render(createElement(LibraryPage));
  const row = screen.getByRole('row', { name: /Podcast Episode #42/ });
  expect(within(row).getByRole('button', { name: 'Duplicate Podcast Episode #42' })).toBeTruthy();
});
