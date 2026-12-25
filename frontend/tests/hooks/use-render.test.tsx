import { renderHook, waitFor, act } from '@testing-library/react';
import { useRender } from '@/hooks/useRender';
import { api } from '@/lib/api';
import type { Render, RenderVariantDetail, RenderListResponse } from '@/types/render';

// Mock the API
jest.mock('@/lib/api', () => ({
  api: {
    get: jest.fn(),
    post: jest.fn(),
  },
  endpoints: {
    renders: {
      create: (draftId: string) => `/drafts/${draftId}/render`,
      get: (renderId: string) => `/drafts/renders/${renderId}`,
      variants: (renderId: string) => `/drafts/renders/${renderId}/variants`,
      listForDraft: (draftId: string) => `/drafts/${draftId}/renders`,
    },
  },
}));

const mockGet = api.get as jest.Mock;
const mockPost = api.post as jest.Mock;

const mockRender: Render = {
  id: 'render-1',
  draft_id: 'draft-1',
  version: 1,
  status: 'queued',
  variant: '9:16',
  file_path: null,
  storage_key: null,
  file_size_bytes: null,
  duration_ms: null,
  validation_passed: false,
  qa_details: {},
  ffmpeg_command: null,
  error_message: null,
  created_at: new Date().toISOString(),
  updated_at: new Date().toISOString(),
  variants: [],
};

const mockReadyRender: Render = {
  ...mockRender,
  status: 'ready',
};

const mockVariants: RenderVariantDetail[] = [
  {
    variant: '9:16',
    width: 1080,
    height: 1920,
    aspect_ratio: '9:16',
    validation_passed: true,
    qa_details: {},
    validation_checks: [
      { name: 'Codec', passed: true, expected: 'H.264', actual: 'H.264', message: 'OK' },
    ],
    file_path: '/renders/variant-1.mp4',
    file_size_bytes: 5242880,
    duration_ms: 30000,
  },
];

const mockFailedVariant: RenderVariantDetail = {
  variant: '1:1',
  width: 1080,
  height: 1920,
  aspect_ratio: '1:1',
  validation_passed: false,
  qa_details: {},
  validation_checks: [],
  file_path: '/renders/variant-2.mp4',
  file_size_bytes: 5242880,
  duration_ms: 30000,
};

describe('useRender', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  afterEach(() => {
    jest.useRealTimers();
  });

  describe('fetchRenders', () => {
    it('fetches renders for a draft', async () => {
      const response: RenderListResponse = { renders: [mockRender], total: 1 };
      mockGet.mockResolvedValue(response);

      const { result } = renderHook(() => useRender('draft-1'), {});

      await act(async () => {
        await result.current.fetchRenders();
      });

      expect(mockGet).toHaveBeenCalledWith('/drafts/draft-1/renders');
    });
  });

  describe('createRender', () => {
    it('creates a render and starts polling', async () => {
      mockPost.mockResolvedValue(mockRender);
      mockGet.mockResolvedValue(mockRender);

      const { result } = renderHook(() => useRender('draft-1'), {});

      await act(async () => {
        await result.current.createRender('9:16');
      });

      expect(mockPost).toHaveBeenCalledWith('/drafts/draft-1/render', {
        variant: '9:16',
        output_dir: null,
      });
      expect(result.current.render).toEqual(mockRender);
    });
  });

  describe('polling', () => {
    it('polls until render reaches ready state', async () => {
      mockGet.mockImplementation((url: string) => {
        if (url.includes('/variants')) {
          return Promise.resolve(mockVariants);
        }
        return Promise.resolve(mockReadyRender);
      });

      const { result } = renderHook(() => useRender('draft-1'), {});

      await act(async () => {
        await result.current.startPolling('render-1');
      });

      await waitFor(() => {
        expect(result.current.status).toBe('ready');
      });
      expect(result.current.variants).toHaveLength(1);
    });

    it('stops polling on failed state with 404', async () => {
      mockGet.mockRejectedValue({
        response: { status: 404, data: { message: 'Render not found' } },
      });

      const { result } = renderHook(() => useRender('draft-1'), {});

      await act(async () => {
        await result.current.startPolling('render-1');
      });

      await waitFor(() => {
        expect(result.current.error).toBe('Render not found');
      });
    });

    it('clears polling on unmount', () => {
      const { unmount } = renderHook(() => useRender('draft-1'), {});

      act(() => {
        unmount();
      });

      expect(mockGet).not.toHaveBeenCalled();
    });
  });

  describe('terminal state detection', () => {
    it('detects all variants validated', async () => {
      mockGet.mockImplementation((url: string) => {
        if (url.includes('/variants')) {
          return Promise.resolve(mockVariants);
        }
        return Promise.resolve(mockReadyRender);
      });

      const { result } = renderHook(() => useRender('draft-1'), {});

      await act(async () => {
        await result.current.startPolling('render-1');
      });

      await waitFor(() => {
        expect(result.current.allVariantsValidated).toBe(true);
      });
    });

    it('detects any variant failed', async () => {
      mockGet.mockImplementation((url: string) => {
        if (url.includes('/variants')) {
          return Promise.resolve([mockVariants[0], mockFailedVariant]);
        }
        return Promise.resolve(mockReadyRender);
      });

      const { result } = renderHook(() => useRender('draft-1'), {});

      await act(async () => {
        await result.current.startPolling('render-1');
      });

      await waitFor(() => {
        expect(result.current.anyVariantFailed).toBe(true);
      });
    });
  });
});
