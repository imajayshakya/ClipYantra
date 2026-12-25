import { render, screen, waitFor, act } from '@testing-library/react';
import { AIProvidersTab } from '@/app/(dashboard)/settings/components/AIProvidersTab';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ReactNode } from 'react';

// Mock the hooks
jest.mock('@/lib/hooks/useProviders', () => ({
  useProvidersWithMeta: jest.fn(),
  useUpdateUserPreferences: jest.fn(),
}));

import { useProvidersWithMeta, useUpdateUserPreferences } from '@/lib/hooks/useProviders';

const mockProviders = [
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
    source: 'google_ai_studio' as const,
    health: 'healthy' as const,
    isDefault: false,
  },
  {
    provider_name: 'GPT-4o-mini',
    model_id: 'gpt-4o-mini',
    supported_modalities: ['text'],
    supported_languages: ['en'],
    max_context_tokens: 128000,
    supports_structured_output: true,
    supports_streaming: true,
    cost_per_1m_input_usd: 0.15,
    cost_per_1m_output_usd: 0.6,
    rate_limit_rpm: 500,
    rate_limit_tpm: 2000000,
    data_retention: '30 days',
    zero_retention_available: false,
    source: 'openai_direct' as const,
    health: 'healthy' as const,
    isDefault: true,
  },
];

const createWrapper = () => {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return ({ children }: { children: ReactNode }) => (
    <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
  );
};

describe('AIProvidersTab', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  test('renders loading state initially', () => {
    (useProvidersWithMeta as jest.Mock).mockReturnValue({
      providers: [],
      isLoading: true,
      error: null,
      defaultProviderId: null,
    });
    (useUpdateUserPreferences as jest.Mock).mockReturnValue({
      mutateAsync: jest.fn(),
    });

    render(<AIProvidersTab />, { wrapper: createWrapper() });
    expect(screen.getByText('Loading providers...')).toBeInTheDocument();
    expect(screen.getByRole('status', { name: /loading providers/i })).toBeInTheDocument();
  });

  test('renders error state with retry button', () => {
    (useProvidersWithMeta as jest.Mock).mockReturnValue({
      providers: [],
      isLoading: false,
      error: new Error('Failed to fetch'),
      defaultProviderId: null,
    });
    (useUpdateUserPreferences as jest.Mock).mockReturnValue({
      mutateAsync: jest.fn(),
    });

    render(<AIProvidersTab />, { wrapper: createWrapper() });
    expect(screen.getByText('Failed to load providers')).toBeInTheDocument();
    expect(screen.getByText('Failed to fetch')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /retry/i })).toBeInTheDocument();
  });

  test('renders empty state when no providers', () => {
    (useProvidersWithMeta as jest.Mock).mockReturnValue({
      providers: [],
      isLoading: false,
      error: null,
      defaultProviderId: null,
    });
    (useUpdateUserPreferences as jest.Mock).mockReturnValue({
      mutateAsync: jest.fn(),
    });

    render(<AIProvidersTab />, { wrapper: createWrapper() });
    expect(screen.getByText('No providers available')).toBeInTheDocument();
    expect(screen.getByText(/no ai evaluation providers are configured/i)).toBeInTheDocument();
  });

  test('renders provider groups with providers', () => {
    (useProvidersWithMeta as jest.Mock).mockReturnValue({
      providers: mockProviders,
      isLoading: false,
      error: null,
      defaultProviderId: 'gpt-4o-mini',
    });
    (useUpdateUserPreferences as jest.Mock).mockReturnValue({
      mutateAsync: jest.fn().mockResolvedValue(undefined),
    });

    render(<AIProvidersTab />, { wrapper: createWrapper() });

    expect(screen.getByText('AI Providers')).toBeInTheDocument();
    // Use getAllByText since "Google AI Studio" appears in group heading and badge
    expect(screen.getAllByText('Google AI Studio')).toHaveLength(2);
    // "OpenAI" appears in group heading and SourceBadge
    expect(screen.getAllByText('OpenAI')).toHaveLength(2);
    expect(screen.getByText('Gemini 4 Hydrogen')).toBeInTheDocument();
    expect(screen.getByText('GPT-4o-mini')).toBeInTheDocument();
  });

  test('shows health legend', () => {
    (useProvidersWithMeta as jest.Mock).mockReturnValue({
      providers: mockProviders,
      isLoading: false,
      error: null,
      defaultProviderId: 'gpt-4o-mini',
    });
    (useUpdateUserPreferences as jest.Mock).mockReturnValue({
      mutateAsync: jest.fn().mockResolvedValue(undefined),
    });

    render(<AIProvidersTab />, { wrapper: createWrapper() });

    expect(screen.getByText('Health Status')).toBeInTheDocument();
    // ProviderLegend renders each status with HealthIndicator + label, so 2 per status
    // mockProviders has 2 providers both with health='healthy'
    // Healthy: legend (HealthIndicator 1 + label 1) + 2 provider cards = 4
    // Degraded: legend (HealthIndicator 1 + label 1) = 2
    // Unavailable: legend (HealthIndicator 1 + label 1) = 2
    expect(screen.getAllByText('Healthy')).toHaveLength(4);
    expect(screen.getAllByText('Degraded')).toHaveLength(2);
    expect(screen.getAllByText('Unavailable')).toHaveLength(2);
  });

  test('shows saving indicator when updating preferences', async () => {
    let resolveUpdate: (value: unknown) => void;
    const updatePromise = new Promise((resolve) => {
      resolveUpdate = resolve;
    });

    (useProvidersWithMeta as jest.Mock).mockReturnValue({
      providers: mockProviders,
      isLoading: false,
      error: null,
      defaultProviderId: 'gpt-4o-mini',
    });
    (useUpdateUserPreferences as jest.Mock).mockReturnValue({
      mutateAsync: jest.fn().mockReturnValue(updatePromise),
    });

    render(<AIProvidersTab />, { wrapper: createWrapper() });

    // Click on the first provider card (which is not selected)
    const firstCard = screen.getByRole('radio', { name: /gemini-4-hydrogen/i });
    act(() => {
      firstCard.click();
    });

    await waitFor(
      () => {
        expect(screen.getByText('Saving default provider...')).toBeInTheDocument();
      },
      { timeout: 10000 }
    );

    act(() => {
      resolveUpdate!(undefined);
    });

    await waitFor(
      () => {
        expect(screen.queryByText('Saving default provider...')).not.toBeInTheDocument();
      },
      { timeout: 10000 }
    );
  }, 15000);
});
