// MON-001 tests for useMetrics hook

import { renderHook, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ReactNode } from 'react';
import { useMetrics } from '@/hooks/useMetrics';

import { api } from '@/lib/api';

jest.mock('@/lib/api', () => ({
  api: { get: jest.fn() },
}));

const mockGet = api.get as jest.Mock;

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

const mockMetricsResponse = {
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
  ],
};

describe('useMetrics', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('fetches and parses metrics successfully', async () => {
    mockGet.mockResolvedValue(mockMetricsResponse.raw);

    const { result } = renderHook(() => useMetrics(), {
      wrapper: createWrapper(),
    });

    await waitFor(() => expect(result.current.isSuccess).toBe(true));

    expect(mockGet).toHaveBeenCalledWith('/api/v1/monitoring/metrics');
    const data = result.current.data;
    expect(data).toBeDefined();
    expect(data!.raw).toBe(mockMetricsResponse.raw);
    expect(data!.families.length).toBeGreaterThan(0);
    expect(data!.families[0]!.name).toBe('clipyantra_http_requests_total');
    expect(result.current.isLoading).toBe(false);
    expect(result.current.error).toBeNull();
  });

  it('parses counter metrics', async () => {
    mockGet.mockResolvedValue(mockMetricsResponse.raw);

    const { result } = renderHook(() => useMetrics(), {
      wrapper: createWrapper(),
    });

    await waitFor(() => expect(result.current.isSuccess).toBe(true));

    const families = result.current.data?.families ?? [];
    expect(Array.isArray(families)).toBe(true);
    expect(families.length).toBeGreaterThan(0);

    const counter = families.find((f) => f.name === 'clipyantra_http_requests_total');
    expect(counter).toBeDefined();
    expect(counter?.type).toBe('counter');
    expect(counter?.samples[0]).toBeDefined();
    expect(counter!.samples[0]!.value).toBe(1234);
    expect(counter!.samples[0]!.labels.endpoint).toBe('/clips');
  });

  it('parses gauge metrics', async () => {
    mockGet.mockResolvedValue(
      '# HELP clipyantra_celery_queue_depth Queue depth\n# TYPE clipyantra_celery_queue_depth gauge\nclipyantra_celery_queue_depth{queue_name="default"} 42\n'
    );

    const { result } = renderHook(() => useMetrics(), {
      wrapper: createWrapper(),
    });

    await waitFor(() => expect(result.current.isSuccess).toBe(true));

    const gauge = result.current.data?.families.find(
      (f) => f.name === 'clipyantra_celery_queue_depth'
    );
    expect(gauge?.type).toBe('gauge');
    expect(gauge?.samples[0]).toBeDefined();
    expect(gauge!.samples[0]!.value).toBe(42);
  });

  it('returns error when fetch fails', async () => {
    mockGet.mockRejectedValue(new Error('Metrics unavailable'));

    const { result } = renderHook(() => useMetrics(), {
      wrapper: createWrapper(),
    });

    await waitFor(() => expect(result.current.isError).toBe(true));
  });

  it('returns loading state initially', () => {
    mockGet.mockReturnValue(new Promise(() => {}));

    const { result } = renderHook(() => useMetrics(), {
      wrapper: createWrapper(),
    });

    expect(result.current.isLoading).toBe(true);
    expect(result.current.data).toBeUndefined();
  });
});
