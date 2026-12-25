// AN-001 tests for AnalyticsSnapshots component

import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { AnalyticsSnapshots } from '@/components/analytics/snapshots';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ReactNode } from 'react';

// Mock the hooks
jest.mock('@/hooks/useAnalytics', () => ({
  useSnapshots: jest.fn(),
  useCreateSnapshot: jest.fn(),
}));

import { useSnapshots, useCreateSnapshot } from '@/hooks/useAnalytics';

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

describe('AnalyticsSnapshots', () => {
  let mockUseSnapshots: any;
  let mockUseCreateSnapshot: any;

  beforeEach(() => {
    mockUseSnapshots = {
      data: mockSnapshotList,
      isLoading: false,
      error: null,
    };
    mockUseCreateSnapshot = {
      mutateAsync: jest.fn().mockResolvedValue(mockSnapshotList.items[0]),
      isPending: false,
    };

    (useSnapshots as jest.Mock).mockReturnValue(mockUseSnapshots);
    (useCreateSnapshot as jest.Mock).mockReturnValue(mockUseCreateSnapshot);
  });

  afterEach(() => {
    jest.clearAllMocks();
  });

  it('renders analytics snapshots heading', () => {
    render(<AnalyticsSnapshots />, { wrapper: createWrapper() });

    expect(screen.getByRole('heading', { name: 'Analytics Snapshots' })).toBeInTheDocument();
  });

  it('shows snapshot table rows', () => {
    render(<AnalyticsSnapshots />, { wrapper: createWrapper() });

    expect(screen.getByText('youtube')).toBeInTheDocument();
    expect(screen.getByText('views')).toBeInTheDocument();
    expect(screen.getByText(/1250\.5/)).toBeInTheDocument();
  });

  it('shows empty state when no snapshots', () => {
    mockUseSnapshots.data = {
      items: [],
      total: 0,
      page: 1,
      page_size: 50,
      total_pages: 0,
      has_next: false,
      has_prev: false,
    };

    render(<AnalyticsSnapshots />, { wrapper: createWrapper() });

    expect(screen.getByText(/No snapshots recorded yet/i)).toBeInTheDocument();
  });

  it('shows loading state', () => {
    mockUseSnapshots.isLoading = true;
    mockUseSnapshots.data = null;

    render(<AnalyticsSnapshots />, { wrapper: createWrapper() });

    expect(screen.getByText(/Record Snapshot/i)).toBeInTheDocument();
  });

  it('opens create snapshot dialog when Record Snapshot clicked', () => {
    render(<AnalyticsSnapshots />, { wrapper: createWrapper() });

    const recordButton = screen.getByRole('button', { name: /Record Snapshot/i });
    fireEvent.click(recordButton);

    expect(screen.getByLabelText(/Platform/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/Metric Type/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/Metric Value/i)).toBeInTheDocument();
  });

  it('creates a snapshot with valid data', async () => {
    render(<AnalyticsSnapshots />, { wrapper: createWrapper() });

    const recordButton = screen.getByRole('button', { name: /Record Snapshot/i });
    fireEvent.click(recordButton);

    const metricInput = screen.getByLabelText(/Metric Value/i)! as HTMLInputElement;
    fireEvent.change(metricInput, { target: { value: '500' } });

    const submitButtons = screen.getAllByRole('button', { name: /Record Snapshot/i });
    fireEvent.click(submitButtons[1]!);

    await waitFor(() => {
      expect(mockUseCreateSnapshot.mutateAsync).toHaveBeenCalledWith({
        platform: 'youtube',
        metric_type: 'views',
        metric_value: 500,
        recorded_at: expect.any(String),
      });
    });
  });

  it('shows error when API fails to load', () => {
    mockUseSnapshots.error = new Error('Failed to load snapshots');
    mockUseSnapshots.isLoading = false;
    mockUseSnapshots.data = null;

    render(<AnalyticsSnapshots />, { wrapper: createWrapper() });

    expect(screen.getByText(/Load Failed/i)).toBeInTheDocument();
  });
});
