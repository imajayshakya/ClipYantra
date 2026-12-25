// AN-001 tests for AnalyticsDashboard component

import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { AnalyticsDashboard } from '@/components/analytics/dashboard';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ReactNode } from 'react';

// Mock the hooks
jest.mock('@/hooks/useAnalytics', () => ({
  useSnapshots: jest.fn(),
  useComparePerformance: jest.fn(),
}));

import { useSnapshots, useComparePerformance } from '@/hooks/useAnalytics';

const mockSnapshotList = {
  items: [
    {
      id: 'snapshot-1',
      workspace_id: 'workspace-1',
      post_id: null,
      candidate_id: null,
      source_id: null,
      platform: 'youtube',
      metric_type: 'views',
      metric_value: 1250.5,
      recorded_at: '2025-12-25T09:00:00Z',
      snapshot_date: '2025-12-25',
      created_at: '2025-12-25T09:00:00Z',
    },
    {
      id: 'snapshot-2',
      workspace_id: 'workspace-1',
      post_id: null,
      candidate_id: null,
      source_id: null,
      platform: 'instagram',
      metric_type: 'views',
      metric_value: 850.0,
      recorded_at: '2025-12-25T09:00:00Z',
      snapshot_date: '2025-12-25',
      created_at: '2025-12-25T09:00:00Z',
    },
  ],
  total: 2,
  page: 1,
  page_size: 100,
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

describe('AnalyticsDashboard', () => {
  let mockUseSnapshots: any;
  let mockUseComparePerformance: any;

  beforeEach(() => {
    mockUseSnapshots = {
      data: mockSnapshotList,
      isLoading: false,
    };
    mockUseComparePerformance = {
      mutateAsync: jest.fn().mockResolvedValue(undefined),
      isPending: false,
      error: null,
    };

    (useSnapshots as jest.Mock).mockReturnValue(mockUseSnapshots);
    (useComparePerformance as jest.Mock).mockReturnValue(mockUseComparePerformance);
  });

  afterEach(() => {
    jest.clearAllMocks();
  });

  it('renders analytics dashboard heading', () => {
    render(<AnalyticsDashboard />, { wrapper: createWrapper() });

    expect(screen.getByRole('heading', { name: 'Analytics Dashboard' })).toBeInTheDocument();
  });

  it('shows total snapshots count', () => {
    render(<AnalyticsDashboard />, { wrapper: createWrapper() });

    expect(screen.getByText('2')).toBeInTheDocument();
  });

  it('shows average metric value', () => {
    render(<AnalyticsDashboard />, { wrapper: createWrapper() });

    expect(screen.getByText(/1050\.3/)).toBeInTheDocument();
  });

  it('shows run comparison button', () => {
    render(<AnalyticsDashboard />, { wrapper: createWrapper() });

    expect(screen.getByRole('button', { name: /Run Comparison/i })).toBeInTheDocument();
  });

  it('calls compare performance when button clicked', async () => {
    render(<AnalyticsDashboard />, { wrapper: createWrapper() });

    const compareButton = screen.getByRole('button', { name: /Run Comparison/i });
    fireEvent.click(compareButton);

    await waitFor(() => {
      expect(mockUseComparePerformance.mutateAsync).toHaveBeenCalledWith({
        metric_type: 'views',
        dimension: 'platform',
      });
    });
  });

  it('shows loading state when snapshots loading', () => {
    mockUseSnapshots.isLoading = true;
    mockUseSnapshots.data = null;

    render(<AnalyticsDashboard />, { wrapper: createWrapper() });

    expect(screen.getByText(/No snapshot data available/i)).toBeInTheDocument();
  });

  it('shows comparison error when API fails', () => {
    mockUseComparePerformance.error = new Error('Comparison failed');

    render(<AnalyticsDashboard />, { wrapper: createWrapper() });

    expect(screen.getByText(/Comparison Failed/i)).toBeInTheDocument();
  });
});
