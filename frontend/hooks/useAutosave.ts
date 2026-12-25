// useAutosave hook - manages auto-saving draft changes with debouncing

import { useCallback, useRef, useEffect } from 'react';
import type { ReplaceTimelineRequest, TimelineSnapshot } from '@/types/draft';

interface UseAutosaveOptions {
  draftId: string | null;
  enabled?: boolean;
  debounceMs?: number;
  onSaveStart?: () => void;
  onSaveSuccess?: (result: unknown) => void;
  onSaveError?: (error: Error) => void;
  getSnapshot: () => TimelineSnapshot;
  replaceTimeline: (request: ReplaceTimelineRequest) => Promise<unknown>;
  isDirty: boolean;
  version: number;
}

export function useAutosave({
  draftId,
  enabled = true,
  debounceMs = 5000,
  onSaveStart,
  onSaveSuccess,
  onSaveError,
  getSnapshot,
  replaceTimeline,
  isDirty,
  version,
}: UseAutosaveOptions) {
  const timeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const lastSavedVersionRef = useRef<number | null>(null);
  const isSavingRef = useRef(false);

  // Track version to avoid unnecessary saves
  useEffect(() => {
    lastSavedVersionRef.current = version;
  }, [version]);

  const scheduleSave = useCallback(() => {
    if (!enabled || !draftId || !isDirty || isSavingRef.current) {
      return;
    }

    // Clear existing timeout
    if (timeoutRef.current) {
      clearTimeout(timeoutRef.current);
    }

    timeoutRef.current = setTimeout(async () => {
      if (!draftId || !isDirty || isSavingRef.current) return;

      isSavingRef.current = true;
      onSaveStart?.();

      try {
        const snapshot = getSnapshot();
        const result = await replaceTimeline({
          tracks: snapshot.tracks as ReplaceTimelineRequest['tracks'],
          clips: [],
          expected_version: version,
        });
        
        lastSavedVersionRef.current = version;
        onSaveSuccess?.(result);
      } catch (error) {
        onSaveError?.(error as Error);
      } finally {
        isSavingRef.current = false;
      }
    }, debounceMs);
  }, [draftId, enabled, debounceMs, isDirty, version, getSnapshot, replaceTimeline, onSaveStart, onSaveSuccess, onSaveError]);

  const forceSave = useCallback(async () => {
    if (!draftId || isSavingRef.current) return;

    // Clear any pending debounced save
    if (timeoutRef.current) {
      clearTimeout(timeoutRef.current);
      timeoutRef.current = null;
    }

    isSavingRef.current = true;
    onSaveStart?.();

    try {
      const snapshot = getSnapshot();
      const result = await replaceTimeline({
        tracks: snapshot.tracks as ReplaceTimelineRequest['tracks'],
        clips: [],
        expected_version: version,
      });
      
      lastSavedVersionRef.current = version;
      onSaveSuccess?.(result);
    } catch (error) {
      onSaveError?.(error as Error);
    } finally {
      isSavingRef.current = false;
    }
  }, [draftId, version, getSnapshot, replaceTimeline, onSaveStart, onSaveSuccess, onSaveError]);

  const cancelPendingSave = useCallback(() => {
    if (timeoutRef.current) {
      clearTimeout(timeoutRef.current);
      timeoutRef.current = null;
    }
  }, []);

  // Expose save status
  const isPending = timeoutRef.current !== null;
  const isSaving = isSavingRef.current;

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      if (timeoutRef.current) {
        clearTimeout(timeoutRef.current);
      }
    };
  }, []);

  return {
    scheduleSave,
    forceSave,
    cancelPendingSave,
    isPending,
    isSaving,
    lastSavedVersion: lastSavedVersionRef.current,
  };
}

export type UseAutosaveReturn = ReturnType<typeof useAutosave>;