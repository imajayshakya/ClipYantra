// AN-001 tests for AnalyticsComparison component

import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { AnalyticsComparison } from '@/components/analytics/comparison';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ReactNode } from 'react';

// Mock the hooks
jest.mock('@/hooks/useAnalytics', () => ({
  useComparePerformance: jest.fn(),
}));

import { useComparePerformance } from '@/hooks/useAnalytics';

const mockComparisonResponse = {
  metric_type: 'views',
  dimension: 'platform',
  recorded_from: null,
  recorded_to: null,
  breakdown: [
    {
      dimension_value: 'youtube',
      sample_count: 10,
      avg_value: 1250.5,
      min_value: 800.0,
      max_value: 1800.0,
    },
    {
      dimension_value: 'instagram',
      sample_count: 8,
      avg_value: 850.0,
      min_value: 600.0,
      max_value: 1100.0,
    },
  ],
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

describe('AnalyticsComparison', () => {
  let mockUseComparePerformance: any;

  beforeEach(() => {
    mockUseComparePerformance = {
      mutateAsync: jest.fn().mockResolvedValue(mockComparisonResponse),
      data: mockComparisonResponse,
      isPending: false,
      error: null,
    };

    (useComparePerformance as jest.Mock).mockReturnValue(mockUseComparePerformance);
  });

  afterEach(() => {
    jest.clearAllMocks();
  });

  it('renders performance comparison heading', () => {
    render(<AnalyticsComparison />, { wrapper: createWrapper() });

    expect(screen.getByRole('heading', { name: 'Performance Comparison' })).toBeInTheDocument();
  });

  it('shows comparison controls', () => {
    render(<AnalyticsComparison />, { wrapper: createWrapper() });

    expect(screen.getByLabelText(/Metric Type/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/Dimension/i)).toBeInTheDocument();
  });

  it('shows run comparison button', () => {
    render(<AnalyticsComparison />, { wrapper: createWrapper() });

    expect(screen.getByRole('button', { name: /Run Comparison/i })).toBeInTheDocument();
  });

  it('calls compare performance when button clicked', async () => {
    render(<AnalyticsComparison />, { wrapper: createWrapper() });

    const compareButton = screen.getByRole('button', { name: /Run Comparison/i });
    fireEvent.click(compareButton);

    await waitFor(() => {
      expect(mockUseComparePerformance.mutateAsync).toHaveBeenCalledWith({
        metric_type: 'views',
        dimension: 'platform',
        recorded_from: undefined,
        recorded_to: undefined,
      });
    });
  });

  it('shows comparison results breakdown', () => {
    render(<AnalyticsComparison />, { wrapper: createWrapper() });

    expect(screen.getByText('youtube')).toBeInTheDocument();
    expect(screen.getByText('instagram')).toBeInTheDocument();
    expect(screen.getByText(/1250\.5/)).toBeInTheDocument();
  });

  it('shows empty state when no data', () => {
    mockUseComparePerformance.data = undefined;
    mockUseComparePerformance.isPending = false;

    render(<AnalyticsComparison />, { wrapper: createWrapper() });

    expect(screen.getByText(/No comparison data available/i)).toBeInTheDocument();
  });

  it('shows loading state', () => {
    mockUseComparePerformance.isPending = true;
    mockUseComparePerformance.data = undefined;

    render(<AnalyticsComparison />, { wrapper: createWrapper() });

    expect(screen.getByRole('button', { name: /Comparing\.\.\./i })).toBeInTheDocument();
  });

  it('shows error when comparison fails', () => {
    mockUseComparePerformance.error = new Error('Comparison failed');
    mockUseComparePerformance.isPending = false;
    mockUseComparePerformance.data = undefined;

    render(<AnalyticsComparison />, { wrapper: createWrapper() });

    expect(screen.getByText(/Comparison Failed/i)).toBeInTheDocument();
  });
});
