// TRN-002 tests for useTranscriptionFallback hook

import { renderHook, act, waitFor } from '@testing-library/react';
import {
  useFallbackPolicy,
  useUpdateFallbackPolicy,
  useFallbackHistory,
  fallbackKeys,
} from '@/hooks/useTranscriptionFallback';
import { api } from '@/lib/api';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ReactNode } from 'react';

// Mock the api module
jest.mock('@/lib/api', () => ({
  api: {
    get: jest.fn(),
    patch: jest.fn(),
  },
  endpoints: {
    transcripts: {
      get: (id: string) => `/transcripts/${id}`,
      update: (id: string) => `/transcripts/${id}`,
      fallbackPolicy: (mediaAssetId: string) =>
        `/media-assets/${mediaAssetId}/transcription-fallback-policy`,
      fallbackHistory: (transcriptId: string) => `/transcripts/${transcriptId}/fallback-history`,
    },
  },
}));

const mockGet = api.get as jest.Mock;
const mockPatch = api.patch as jest.Mock;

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

const defaultPolicy = {
  id: 'policy-1',
  workspace_id: 'workspace-1',
  enabled: true,
  provider_chain: ['whisperx', 'deepgram'],
  max_attempts: 3,
  retry_delay_ms: 1000,
  created_at: '2025-01-01T00:00:00Z',
  updated_at: '2025-01-01T00:00:00Z',
};

const defaultHistory = {
  items: [
    {
      id: 'h1',
      transcript_id: 'transcript-1',
      attempt_index: 0,
      provider: 'whisperx',
      error_code: 'PROVIDER_ERROR',
      timestamp: '2025-01-01T00:00:00Z',
      outcome: 'failed',
      error_message: 'timeout',
    },
    {
      id: 'h2',
      transcript_id: 'transcript-1',
      attempt_index: 1,
      provider: 'deepgram',
      error_code: null,
      timestamp: '2025-01-01T00:00:05Z',
      outcome: 'succeeded',
      error_message: null,
    },
  ],
  total: 2,
  page: 1,
  page_size: 2,
  total_pages: 1,
  has_next: false,
  has_prev: false,
};

describe('useTranscriptionFallback', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  describe('useFallbackPolicy', () => {
    it('fetches fallback policy for a media asset', async () => {
      mockGet.mockResolvedValue(defaultPolicy);

      const { result } = renderHook(() => useFallbackPolicy('media-1'), {
        wrapper: createWrapper(),
      });

      await waitFor(() => expect(result.current.isSuccess).toBe(true));

      expect(mockGet).toHaveBeenCalledWith('/media-assets/media-1/transcription-fallback-policy');
      expect(result.current.data).toEqual(defaultPolicy);
    });

    it('does not fetch when mediaAssetId is null', () => {
      const { result } = renderHook(() => useFallbackPolicy(null), {
        wrapper: createWrapper(),
      });

      expect(result.current.isLoading).toBe(false);
      expect(result.current.data).toBeUndefined();
      expect(mockGet).not.toHaveBeenCalled();
    });

    it('returns loading state while fetching', () => {
      mockGet.mockReturnValue(new Promise(() => {}));

      const { result } = renderHook(() => useFallbackPolicy('media-1'), {
        wrapper: createWrapper(),
      });

      expect(result.current.isLoading).toBe(true);
    });
  });

  describe('useUpdateFallbackPolicy', () => {
    it('updates fallback policy via PATCH', async () => {
      mockPatch.mockResolvedValue(defaultPolicy);

      const { result } = renderHook(() => useUpdateFallbackPolicy(), {
        wrapper: createWrapper(),
      });

      await act(async () => {
        await result.current.mutateAsync({
          mediaAssetId: 'media-1',
          data: {
            enabled: true,
            provider_chain: ['whisperx', 'deepgram'],
            max_attempts: 3,
            retry_delay_ms: 1000,
          },
        });
      });

      expect(mockPatch).toHaveBeenCalledWith(
        '/media-assets/media-1/transcription-fallback-policy',
        {
          enabled: true,
          provider_chain: ['whisperx', 'deepgram'],
          max_attempts: 3,
          retry_delay_ms: 1000,
        }
      );
    });
  });

  describe('useFallbackHistory', () => {
    it('fetches fallback history for a transcript', async () => {
      mockGet.mockResolvedValue(defaultHistory);

      const { result } = renderHook(() => useFallbackHistory('transcript-1'), {
        wrapper: createWrapper(),
      });

      await waitFor(() => expect(result.current.isSuccess).toBe(true));

      expect(mockGet).toHaveBeenCalledWith('/transcripts/transcript-1/fallback-history');
      expect(result.current.data).toEqual(defaultHistory);
      expect(result.current.data?.items).toHaveLength(2);
    });

    it('does not fetch when transcriptId is null', () => {
      const { result } = renderHook(() => useFallbackHistory(null), {
        wrapper: createWrapper(),
      });

      expect(result.current.isLoading).toBe(false);
      expect(result.current.data).toBeUndefined();
      expect(mockGet).not.toHaveBeenCalled();
    });
  });

  describe('fallbackKeys', () => {
    it('generates correct query keys', () => {
      expect(fallbackKeys.policy('media-1')).toEqual([
        'transcription-fallback',
        'policy',
        'media-1',
      ]);
      expect(fallbackKeys.history('transcript-1')).toEqual([
        'transcription-fallback',
        'history',
        'transcript-1',
      ]);
    });
  });
});
