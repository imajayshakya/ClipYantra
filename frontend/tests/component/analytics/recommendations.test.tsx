// AN-001 tests for AnalyticsRecommendations component

import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { AnalyticsRecommendations } from '@/components/analytics/recommendations';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ReactNode } from 'react';

// Mock the hooks
jest.mock('@/hooks/useAnalytics', () => ({
  useRecommendations: jest.fn(),
  useGenerateRecommendations: jest.fn(),
}));

import { useRecommendations, useGenerateRecommendations } from '@/hooks/useAnalytics';

const mockRecommendationsList = {
  items: [
    {
      id: 'rec-1',
      workspace_id: 'workspace-1',
      category: 'hook_style',
      hook_style: 'question',
      duration_bucket: 'short',
      format: 'vertical',
      provider: 'youtube',
      avg_views: 1250.5,
      avg_engagement: 45.2,
      confidence_score: 0.85,
      sample_count: 10,
      generated_at: '2025-12-25T09:00:00Z',
      valid_until: '2025-12-26T09:00:00Z',
    },
  ],
  total: 1,
  page: 1,
  page_size: 50,
  total_pages: 1,
  has_next: false,
  has_prev: false,
};

const createWrapper = () => {
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: { retry: false },
      mutations: { retry: false },
    },
  });

  function Wrapper({ children }: { children: ReactNode }) {
    return <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>;
  }
  return Wrapper;
};

describe('AnalyticsRecommendations', () => {
  let mockUseRecommendations: any;
  let mockUseGenerateRecommendations: any;

  beforeEach(() => {
    mockUseRecommendations = {
      data: mockRecommendationsList,
      isLoading: false,
      error: null,
    };
    mockUseGenerateRecommendations = {
      mutateAsync: jest.fn().mockResolvedValue(undefined),
      isPending: false,
    };

    (useRecommendations as jest.Mock).mockReturnValue(mockUseRecommendations);
    (useGenerateRecommendations as jest.Mock).mockReturnValue(mockUseGenerateRecommendations);
  });

  afterEach(() => {
    jest.clearAllMocks();
  });

  it('renders historical recommendations heading', () => {
    render(<AnalyticsRecommendations />, { wrapper: createWrapper() });

    expect(screen.getByRole('heading', { name: 'Historical Recommendations' })).toBeInTheDocument();
  });

  it('shows probabilistic signals disclaimer', () => {
    render(<AnalyticsRecommendations />, { wrapper: createWrapper() });

    expect(screen.getByText(/probabilistic signals/i)).toBeInTheDocument();
  });

  it('shows recommendation table rows', () => {
    render(<AnalyticsRecommendations />, { wrapper: createWrapper() });

    expect(screen.getByText('hook_style')).toBeInTheDocument();
    expect(screen.getByText('question')).toBeInTheDocument();
    expect(screen.getByText(/85%/)).toBeInTheDocument();
    expect(screen.getByText('10')).toBeInTheDocument();
  });

  it('shows empty state when no recommendations', () => {
    mockUseRecommendations.data = {
      items: [],
      total: 0,
      page: 1,
      page_size: 50,
      total_pages: 0,
      has_next: false,
      has_prev: false,
    };

    render(<AnalyticsRecommendations />, { wrapper: createWrapper() });

    expect(screen.getByText(/No recommendations generated yet/i)).toBeInTheDocument();
  });

  it('shows loading state', () => {
    mockUseRecommendations.isLoading = true;
    mockUseRecommendations.data = null;

    render(<AnalyticsRecommendations />, { wrapper: createWrapper() });

    expect(screen.getByRole('button', { name: /Generate Recommendations/i })).toBeInTheDocument();
  });

  it('opens generate dialog when Generate Recommendations clicked', () => {
    render(<AnalyticsRecommendations />, { wrapper: createWrapper() });

    const generateButton = screen.getByRole('button', { name: /Generate Recommendations/i });
    fireEvent.click(generateButton);

    expect(screen.getByLabelText(/Category/i)).toBeInTheDocument();
  });

  it('generates recommendations with selected category', async () => {
    render(<AnalyticsRecommendations />, { wrapper: createWrapper() });

    const generateButton = screen.getByRole('button', { name: /Generate Recommendations/i });
    fireEvent.click(generateButton);

    const categorySelect = screen.getByLabelText(/Category/i)! as HTMLSelectElement;
    fireEvent.change(categorySelect, { target: { value: 'hook_style' } });

    const submitButtons = screen.getAllByRole('button', { name: /Generate/i });
    fireEvent.click(submitButtons[1]!);

    await waitFor(() => {
      expect(mockUseGenerateRecommendations.mutateAsync).toHaveBeenCalledWith({
        category: 'hook_style',
      });
    });
  });

  it('shows error when API fails to load', () => {
    mockUseRecommendations.error = new Error('Failed to load recommendations');
    mockUseRecommendations.isLoading = false;
    mockUseRecommendations.data = null;

    render(<AnalyticsRecommendations />, { wrapper: createWrapper() });

    expect(screen.getByText(/Load Failed/i)).toBeInTheDocument();
  });
});
