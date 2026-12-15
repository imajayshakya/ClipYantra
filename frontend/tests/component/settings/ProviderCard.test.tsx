import { render, screen, fireEvent } from '@testing-library/react';
import { ProviderCard } from '@/app/(dashboard)/settings/components/ProviderCard';
import type { ProviderWithMeta } from '@/types/providers';

const mockProvider: ProviderWithMeta = {
  provider_name: 'Gemini 4 Hydrogen',
  model_id: 'gemini-4-hydrogen',
  supported_modalities: ['text', 'image'],
  supported_languages: ['en', 'es', 'fr', 'de', 'ja', 'zh'],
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
};

describe('ProviderCard', () => {
  test('renders provider name, model ID, and source badge', () => {
    render(<ProviderCard provider={mockProvider} selectedProviderId={null} onSelect={jest.fn()} />);
    expect(screen.getByText('Gemini 4 Hydrogen')).toBeInTheDocument();
    expect(screen.getByText('gemini-4-hydrogen')).toBeInTheDocument();
    expect(screen.getByText('Google AI Studio')).toBeInTheDocument();
  });

  test('shows health indicator', () => {
    render(<ProviderCard provider={mockProvider} selectedProviderId={null} onSelect={jest.fn()} />);
    expect(screen.getByRole('status', { name: 'Provider health: Healthy' })).toBeInTheDocument();
  });

  test('displays key specs: context, modalities, languages, cost, rate limits, retention', () => {
    render(<ProviderCard provider={mockProvider} selectedProviderId={null} onSelect={jest.fn()} />);
    expect(screen.getByText('2.0M')).toBeInTheDocument(); // context tokens (formatTokens outputs "2.0M")
    expect(screen.getByText('Text')).toBeInTheDocument();
    expect(screen.getByText('Image')).toBeInTheDocument();
    expect(screen.getByText('en, es, fr, de, ja')).toBeInTheDocument(); // first 5 languages
    expect(screen.getByText('+1 more')).toBeInTheDocument();
    expect(screen.getByText('$0.15 in / $0.60 out')).toBeInTheDocument();
    expect(screen.getByText('1,000 RPM / 4.0M TPM')).toBeInTheDocument();
    expect(screen.getByText('30 days')).toBeInTheDocument();
  });

  test('shows feature badges for structured output and streaming', () => {
    render(<ProviderCard provider={mockProvider} selectedProviderId={null} onSelect={jest.fn()} />);
    expect(screen.getByText('Structured Output')).toBeInTheDocument();
    expect(screen.getByText('Streaming')).toBeInTheDocument();
  });

  test('shows zero retention badge when available', () => {
    const providerWithZeroRetention = { ...mockProvider, zero_retention_available: true };
    render(
      <ProviderCard
        provider={providerWithZeroRetention}
        selectedProviderId={null}
        onSelect={jest.fn()}
      />
    );
    expect(screen.getByText('Zero Retention')).toBeInTheDocument();
  });

  test('applies selected styling when provider is selected', () => {
    const { container } = render(
      <ProviderCard
        provider={mockProvider}
        selectedProviderId="gemini-4-hydrogen"
        onSelect={jest.fn()}
      />
    );
    const card = container.firstChild as HTMLElement;
    expect(card).toHaveAttribute('class', expect.stringContaining('border-brand-500'));
    expect(card).toHaveAttribute('class', expect.stringContaining('bg-brand-50/50'));
  });

  test('calls onSelect when clicked and not disabled', () => {
    const onSelect = jest.fn();
    render(<ProviderCard provider={mockProvider} selectedProviderId={null} onSelect={onSelect} />);
    // Click the outer card div which has the onClick handler
    fireEvent.click(screen.getByText('Gemini 4 Hydrogen').closest('div[role="radio"]')!);
    expect(onSelect).toHaveBeenCalledWith('gemini-4-hydrogen');
  });

  test('does not call onSelect when disabled', () => {
    const onSelect = jest.fn();
    render(
      <ProviderCard
        provider={mockProvider}
        selectedProviderId={null}
        onSelect={onSelect}
        disabled
      />
    );
    fireEvent.click(screen.getByText('Gemini 4 Hydrogen').closest('div[role="radio"]')!);
    expect(onSelect).not.toHaveBeenCalled();
  });

  test('does not call onSelect when health is not healthy', () => {
    const onSelect = jest.fn();
    const unhealthyProvider = { ...mockProvider, health: 'unavailable' as const };
    render(
      <ProviderCard provider={unhealthyProvider} selectedProviderId={null} onSelect={onSelect} />
    );
    fireEvent.click(screen.getByText('Gemini 4 Hydrogen').closest('div[role="radio"]')!);
    expect(onSelect).not.toHaveBeenCalled();
  });

  test('handles keyboard selection (Enter/Space)', () => {
    const onSelect = jest.fn();
    render(<ProviderCard provider={mockProvider} selectedProviderId={null} onSelect={onSelect} />);
    const radio = screen.getByText('Gemini 4 Hydrogen').closest('div[role="radio"]')!;
    fireEvent.keyDown(radio, { key: 'Enter' });
    expect(onSelect).toHaveBeenCalledWith('gemini-4-hydrogen');
    onSelect.mockClear();
    fireEvent.keyDown(radio, { key: ' ' });
    expect(onSelect).toHaveBeenCalledWith('gemini-4-hydrogen');
  });

  test('applies opacity when cannot select (unhealthy or disabled)', () => {
    const { container, rerender } = render(
      <ProviderCard
        provider={mockProvider}
        selectedProviderId={null}
        onSelect={jest.fn()}
        disabled
      />
    );
    const card = container.firstChild as HTMLElement;
    expect(card).toHaveAttribute('class', expect.stringContaining('opacity-60'));
    expect(card).toHaveAttribute('class', expect.stringContaining('cursor-not-allowed'));

    rerender(
      <ProviderCard
        provider={{ ...mockProvider, health: 'unavailable' }}
        selectedProviderId={null}
        onSelect={jest.fn()}
      />
    );
    const card2 = container.firstChild as HTMLElement;
    expect(card2).toHaveAttribute('class', expect.stringContaining('opacity-60'));
    expect(card2).toHaveAttribute('class', expect.stringContaining('cursor-not-allowed'));
  });

  test('shows degraded health correctly', () => {
    const degradedProvider = { ...mockProvider, health: 'degraded' as const };
    render(
      <ProviderCard provider={degradedProvider} selectedProviderId={null} onSelect={jest.fn()} />
    );
    expect(screen.getByRole('status', { name: 'Provider health: Degraded' })).toBeInTheDocument();
  });
});
