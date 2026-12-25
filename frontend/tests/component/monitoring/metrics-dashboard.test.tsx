// MON-001 tests for MetricsDashboard component

import React from 'react';
import { render, screen } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ReactNode } from 'react';
import { MetricsDashboard } from '@/components/monitoring/metrics-dashboard';
import { useMetrics } from '@/hooks/useMetrics';

jest.mock('@/hooks/useMetrics', () => ({ useMetrics: jest.fn() }));

const mockUseMetrics = useMetrics as jest.Mock;

const mockMetricsData = {
  raw: '# HELP clipyantra_http_requests_total Total HTTP requests\n# TYPE clipyantra_http_requests_total counter\nclipyantra_http_requests_total{endpoint="/clips"} 1234\n',
  families: [
    {
      name: 'clipyantra_http_requests_total',
      type: 'counter',
      help: 'Total HTTP requests',
      samples: [
        { metric: 'clipyantra_http_requests_total', labels: { endpoint: '/clips' }, value: 1234 },
      ],
    },
    {
      name: 'clipyantra_celery_queue_depth',
      type: 'gauge',
      help: 'Celery queue depth',
      samples: [
        { metric: 'clipyantra_celery_queue_depth', labels: { queue_name: 'default' }, value: 42 },
      ],
    },
    {
      name: 'clipyantra_storage_usage_bytes',
      type: 'gauge',
      help: 'Storage usage',
      samples: [
        {
          metric: 'clipyantra_storage_usage_bytes',
          labels: { storage_type: 'primary' },
          value: 50 * 1024 * 1024 * 1024,
        },
      ],
    },
    {
      name: 'clipyantra_db_pool_connections',
      type: 'gauge',
      help: 'DB pool connections',
      samples: [{ metric: 'clipyantra_db_pool_connections', labels: { state: 'used' }, value: 15 }],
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

describe('MetricsDashboard', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('renders key metric cards', async () => {
    mockUseMetrics.mockReturnValue({
      data: mockMetricsData,
      isLoading: false,
      error: null,
    });

    render(<MetricsDashboard />, { wrapper: createWrapper() });

    expect(screen.getByText('Metrics Overview')).toBeInTheDocument();
    expect(screen.getByText('HTTP Requests')).toBeInTheDocument();
    expect(screen.getByText('1,234')).toBeInTheDocument();
    expect(screen.getByText('Queue Depth')).toBeInTheDocument();
    expect(screen.getByText('42')).toBeInTheDocument();
    expect(screen.getByText('Storage Usage')).toBeInTheDocument();
    expect(screen.getByText('DB Connections')).toBeInTheDocument();
    expect(screen.getByText('15')).toBeInTheDocument();
  });

  it('renders all metric families list', async () => {
    mockUseMetrics.mockReturnValue({
      data: mockMetricsData,
      isLoading: false,
      error: null,
    });

    render(<MetricsDashboard />, { wrapper: createWrapper() });

    expect(screen.getByText('All Metric Families')).toBeInTheDocument();
    expect(screen.getByText('clipyantra_http_requests_total')).toBeInTheDocument();
    expect(screen.getByText('clipyantra_celery_queue_depth')).toBeInTheDocument();
  });

  it('shows loading state', () => {
    mockUseMetrics.mockReturnValue({
      data: null,
      isLoading: true,
      error: null,
    });

    render(<MetricsDashboard />, { wrapper: createWrapper() });

    expect(screen.getByText('Metrics')).toBeInTheDocument();
  });

  it('shows error state', () => {
    mockUseMetrics.mockReturnValue({
      data: null,
      isLoading: false,
      error: new Error('Failed to fetch metrics'),
    });

    render(<MetricsDashboard />, { wrapper: createWrapper() });

    expect(screen.getByText(/Failed to load metrics/)).toBeInTheDocument();
  });

  it('shows empty state when no metrics', async () => {
    mockUseMetrics.mockReturnValue({
      data: { raw: '', families: [] },
      isLoading: false,
      error: null,
    });

    render(<MetricsDashboard />, { wrapper: createWrapper() });

    expect(screen.getByText('No metrics available')).toBeInTheDocument();
  });
});
