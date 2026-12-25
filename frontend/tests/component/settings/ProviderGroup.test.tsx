import { render, screen } from '@testing-library/react';
import { ProviderGroup } from '@/app/(dashboard)/settings/components/ProviderGroup';
import type { ProviderWithMeta } from '@/types/providers';

const mockProviders: ProviderWithMeta[] = [
  {
    provider_name: 'Gemini 4 Hydrogen',
    model_id: 'gemini-4-hydrogen',
    supported_modalities: ['text', 'image'],
    supported_languages: ['en', 'es', 'fr'],
    max_context_tokens: 2000000,
    supports_structured_output: true,
    supports_streaming: true,
    cost_per_1m_input_usd: 0.15,
    cost_per_1m_output_usd: 0.6,
    rate_limit_rpm: 1000,
    rate_limit_tpm: 4000000,
    data_retention: '30 days',
    zero_retention_available: false,
    source: 'google_ai_studio',
    health: 'healthy',
    isDefault: false,
  },
  {
    provider_name: 'Gemini 4 Argon',
    model_id: 'gemini-4-argon',
    supported_modalities: ['text'],
    supported_languages: ['en'],
    max_context_tokens: 1000000,
    supports_structured_output: true,
    supports_streaming: false,
    cost_per_1m_input_usd: 0.1,
    cost_per_1m_output_usd: 0.4,
    rate_limit_rpm: 500,
    rate_limit_tpm: 2000000,
    data_retention: '30 days',
    zero_retention_available: false,
    source: 'google_ai_studio',
    health: 'healthy',
    isDefault: false,
  },
];

describe('ProviderGroup', () => {
  test('renders section heading with source label', () => {
    render(
      <ProviderGroup providers={mockProviders} selectedProviderId={null} onSelect={jest.fn()} />
    );
    // Source label appears in heading and in SourceBadge for each card
    expect(screen.getAllByText('Google AI Studio')).toHaveLength(3);
  });

  test('renders all provider cards', () => {
    render(
      <ProviderGroup providers={mockProviders} selectedProviderId={null} onSelect={jest.fn()} />
    );
    expect(screen.getByText('Gemini 4 Hydrogen')).toBeInTheDocument();
    expect(screen.getByText('Gemini 4 Argon')).toBeInTheDocument();
  });

  test('renders grid layout', () => {
    render(
      <ProviderGroup providers={mockProviders} selectedProviderId={null} onSelect={jest.fn()} />
    );
    // Grid is a div with grid classes, not a radiogroup
    // Use getAllByText to find the heading (first one), then find the grid
    const headings = screen.getAllByText('Google AI Studio');
    const heading = headings[0];
    const grid = heading?.closest('section')?.querySelector('.grid');
    expect(grid).toBeInTheDocument();
    expect(grid).toHaveClass('grid');
    expect(grid).toHaveClass('gap-4');
  });

  test('renders nothing when providers array is empty', () => {
    const { container } = render(
      <ProviderGroup providers={[]} selectedProviderId={null} onSelect={jest.fn()} />
    );
    expect(container.firstChild).toBeNull();
  });

  test('passes disabled prop to provider cards', () => {
    render(
      <ProviderGroup
        providers={mockProviders}
        selectedProviderId={null}
        onSelect={jest.fn()}
        disabled
      />
    );
    // Cards should have opacity-60 when disabled - use provider name to find card elements
    const cards = screen
      .getAllByRole('radio')
      .filter((el) => el.querySelector('h3')?.textContent?.includes('Gemini'));
    cards.forEach((card) => {
      expect(card).toHaveAttribute('class', expect.stringContaining('opacity-60'));
    });
  });

  test('has correct aria-labelledby on section', () => {
    render(
      <ProviderGroup providers={mockProviders} selectedProviderId={null} onSelect={jest.fn()} />
    );
    const section = screen.getByRole('region');
    expect(section).toHaveAttribute('aria-labelledby', 'source-google_ai_studio-heading');
  });
});
