// AN-001 tests for useAnalytics hook

import { renderHook, act, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ReactNode } from 'react';
import { api } from '@/lib/api';
import {
  useSnapshots,
  useCreateSnapshot,
  useComparePerformance,
  useRecommendations,
  useGenerateRecommendations,
} from '@/hooks/useAnalytics';

// Mock the api module
jest.mock('@/lib/api', () => ({
  api: {
    get: jest.fn(),
    post: jest.fn(),
  },
}));

const mockGet = api.get as jest.Mock;
const mockPost = api.post as jest.Mock;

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

describe('useAnalytics', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  describe('useSnapshots', () => {
    it('fetches snapshots list', async () => {
      mockGet.mockResolvedValue(mockSnapshotList);

      const { result } = renderHook(() => useSnapshots({ page_size: 50 }), {
        wrapper: createWrapper(),
      });

      expect(result.current.isLoading).toBe(true);

      await waitFor(() => {
        expect(result.current.data).toEqual(mockSnapshotList);
      });

      expect(mockGet).toHaveBeenCalledWith(expect.stringContaining('/api/v1/analytics/snapshots'));
    });

    it('passes query parameters to API', async () => {
      mockGet.mockResolvedValue(mockSnapshotList);

      renderHook(
        () =>
          useSnapshots({
            page: 2,
            page_size: 25,
            platform: 'youtube',
            metric_type: 'views',
          }),
        { wrapper: createWrapper() }
      );

      await waitFor(() => {
        expect(mockGet).toHaveBeenCalledWith(
          expect.stringContaining('page=2&page_size=25&platform=youtube&metric_type=views')
        );
      });
    });
  });

  describe('useCreateSnapshot', () => {
    it('creates a snapshot via POST', async () => {
      mockPost.mockResolvedValue(mockSnapshotList.items[0]);

      const { result } = renderHook(() => useCreateSnapshot(), {
        wrapper: createWrapper(),
      });

      await act(async () => {
        await result.current.mutateAsync({
          platform: 'youtube',
          metric_type: 'views',
          metric_value: 500,
          recorded_at: '2025-12-25T09:00:00Z',
        });
      });

      expect(mockPost).toHaveBeenCalledWith(
        '/api/v1/analytics/snapshots',
        expect.objectContaining({
          platform: 'youtube',
          metric_type: 'views',
          metric_value: 500,
        })
      );
    });
  });

  describe('useComparePerformance', () => {
    it('calls compare performance API via GET', async () => {
      mockGet.mockResolvedValue({
        metric_type: 'views',
        dimension: 'platform',
        breakdown: [],
      });

      const { result } = renderHook(() => useComparePerformance(), {
        wrapper: createWrapper(),
      });

      await act(async () => {
        await result.current.mutateAsync({
          metric_type: 'views',
          dimension: 'platform',
        });
      });

      expect(mockGet).toHaveBeenCalledWith(expect.stringContaining('/api/v1/analytics/compare'));
    });
  });

  describe('useRecommendations', () => {
    it('fetches recommendations list', async () => {
      mockGet.mockResolvedValue({
        items: [],
        total: 0,
        page: 1,
        page_size: 50,
        total_pages: 0,
        has_next: false,
        has_prev: false,
      });

      const { result } = renderHook(() => useRecommendations(), {
        wrapper: createWrapper(),
      });

      await waitFor(() => {
        expect(result.current.isLoading).toBe(false);
      });

      expect(mockGet).toHaveBeenCalledWith(
        expect.stringContaining('/api/v1/analytics/recommendations')
      );
    });
  });

  describe('useGenerateRecommendations', () => {
    it('generates recommendations via POST', async () => {
      mockPost.mockResolvedValue({
        generated_count: 1,
        category: 'hook_style',
        metric_type: 'views',
        signal_disclaimer: 'Probabilistic signal',
      });

      const { result } = renderHook(() => useGenerateRecommendations(), {
        wrapper: createWrapper(),
      });

      await act(async () => {
        await result.current.mutateAsync({
          category: 'hook_style',
        });
      });

      expect(mockPost).toHaveBeenCalledWith(
        '/api/v1/analytics/recommendations/generate',
        expect.objectContaining({
          category: 'hook_style',
        })
      );
    });
  });
});
