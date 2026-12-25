// useDraft hook - manages draft state, fetching, saving, versioning

import { useState, useCallback, useEffect, useRef } from 'react';
import { useRouter } from 'next/navigation';
import { api } from '@/lib/api';
import type {
  Draft,
  DraftCreate,
  DraftUpdate,
  DraftVersion,
  TimelineSnapshot,
  ReplaceTimelineRequest,
  TrackReorderRequest,
  ClipMoveRequest,
  AutosaveRequest,
  AutosaveResponse,
  EditorState,
} from '@/types/draft';

const AUTOSAVE_INTERVAL = 5000; // 5 seconds
const AUTOSAVE_DEBOUNCE = 1000;

export function useDraft(draftId: string | null) {
  const router = useRouter();
  const [state, setState] = useState<EditorState>({
    draft: null,
    tracks: [],
    selectedClipIds: [],
    selectedTrackIds: [],
    playheadPosition: 0,
    zoomLevel: 1,
    isPlaying: false,
    duration: 0,
    saveStatus: 'saved',
    lastSavedAt: null,
    version: 0,
    canUndo: false,
    canRedo: false,
  });
  
  const autosaveTimerRef = useRef<NodeJS.Timeout | null>(null);
  const autosaveDebounceRef = useRef<NodeJS.Timeout | null>(null);
  const pendingSnapshotRef = useRef<TimelineSnapshot | null>(null);
  const isMountedRef = useRef(true);

  // Fetch draft
  const fetchDraft = useCallback(async (id?: string) => {
    const targetId = id ?? draftId;
    if (!targetId) return;
    
    try {
      setState(prev => ({ ...prev, saveStatus: 'loading' }));
      const response = await api.get<{ draft: Draft } | Draft>(`/api/v1/drafts/${targetId}`);
      const draft = 'draft' in response ? response.draft : response;
      
      setState(prev => ({
        ...prev,
        draft,
        duration: draft.duration,
        version: draft.version,
        lastSavedAt: draft.metadata.last_saved_at,
        saveStatus: 'saved',
      }));
      return draft;
    } catch (error) {
      console.error('Failed to fetch draft:', error);
      setState(prev => ({ ...prev, saveStatus: 'error' }));
      throw error;
    }
  }, [draftId]);

  // Create new draft
  const createDraft = useCallback(async (data: DraftCreate) => {
    try {
      setState(prev => ({ ...prev, saveStatus: 'saving' }));
      const response = await api.post<{ draft: Draft }>('/api/v1/drafts', data);
      const draft = response.draft;
      
      setState(prev => ({
        ...prev,
        draft,
        duration: draft.duration,
        version: draft.version,
        saveStatus: 'saved',
      }));
      
      router.push(`/studio/drafts/${draft.id}`);
      return draft;
    } catch (error) {
      console.error('Failed to create draft:', error);
      setState(prev => ({ ...prev, saveStatus: 'error' }));
      throw error;
    }
  }, [router]);

  // Update draft metadata
  const updateDraft = useCallback(async (data: DraftUpdate): Promise<Draft | undefined> => {
    if (!state.draft) return;
    
    try {
      setState(prev => ({ ...prev, saveStatus: 'saving' }));
      const response = await api.patch<{ draft: Draft }>(
        `/api/v1/drafts/${state.draft.id}`,
        data,
        {
          headers: {
            'If-Match': String(state.version),
          },
        }
      );
      const draft = response.draft;
      
      setState(prev => ({
        ...prev,
        draft,
        version: draft.version,
        lastSavedAt: draft.metadata.last_saved_at,
        saveStatus: 'saved',
      }));
      
      return draft;
    } catch (error) {
      console.error('Failed to update draft:', error);
      setState(prev => ({ ...prev, saveStatus: 'error' }));
      throw error;
    }
  }, [state.draft, state.version]);

  // Replace entire timeline (save with version check)
  const replaceTimeline = useCallback(async (
    request: ReplaceTimelineRequest
  ): Promise<AutosaveResponse> => {
    if (!state.draft) throw new Error('No draft loaded');
    
    try {
      setState(prev => ({ ...prev, saveStatus: 'saving' }));
      const response = await api.put<AutosaveResponse>(
        `/api/v1/drafts/${state.draft.id}/timeline`,
        request,
        {
          headers: {
            'If-Match': String(request.expected_version),
          },
        }
      );
      
      const result = response;
      
      setState(prev => ({
        ...prev,
        draft: prev.draft ? { ...prev.draft, version: result.version } : prev.draft,
        version: result.version,
        lastSavedAt: new Date().toISOString(),
        saveStatus: result.conflict ? 'conflict' : 'saved',
      }));
      
      return result;
    } catch (error: any) {
      if (error.response?.status === 412 || error.response?.status === 409) {
        // Precondition failed - version conflict
        setState(prev => ({ ...prev, saveStatus: 'conflict' }));
        return { saved: false, version: state.version, conflict: true };
      }
      console.error('Failed to replace timeline:', error);
      setState(prev => ({ ...prev, saveStatus: 'error' }));
      throw error;
    }
  }, [state.draft, state.version]);

  // Autosave with debounce
  const autosave = useCallback(async (snapshot: TimelineSnapshot) => {
    if (!state.draft) return;
    
    // Clear existing debounce
    if (autosaveDebounceRef.current) {
      clearTimeout(autosaveDebounceRef.current);
    }
    
    pendingSnapshotRef.current = snapshot;
    
    // Debounce autosave
    autosaveDebounceRef.current = setTimeout(async () => {
      const snap = pendingSnapshotRef.current;
      if (!snap) return;
      
      try {
        setState(prev => ({ ...prev, saveStatus: 'autosaving' }));
        const request: AutosaveRequest = {
          timeline_snapshot: snap,
          expected_version: state.version,
        };
        
        const response = await api.post<AutosaveResponse>(
          `/api/v1/drafts/${state.draft.id}/autosave`,
          request
        );
        
        const result = response;
        
        if (isMountedRef.current) {
          setState(prev => ({
            ...prev,
            version: result.version,
            lastSavedAt: new Date().toISOString(),
            saveStatus: result.conflict ? 'conflict' : 'saved',
          }));
        }
      } catch (error: any) {
        if (error.response?.status === 412) {
          if (isMountedRef.current) {
            setState(prev => ({ ...prev, saveStatus: 'conflict' }));
          }
        } else {
          console.error('Autosave failed:', error);
          if (isMountedRef.current) {
            setState(prev => ({ ...prev, saveStatus: 'autosave_failed' }));
          }
        }
      }
    }, AUTOSAVE_DEBOUNCE);
  }, [state.draft, state.version]);

  // Start periodic autosave
  const startAutosave = useCallback((getSnapshot: () => TimelineSnapshot) => {
    if (autosaveTimerRef.current) return;
    
    autosaveTimerRef.current = setInterval(() => {
      const snapshot = getSnapshot();
      autosave(snapshot);
    }, AUTOSAVE_INTERVAL);
  }, [autosave]);

  const stopAutosave = useCallback(() => {
    if (autosaveTimerRef.current) {
      clearInterval(autosaveTimerRef.current);
      autosaveTimerRef.current = null;
    }
    if (autosaveDebounceRef.current) {
      clearTimeout(autosaveDebounceRef.current);
      autosaveDebounceRef.current = null;
    }
  }, []);

  // Reorder tracks
  const reorderTrack = useCallback(async (request: TrackReorderRequest) => {
    if (!state.draft) throw new Error('No draft loaded');
    
    const response = await api.post(
      `/api/v1/drafts/${state.draft.id}/tracks/reorder`,
      request
    );
    return response;
  }, [state.draft]);

  // Move clip
  const moveClip = useCallback(async (request: ClipMoveRequest) => {
    if (!state.draft) throw new Error('No draft loaded');
    
    const response = await api.post(
      `/api/v1/drafts/${state.draft.id}/clips/move`,
      request
    );
    return response;
  }, [state.draft]);

  // Version history
  const fetchVersions = useCallback(async (): Promise<DraftVersion[]> => {
    if (!state.draft) return [];
    
    const response = await api.get<{ versions: DraftVersion[] }>(
      `/api/v1/drafts/${state.draft.id}/versions`
    );
    return response.versions;
  }, [state.draft]);

  const restoreVersion = useCallback(async (versionId: string) => {
    if (!state.draft) throw new Error('No draft loaded');
    
    const response = await api.post<{ draft: Draft }>(
      `/api/v1/drafts/${state.draft.id}/versions/${versionId}/restore`
    );
    
    const draft = response.draft;
    setState(prev => ({
      ...prev,
      draft,
      version: draft.version,
      saveStatus: 'saved',
    }));
    
    return draft;
  }, [state.draft]);

  // Cleanup on unmount
  useEffect(() => {
    isMountedRef.current = true;
    return () => {
      isMountedRef.current = false;
      stopAutosave();
    };
  }, [stopAutosave]);

  // Fetch draft when draftId changes
  useEffect(() => {
    if (draftId) {
      fetchDraft();
    } else {
      setState(prev => ({
        ...prev,
        draft: null,
        tracks: [],
        duration: 0,
        version: 0,
        saveStatus: 'saved',
      }));
    }
  }, [draftId, fetchDraft]);

  return {
    ...state,
    fetchDraft,
    createDraft,
    updateDraft,
    replaceTimeline,
    autosave,
    startAutosave,
    stopAutosave,
    reorderTrack,
    moveClip,
    fetchVersions,
    restoreVersion,
    setPlayheadPosition: (position: number) =>
      setState(prev => ({ ...prev, playheadPosition: position })),
    setZoomLevel: (zoom: number) =>
      setState(prev => ({ ...prev, zoomLevel: zoom })),
    setIsPlaying: (playing: boolean) =>
      setState(prev => ({ ...prev, isPlaying: playing })),
    setSelectedClips: (ids: string[]) =>
      setState(prev => ({ ...prev, selectedClipIds: ids })),
    setSelectedTracks: (ids: string[]) =>
      setState(prev => ({ ...prev, selectedTrackIds: ids })),
    setTracks: (tracks: any[]) =>
      setState(prev => ({ ...prev, tracks })),
    setDuration: (duration: number) =>
      setState(prev => ({ ...prev, duration })),
    setSaveStatus: (status: EditorState['saveStatus']) =>
      setState(prev => ({ ...prev, saveStatus: status })),
  };
}

export type UseDraftReturn = ReturnType<typeof useDraft>;