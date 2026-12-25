// DraftProvider - React Context provider for draft state management

'use client';

import React, { createContext, useContext, useState, useCallback, useEffect, ReactNode } from 'react';
import { useDraft } from '@/hooks/useDraft';
import { useUndoRedo } from '@/hooks/useUndoRedo';
import { useAutosave } from '@/hooks/useAutosave';
import type { Draft, DraftVersion, TimelineTrack, TimelineClip, TimelineSnapshot, EditorState, EditorAction } from '@/types/draft';

interface DraftContextValue {
  // Draft state
  draft: Draft | null;
  drafts: Draft[];
  versions: DraftVersion[];
  tracks: TimelineTrack[];
  clips: Record<string, TimelineClip[]>;
  isLoading: boolean;
  error: Error | null;
  
  // Editor state
  editorState: EditorState;
  
  // Actions
  fetchDraft: (id: string) => Promise<Draft | null>;
  fetchDrafts: (params?: { skip?: number; limit?: number }) => Promise<Draft[]>;
  createDraft: (data: { sourceVideoId: string; name: string; description?: string; profileId?: string }) => Promise<Draft | null>;
  updateDraft: (data: Partial<Draft>) => Promise<Draft | null>;
  deleteDraft: (id: string) => Promise<boolean>;
  replaceTimeline: (id: string, tracks: TimelineTrack[]) => Promise<TimelineTrack[] | null>;
  reorderTrack: (id: string, trackId: string, newIndex: number) => Promise<TimelineTrack | null>;
  moveClip: (clipId: string, newTrackId: string, newStartTime: number) => Promise<TimelineClip | null>;
  fetchVersions: (id: string) => Promise<DraftVersion[]>;
  restoreVersion: (draftId: string, versionId: string) => Promise<Draft | null>;
  
  // Editor actions
  setSelectedTrack: (trackId: string | null) => void;
  setSelectedClip: (clipId: string | null) => void;
  setPlayheadPosition: (position: number) => void;
  setZoomLevel: (zoom: number) => void;
  setIsPlaying: (playing: boolean) => void;
  addTrack: (track: Omit<TimelineTrack, 'id' | 'draftId' | 'clips'>) => void;
  removeTrack: (trackId: string) => void;
  addClip: (trackId: string, clip: Omit<TimelineClip, 'id' | 'trackId'>) => TimelineClip;
  updateClip: (clipId: string, updates: Partial<TimelineClip>) => void;
  removeClip: (clipId: string) => void;
  
  // Undo/Redo
  undo: () => void;
  redo: () => void;
  canUndo: boolean;
  canRedo: boolean;
  pushAction: (action: Omit<EditorAction, 'id' | 'timestamp'> & { inversePayload: unknown }) => void;
  
  // Autosave
  isAutoSaving: boolean;
  forceSave: () => Promise<void>;
}

const DraftContext = createContext<DraftContextValue | null>(null);

export function DraftProvider({ children }: { children: ReactNode }) {
  const draftHook = useDraft(null);
  const undoRedo = useUndoRedo();
  const [contextTracks, setContextTracks] = useState<TimelineTrack[]>([]);
  const [contextClips, setContextClips] = useState<Record<string, TimelineClip[]>>({});
  const [editorState, setEditorState] = useState<EditorState>({
    selectedTrackId: null,
    selectedClipId: null,
    playheadPosition: 0,
    zoomLevel: 1,
    isPlaying: false,
    isDirty: false,
    lastSavedVersion: null,
  });
  const autosave = useAutosave({
    draftId: draftHook.draft?.id ?? null,
    enabled: true,
    debounceMs: 5000,
    isDirty: editorState.isDirty,
    version: draftHook.draft?.version ?? 0,
    onSaveSuccess: (result: unknown) => {
      const response = result as { conflict?: boolean; saved?: boolean };
      if (response?.conflict) return;
      setEditorState(prev => ({
        ...prev,
        isDirty: false,
        lastSavedVersion: draftHook.draft?.version ?? prev.lastSavedVersion,
      }));
    },
    getSnapshot: () => ({
      tracks: contextTracks.map(track => ({
        id: track.id,
        track_index: track.track_index,
        track_type: track.type,
        name: track.name,
        is_enabled: true,
        is_locked: track.is_locked,
        is_muted: track.is_muted,
        is_solo: track.is_solo,
        volume: 1,
        metadata: {},
        clips: (contextClips[track.id] ?? []).map(clip => {
          const clipRecord = clip as TimelineClip & Record<string, unknown>;
          const sourceRef = /^[0-9a-f]{8}-[0-9a-f]{4}-[1-5][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i.test(
            clip.source_asset_id,
          )
            ? clip.source_asset_id
            : null;
          return {
            clip_type: clip.media_type === 'broll' ? 'broll' : clip.media_type,
            source_ref_id: sourceRef,
            source_ref_type: 'media_asset',
            start_time: Math.round(clip.start_time * 1000),
            end_time: Math.round(clip.end_time * 1000),
            source_start: Math.round(clip.source_start_time * 1000),
            source_end: Math.round(clip.source_end_time * 1000),
            properties: {
              name: clip.name,
              volume: clip.volume,
              opacity: clip.opacity,
              transform: clip.transform,
              effects: clip.effects,
              crop: clip.crop,
              locked: clip.locked,
              caption: clipRecord.caption,
              audio: clipRecord.audio,
              brand: clipRecord.brand,
            },
            metadata: {},
          };
        }),
      })),
      clips: Object.values(contextClips).flat(),
      duration: draftHook.draft?.duration ?? 0,
      settings: draftHook.draft?.settings ?? {},
    } as TimelineSnapshot),
    replaceTimeline: draftHook.replaceTimeline,
  });

  useEffect(() => {
    if (editorState.isDirty) {
      autosave.scheduleSave();
    }
  }, [editorState.isDirty, autosave.scheduleSave]);

  // Update last saved version when draft changes
  useEffect(() => {
    if (draftHook.draft) {
      setEditorState(prev => ({ 
        ...prev, 
        lastSavedVersion: draftHook.draft!.version 
      }));
    }
  }, [draftHook.draft?.version]);

  // Wrap fetchDraft to update editor state
  const fetchDraft = useCallback(async (id: string) => {
    const draft = await draftHook.fetchDraft(id);
    if (draft) {
      const draftRecord = draft as Draft & {
        tracks?: Array<Record<string, unknown>>;
      };
      if (Array.isArray(draftRecord.tracks)) {
        const hydratedTracks: TimelineTrack[] = draftRecord.tracks.map((track, index) => ({
          id: String(track.id),
          draft_id: draft.id,
          name: String(track.name ?? `Track ${index + 1}`),
          type: String(track.track_type ?? track.type ?? 'video') as TimelineTrack['type'],
          track_index: Number(track.track_index ?? index),
          height: Number(track.height ?? 80),
          is_locked: Boolean(track.is_locked),
          is_muted: Boolean(track.is_muted),
          is_solo: Boolean(track.is_solo),
          color: String(track.color ?? '#3B82F6'),
          clips: [],
          created_at: String(track.created_at ?? new Date().toISOString()),
          updated_at: String(track.updated_at ?? new Date().toISOString()),
        }));
        const hydratedClips: Record<string, TimelineClip[]> = {};
        for (const track of draftRecord.tracks) {
          const trackId = String(track.id);
          const rawClips = Array.isArray(track.clips) ? track.clips : [];
          hydratedClips[trackId] = rawClips.map((clip: Record<string, unknown>, clipIndex: number) => ({
            ...(clip.properties as Record<string, unknown> | undefined),
            id: String(clip.id ?? `clip-${clipIndex}`),
            track_id: trackId,
            source_asset_id: String(clip.source_ref_id ?? clip.source_asset_id ?? ''),
            name: String((clip.properties as Record<string, unknown>)?.name ?? `Clip ${clipIndex + 1}`),
            start_time: Number(clip.start_time ?? 0),
            end_time: Number(clip.end_time ?? 1),
            source_start_time: Number(clip.source_start ?? 0),
            source_end_time: Number(clip.source_end ?? clip.end_time ?? 1),
            media_type: String(clip.clip_type ?? clip.media_type ?? 'video') as TimelineClip['media_type'],
            volume: Number((clip.properties as Record<string, unknown>)?.volume ?? 1),
            opacity: Number((clip.properties as Record<string, unknown>)?.opacity ?? 1),
            transform: (clip.properties as Record<string, unknown>)?.transform as TimelineClip['transform'] ?? {
              position: { x: 0, y: 0 },
              scale: { x: 1, y: 1 },
              rotation: 0,
              anchor_point: { x: 0.5, y: 0.5 },
              opacity: 1,
            },
            effects: (clip.properties as Record<string, unknown>)?.effects as TimelineClip['effects'] ?? [],
            crop: (clip.properties as Record<string, unknown>)?.crop as TimelineClip['crop'] ?? {
              top: 0,
              right: 0,
              bottom: 0,
              left: 0,
            },
            locked: Boolean((clip.properties as Record<string, unknown>)?.locked),
            created_at: String(clip.created_at ?? new Date().toISOString()),
            updated_at: String(clip.updated_at ?? new Date().toISOString()),
          }));
        }
        setContextTracks(hydratedTracks);
        setContextClips(hydratedClips);
      }
      setEditorState(prev => ({
        ...prev,
        selectedTrackId: null,
        selectedClipId: null,
        playheadPosition: 0,
        isDirty: false,
        lastSavedVersion: draft.version,
      }));
      undoRedo.clear();
    }
    return draft;
  }, [draftHook, undoRedo]);

  // Editor action handlers
  const setSelectedTrack = useCallback((trackId: string | null) => {
    setEditorState(prev => ({ ...prev, selectedTrackId: trackId, selectedClipId: null }));
  }, []);

  const setSelectedClip = useCallback((clipId: string | null) => {
    setEditorState(prev => ({ ...prev, selectedClipId: clipId }));
  }, []);

  const setPlayheadPosition = useCallback((position: number) => {
    setEditorState(prev => ({ ...prev, playheadPosition: position }));
  }, []);

  const setZoomLevel = useCallback((zoom: number) => {
    setEditorState(prev => ({ ...prev, zoomLevel: Math.max(0.1, Math.min(10, zoom)) }));
  }, []);

  const setIsPlaying = useCallback((playing: boolean) => {
    setEditorState(prev => ({ ...prev, isPlaying: playing }));
  }, []);

  // Track/Clip mutations with undo support
  const addTrack = useCallback((track: Omit<TimelineTrack, 'id' | 'draftId' | 'clips'>) => {
    pushTrackAction('add_track', { track }, { trackId: track.id ?? 'temp' });
    setContextTracks(prev => [...prev, { ...track, id: `track-${Date.now()}`, draft_id: draftHook.draft?.id ?? '', clips: [] } as TimelineTrack]);
  }, [draftHook.draft?.id]);

  const removeTrack = useCallback((trackId: string) => {
    pushTrackAction('remove_track', { trackId }, { trackId });
    setContextTracks(prev => prev.filter(track => track.id !== trackId));
    setContextClips(prev => {
      const next = { ...prev };
      delete next[trackId];
      return next;
    });
  }, []);

  const addClip = useCallback((trackId: string, clip: Omit<TimelineClip, 'id' | 'trackId'>) => {
    const fullClip = { ...clip, id: `clip-${Date.now()}`, track_id: trackId } as TimelineClip;
    pushClipAction('add_clip', { trackId, clip: fullClip }, { clipId: fullClip.id, clip: fullClip });
    setContextClips(prev => ({
      ...prev,
      [trackId]: [...(prev[trackId] ?? []), fullClip],
    }));
    return fullClip;
  }, []);

  const updateClip = useCallback((clipId: string, updates: Partial<TimelineClip>) => {
    const previous = Object.values(contextClips).flat().find(clip => clip.id === clipId);
    const previousValues = previous
      ? Object.fromEntries(Object.keys(updates).map(key => [key, (previous as unknown as Record<string, unknown>)[key]]))
      : updates;
    pushClipAction('update_clip', { clipId, updates }, { clipId, previousValues });
    setContextClips(prev => Object.fromEntries(
      Object.entries(prev).map(([trackId, clips]) => [
        trackId,
        clips.map(clip => clip.id === clipId ? { ...clip, ...updates } : clip),
      ]),
    ));
  }, [contextClips]);

  const removeClip = useCallback((clipId: string) => {
    const removed = Object.values(contextClips).flat().find(clip => clip.id === clipId);
    pushClipAction('remove_clip', { clipId }, { clipId, clip: removed });
    setContextClips(prev => Object.fromEntries(
      Object.entries(prev).map(([trackId, clips]) => [
        trackId,
        clips.filter(clip => clip.id !== clipId),
      ]),
    ));
  }, [contextClips]);

  // Helper to push actions with inverse for undo/redo
  const pushTrackAction = useCallback((
    type: EditorAction['type'],
    payload: unknown,
    inversePayload: unknown
  ) => {
    undoRedo.pushAction({ type, payload, inversePayload });
    setEditorState(prev => ({ ...prev, isDirty: true }));
  }, [undoRedo]);

  const pushClipAction = useCallback((
    type: EditorAction['type'],
    payload: unknown,
    inversePayload: unknown
  ) => {
    undoRedo.pushAction({ type, payload, inversePayload });
    setEditorState(prev => ({ ...prev, isDirty: true }));
  }, [undoRedo]);

  // Undo/Redo handlers that apply inverse/forward actions
  const undo = useCallback(() => {
    const action = undoRedo.undoWithAction();
    if (action) {
      applyInverseAction(action);
    }
  }, [undoRedo]);

  const redo = useCallback(() => {
    const action = undoRedo.redoWithAction();
    if (action) {
      applyAction(action);
    }
  }, [undoRedo]);

  const applyInverseAction = (action: EditorAction) => {
    const payload = action.inversePayload as Record<string, unknown>;
    if (action.type === 'update_clip') {
      const clipId = String(payload.clipId);
      const previousValues = payload.previousValues as Partial<TimelineClip>;
      setContextClips(prev => Object.fromEntries(
        Object.entries(prev).map(([trackId, clips]) => [
          trackId,
          clips.map(clip => clip.id === clipId ? { ...clip, ...previousValues } : clip),
        ]),
      ));
    } else if (action.type === 'remove_clip' && payload.clip) {
      const clip = payload.clip as TimelineClip;
      setContextClips(prev => ({
        ...prev,
        [clip.track_id]: [...(prev[clip.track_id] ?? []), clip],
      }));
    } else if (action.type === 'add_clip') {
      const clipId = String(payload.clipId);
      setContextClips(prev => Object.fromEntries(
        Object.entries(prev).map(([trackId, clips]) => [
          trackId,
          clips.filter(clip => clip.id !== clipId),
        ]),
      ));
    } else if (action.type === 'remove_track') {
      // Track restore requires the original track payload; current track removal is recorded without snapshot.
    }
    setEditorState(prev => ({ ...prev, isDirty: true }));
  };

  const applyAction = (action: EditorAction) => {
    const payload = action.payload as Record<string, unknown>;
    if (action.type === 'update_clip') {
      const clipId = String(payload.clipId);
      const updates = payload.updates as Partial<TimelineClip>;
      setContextClips(prev => Object.fromEntries(
        Object.entries(prev).map(([trackId, clips]) => [
          trackId,
          clips.map(clip => clip.id === clipId ? { ...clip, ...updates } : clip),
        ]),
      ));
    } else if (action.type === 'remove_clip') {
      const clipId = String(payload.clipId);
      setContextClips(prev => Object.fromEntries(
        Object.entries(prev).map(([trackId, clips]) => [
          trackId,
          clips.filter(clip => clip.id !== clipId),
        ]),
      ));
    } else if (action.type === 'add_clip') {
      const trackId = String(payload.trackId);
      const clip = payload.clip as TimelineClip;
      setContextClips(prev => ({
        ...prev,
        [trackId]: [...(prev[trackId] ?? []), clip],
      }));
    }
    setEditorState(prev => ({ ...prev, isDirty: true }));
  };

  const value: DraftContextValue = {
    // Draft state
    draft: draftHook.draft,
    drafts: draftHook.drafts,
    versions: draftHook.versions,
    tracks: contextTracks.length > 0 ? contextTracks : draftHook.tracks,
    clips: Object.keys(contextClips).length > 0 ? contextClips : (draftHook.clips ?? {}),
    isLoading: draftHook.isLoading,
    error: draftHook.error,
    
    // Editor state
    editorState,
    
    // Actions
    fetchDraft,
    fetchDrafts: draftHook.fetchDrafts,
    createDraft: draftHook.createDraft,
    updateDraft: draftHook.updateDraft,
    deleteDraft: draftHook.deleteDraft,
    replaceTimeline: draftHook.replaceTimeline,
    reorderTrack: draftHook.reorderTrack,
    moveClip: draftHook.moveClip,
    fetchVersions: draftHook.fetchVersions,
    restoreVersion: draftHook.restoreVersion,
    
    // Editor actions
    setSelectedTrack,
    setSelectedClip,
    setPlayheadPosition,
    setZoomLevel,
    setIsPlaying,
    addTrack,
    removeTrack,
    addClip,
    updateClip,
    removeClip,
    
    // Undo/Redo
    undo,
    redo,
    canUndo: undoRedo.canUndo,
    canRedo: undoRedo.canRedo,
    pushAction: undoRedo.pushAction,
    
    // Autosave
    isAutoSaving: autosave.isSaving,
    forceSave: autosave.forceSave,
  };

  return (
    <DraftContext.Provider value={value}>
      {children}
    </DraftContext.Provider>
  );
}

export function useDraftContext(): DraftContextValue {
  const context = useContext(DraftContext);
  if (!context) {
    throw new Error('useDraftContext must be used within a DraftProvider');
  }
  return context;
}