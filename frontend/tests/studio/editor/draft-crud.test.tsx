// Draft CRUD tests

import React from 'react';
import { renderHook, act, waitFor } from '@testing-library/react';
import { useDraft } from '@/hooks/useDraft';
import { api } from '@/lib/api';
import type { Draft, DraftVersion, TimelineTrack } from '@/types/draft';

// Mock the api module
jest.mock('@/lib/api', () => ({
  api: {
    get: jest.fn(),
    post: jest.fn(),
    put: jest.fn(),
    patch: jest.fn(),
    delete: jest.fn(),
  },
}));

const mockDraft: Draft = {
  id: 'draft-123',
  sourceVideoId: 'video-123',
  name: 'Test Draft',
  description: 'A test draft',
  status: 'draft',
  version: 1,
  metadata: { created_by: 'user-123', last_saved_at: '2024-01-01T00:00:00Z' },
  createdAt: '2024-01-01T00:00:00Z',
  updatedAt: '2024-01-01T00:00:00Z',
  duration: 60,
};

const mockDrafts: Draft[] = [
  mockDraft,
  {
    ...mockDraft,
    id: 'draft-456',
    name: 'Second Draft',
    version: 2,
  },
];

const mockVersion: DraftVersion = {
  id: 'version-123',
  draftId: 'draft-123',
  versionNumber: 1,
  tracksSnapshot: [],
  createdBy: 'user-123',
  createdAt: '2024-01-01T00:00:00Z',
};

const mockTracks: TimelineTrack[] = [
  {
    id: 'track-1',
    draftId: 'draft-123',
    name: 'Video Track 1',
    type: 'video',
    trackIndex: 0,
    isMuted: false,
    isLocked: false,
    clips: [],
    createdAt: '2024-01-01T00:00:00Z',
    updatedAt: '2024-01-01T00:00:00Z',
  },
];

// No need for createMockResponse - axios returns data directly
const mockResponse = <T,>(data: T): T => data;

// Helper to wait for initial draft fetch effect to complete
const waitForInitialFetch = async () => {
  await act(async () => {
    await new Promise(resolve => setTimeout(resolve, 0));
  });
};

describe('useDraft hook - Draft CRUD operations', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  describe('fetchDraft', () => {
    it('fetches a single draft by ID', async () => {
      (api.get as jest.Mock).mockResolvedValue({ draft: mockDraft });

      const { result } = renderHook(() => useDraft('draft-123'));
      
      // Wait for initial fetch from useEffect
      await waitForInitialFetch();
      
      const draft = await act(async () => result.current.fetchDraft('draft-123'));
      
      expect(api.get).toHaveBeenCalledWith('/api/v1/drafts/draft-123');
      expect(draft).toEqual(mockDraft);
    });

    it('throws error for 404 response', async () => {
      // Prevent initial fetch from useEffect by not providing draftId
      (api.get as jest.Mock).mockRejectedValue({ response: { status: 404 } });

      const { result } = renderHook(() => useDraft(null));
      
      let caughtError: unknown;
      await act(async () => {
        try {
          await result.current.fetchDraft('nonexistent');
        } catch (error) {
          caughtError = error;
        }
      });
      
      expect(caughtError).toEqual({ response: { status: 404 } });
    });

    it('throws error for other HTTP errors', async () => {
      (api.get as jest.Mock).mockRejectedValue({ response: { status: 500, data: { detail: 'Server error' } } });

      const { result } = renderHook(() => useDraft(null));
      
      let caughtError: unknown;
      await act(async () => {
        try {
          await result.current.fetchDraft('draft-123');
        } catch (error) {
          caughtError = error;
        }
      });
      
      expect(caughtError).toEqual({ response: { status: 500, data: { detail: 'Server error' } } });
    });
  });

  describe('createDraft', () => {
    it('creates a new draft', async () => {
      (api.post as jest.Mock).mockResolvedValue({ draft: mockDraft });

      const { result } = renderHook(() => useDraft(null));
      
      const draft = await act(async () => result.current.createDraft({
        sourceVideoId: 'video-123',
        name: 'New Draft',
        description: 'Description',
        profileId: 'profile-123',
      }));
      
      expect(api.post).toHaveBeenCalledWith('/api/v1/drafts', {
        sourceVideoId: 'video-123',
        name: 'New Draft',
        description: 'Description',
        profileId: 'profile-123',
      });
      expect(draft).toEqual(mockDraft);
    });

    it('throws error for validation failure', async () => {
      (api.post as jest.Mock).mockRejectedValue({ 
        response: { status: 422, data: { detail: [{ msg: 'Name is required' }] } } 
      });

      const { result } = renderHook(() => useDraft(null));
      
      let caughtError: unknown;
      await act(async () => {
        try {
          await result.current.createDraft({ sourceVideoId: 'video-123', name: '' });
        } catch (error) {
          caughtError = error;
        }
      });
      
      expect(caughtError).toEqual({ 
        response: { status: 422, data: { detail: [{ msg: 'Name is required' }] } } 
      });
    });
  });

  describe('updateDraft', () => {
    it('updates draft with optimistic locking', async () => {
      // Mock the initial fetch in useEffect
      (api.get as jest.Mock).mockResolvedValueOnce({ draft: mockDraft });
      // Mock the patch call - return only the data object as axios returns
      (api.patch as jest.Mock).mockResolvedValue({ 
        draft: { ...mockDraft, name: 'Updated Name', version: 2 } 
      });

      const { result } = renderHook(() => useDraft('draft-123'));
      
      // Wait for initial fetch
      await waitForInitialFetch();
      
      const draft = await act(async () => result.current.updateDraft({ name: 'Updated Name' }));
      
      expect(api.patch).toHaveBeenCalledWith(
        '/api/v1/drafts/draft-123',
        { name: 'Updated Name' },
        expect.objectContaining({
          headers: expect.objectContaining({
            'If-Match': '1',
          }),
        })
      );
      expect(draft?.name).toBe('Updated Name');
      expect(draft?.version).toBe(2);
    });

    it('throws error on version conflict (412)', async () => {
      (api.get as jest.Mock).mockResolvedValueOnce({ draft: mockDraft });
      (api.patch as jest.Mock).mockRejectedValue({ 
        response: { status: 412, data: { detail: 'Version conflict' } } 
      });

      const { result } = renderHook(() => useDraft('draft-123'));
      
      await waitForInitialFetch();
      
      let caughtError: unknown;
      await act(async () => {
        try {
          await result.current.updateDraft({ name: 'Updated' });
        } catch (error) {
          caughtError = error;
        }
      });
      
      expect(caughtError).toEqual({ 
        response: { status: 412, data: { detail: 'Version conflict' } } 
      });
    });

    it('only sends provided fields', async () => {
      (api.get as jest.Mock).mockResolvedValueOnce({ draft: mockDraft });
      (api.patch as jest.Mock).mockResolvedValue({ 
        draft: { ...mockDraft, description: 'New description' } 
      });

      const { result } = renderHook(() => useDraft('draft-123'));
      
      await waitForInitialFetch();
      
      await act(async () => result.current.updateDraft({ description: 'New description' }));
      
      expect(api.patch).toHaveBeenCalledWith(
        '/api/v1/drafts/draft-123',
        { description: 'New description' },
        expect.objectContaining({
          headers: expect.objectContaining({
            'If-Match': '1',
          }),
        })
      );
    });
  });

  describe('replaceTimeline', () => {
    it('replaces entire timeline with tracks and clips', async () => {
      (api.get as jest.Mock).mockResolvedValueOnce({ draft: mockDraft });
      const newTracks = [...mockTracks];
      (api.put as jest.Mock).mockResolvedValue({ 
        saved: true, 
        version: 2 
      });

      const { result } = renderHook(() => useDraft('draft-123'));
      
      await waitForInitialFetch();
      
      const response = await act(async () => result.current.replaceTimeline({
        tracks: newTracks,
        clips: [],
        expected_version: 1,
      }));
      
      expect(api.put).toHaveBeenCalledWith(
        '/api/v1/drafts/draft-123/timeline',
        expect.objectContaining({
          tracks: expect.any(Array),
          clips: expect.any(Array),
          expected_version: 1,
        }),
        expect.objectContaining({
          headers: expect.objectContaining({
            'If-Match': '1',
          }),
        })
      );
      expect(response.saved).toBe(true);
      expect(response.version).toBe(2);
    });
  });

  describe('fetchVersions', () => {
    it('fetches version history', async () => {
      (api.get as jest.Mock)
        .mockResolvedValueOnce({ draft: mockDraft }) // initial fetch
        .mockResolvedValueOnce({ versions: [mockVersion] }); // fetchVersions call

      const { result } = renderHook(() => useDraft('draft-123'));
      
      await waitForInitialFetch();
      
      const versions = await act(async () => result.current.fetchVersions());
      
      expect(api.get).toHaveBeenCalledWith('/api/v1/drafts/draft-123/versions');
      expect(versions).toEqual([mockVersion]);
    });
  });

  describe('restoreVersion', () => {
    it('restores draft from a specific version', async () => {
      (api.get as jest.Mock).mockResolvedValueOnce({ draft: mockDraft });
      (api.post as jest.Mock).mockResolvedValueOnce({ draft: { ...mockDraft, version: 2 } });

      const { result } = renderHook(() => useDraft('draft-123'));
      
      await waitForInitialFetch();
      
      const draft = await act(async () => result.current.restoreVersion('1'));
      
      expect(api.post).toHaveBeenCalledWith('/api/v1/drafts/draft-123/versions/1/restore');
      expect(draft?.version).toBe(2);
    });
  });

  describe('reorderTrack', () => {
    it('reorders a track by new index', async () => {
      (api.get as jest.Mock).mockResolvedValueOnce({ draft: mockDraft });
      (api.post as jest.Mock).mockResolvedValueOnce({ tracks: mockTracks });

      const { result } = renderHook(() => useDraft('draft-123'));
      
      await waitForInitialFetch();
      
      const response = await act(async () => result.current.reorderTrack({
        track_id: 'track-1',
        new_index: 0,
      }));
      
      expect(api.post).toHaveBeenCalledWith(
        '/api/v1/drafts/draft-123/tracks/reorder',
        { track_id: 'track-1', new_index: 0 }
      );
      expect(response).toEqual({ tracks: mockTracks });
    });
  });

  describe('moveClip', () => {
    it('moves clip to new track and time', async () => {
      (api.get as jest.Mock).mockResolvedValueOnce({ draft: mockDraft });
      (api.post as jest.Mock).mockResolvedValueOnce({ 
        id: 'clip-1', 
        track_id: 'track-2', 
        start_time: 5.0, 
        end_time: 10.0 
      });

      const { result } = renderHook(() => useDraft('draft-123'));
      
      await waitForInitialFetch();
      
      const clip = await act(async () => result.current.moveClip({
        clip_id: 'clip-1',
        new_track_id: 'track-2',
        new_start_time: 5.0,
      }));
      
      expect(api.post).toHaveBeenCalledWith(
        '/api/v1/drafts/draft-123/clips/move',
        { clip_id: 'clip-1', new_track_id: 'track-2', new_start_time: 5.0 }
      );
      expect(clip).toEqual({ 
        id: 'clip-1', 
        track_id: 'track-2', 
        start_time: 5.0, 
        end_time: 10.0 
      });
    });
  });
});