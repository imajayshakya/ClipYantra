// MON-001 tests for useHealth hook

import { renderHook, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ReactNode } from 'react';
import { useHealth } from '@/hooks/useHealth';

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

const mockHealthResponse = {
  status: 'healthy',
  service: 'ClipYantra',
  version: '1.0.0',
  components: {
    database: { status: 'healthy', detail: 'Connected' },
    redis: { status: 'healthy', detail: 'Connected' },
    celery: { status: 'healthy', detail: '3 workers' },
    ffmpeg: { status: 'healthy', detail: 'Available' },
    providers: { status: 'healthy', detail: 'All providers operational' },
  },
};

describe('useHealth', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('fetches health data successfully', async () => {
    mockGet.mockResolvedValue(mockHealthResponse);

    const { result } = renderHook(() => useHealth(), {
      wrapper: createWrapper(),
    });

    await waitFor(() => expect(result.current.isSuccess).toBe(true));

    expect(api.get).toHaveBeenCalledWith('/api/v1/monitoring/health');
    expect(result.current.data).toEqual(mockHealthResponse);
    expect(result.current.isLoading).toBe(false);
    expect(result.current.error).toBeNull();
  });

  it('returns error when fetch fails', async () => {
    mockGet.mockRejectedValue(new Error('Network error'));

    const { result } = renderHook(() => useHealth(), {
      wrapper: createWrapper(),
    });

    await waitFor(() => expect(result.current.isError).toBe(true));

    expect(result.current.error).toBeInstanceOf(Error);
    expect(result.current.isLoading).toBe(false);
  });

  it('returns loading state initially', () => {
    mockGet.mockReturnValue(new Promise(() => {}));

    const { result } = renderHook(() => useHealth(), {
      wrapper: createWrapper(),
    });

    expect(result.current.isLoading).toBe(true);
    expect(result.current.data).toBeUndefined();
  });

  it('handles non-OK response status', async () => {
    mockGet.mockRejectedValue(new Error('Server error'));

    const { result } = renderHook(() => useHealth(), {
      wrapper: createWrapper(),
    });

    await waitFor(() => expect(result.current.isError).toBe(true));
  });
});
