// useTimelineDragDrop - dnd-kit sortable for clips, trim resize, snap logic

import { useCallback } from 'react';
import type { TimelineClip } from '@/types/draft';

const PIXELS_PER_SECOND_BASE = 100;
const SNAP_THRESHOLD = 0.5; // seconds - snap within 500ms
const MIN_CLIP_DURATION = 1.0; // seconds (1000ms minimum from backend)

interface UseTimelineDragDropOptions {
  clips: TimelineClip[];
  tracks: TimelineTrack[];
  zoomLevel: number;
  duration: number;
  pixelsPerSecond: number;
  onClipMove: (clipId: string, newTrackId: string, newStartTime: number) => Promise<void>;
  onClipResize: (clipId: string, newStartTime: number, newEndTime: number) => Promise<void>;
  onClipSnap: (clipId: string, targetTime: number, snapType: 'start' | 'end') => Promise<void>;
}

export function useTimelineDragDrop({
  clips,
  onClipMove,
  onClipResize,
  onClipSnap,
}: UseTimelineDragDropOptions) {
  // Get all clip boundaries for snapping
  const getSnapTargets = useCallback((excludeClipId?: string) => {
    const targets: { time: number; type: 'clip-start' | 'clip-end' | 'playhead' }[] = [];
    
    // Add clip boundaries from all tracks
    clips.forEach(clip => {
      if (clip.id !== excludeClipId) {
        targets.push({ time: clip.start_time, type: 'clip-start' });
        targets.push({ time: clip.end_time, type: 'clip-end' });
      }
    });
    
    return targets;
  }, [clips]);

  // Find nearest snap target
  const findSnapTarget = useCallback((time: number, excludeClipId?: string) => {
    const targets = getSnapTargets(excludeClipId);
    const threshold = SNAP_THRESHOLD;
    
    let nearest: { time: number; type: 'clip-start' | 'clip-end' | 'playhead' } | null = null;
    let minDistance = threshold;
    
    targets.forEach(target => {
      const distance = Math.abs(target.time - time);
      if (distance < minDistance) {
        minDistance = distance;
        nearest = target;
      }
    });
    
    return nearest;
  }, [getSnapTargets]);

  // Clip resize with snap
  const handleResizeWithSnap = useCallback(async (
    clipId: string,
    edge: 'start' | 'end',
    newTime: number
  ) => {
    const clip = clips.find(c => c.id === clipId);
    if (!clip) return;

    const snapTarget = findSnapTarget(newTime, clipId);
    let snappedTime = newTime;
    
    if (snapTarget) {
      snappedTime = snapTarget.time;
      
      // Notify snap for backend sync
      await onClipSnap(clipId, snappedTime, edge);
    }

    // Apply resize
    if (edge === 'start') {
      const newEndTime = clip.end_time;
      if (newEndTime - snappedTime >= MIN_CLIP_DURATION) {
        await onClipResize(clipId, snappedTime, newEndTime);
      }
    } else {
      const newStartTime = clip.start_time;
      if (snappedTime - newStartTime >= MIN_CLIP_DURATION) {
        await onClipResize(clipId, newStartTime, snappedTime);
      }
    }
  }, [clips, findSnapTarget, onClipResize, onClipSnap]);

  // Keyboard nudge with snap
  const handleKeyboardNudge = useCallback(async (
    clipId: string,
    direction: 'left' | 'right',
    isResize: boolean = false,
    isLargeStep: boolean = false
  ) => {
    const clip = clips.find(c => c.id === clipId);
    if (!clip) return;

    const step = isLargeStep ? 1.0 : (1 / 30); // 1 second or 1 frame
    const delta = direction === 'left' ? -step : step;

    if (isResize) {
      // Resize the clip
      const newStartTime = clip.start_time + delta;
      const newEndTime = clip.end_time + delta;
      
      if (newEndTime - newStartTime >= MIN_CLIP_DURATION) {
        await onClipResize(clipId, newStartTime, newEndTime);
      }
    } else {
      // Move the clip
      const newStartTime = Math.max(0, clip.start_time + delta);
      
      // Check for snap target
      const snapTarget = findSnapTarget(newStartTime, clipId);
      let snappedStartTime = newStartTime;
      
      if (snapTarget) {
        snappedStartTime = snapTarget.time;
        await onClipSnap(clipId, snappedStartTime, 'start');
      }
      
      await onClipMove(clipId, clip.track_id, snappedStartTime);
    }
  }, [clips, findSnapTarget, onClipMove, onClipResize, onClipSnap]);

  return {
    handleResizeWithSnap,
    handleKeyboardNudge,
    findSnapTarget,
  };
}

// Hook for clip-to-clip snapping within a track
export function useClipSnap(clips: TimelineClip[], currentClipId: string, zoomLevel: number) {
  const pixelsPerSecond = zoomLevel * PIXELS_PER_SECOND_BASE;
  const snapThresholdPx = SNAP_THRESHOLD * pixelsPerSecond;

  const getSnapInfo = useCallback((position: number, edge: 'start' | 'end') => {
    const otherClips = clips.filter(c => c.id !== currentClipId);
    
    for (const clip of otherClips) {
      const clipStart = clip.start_time * pixelsPerSecond;
      const clipEnd = clip.end_time * pixelsPerSecond;
      
      if (edge === 'start') {
        // Snap start to other clip's start or end
        if (Math.abs(position - clipStart) < snapThresholdPx) {
          return { time: clip.start_time, target: 'clip-start', clipId: clip.id };
        }
        if (Math.abs(position - clipEnd) < snapThresholdPx) {
          return { time: clip.end_time, target: 'clip-end', clipId: clip.id };
        }
      } else {
        // Snap end to other clip's start or end
        if (Math.abs(position - clipStart) < snapThresholdPx) {
          return { time: clip.start_time, target: 'clip-start', clipId: clip.id };
        }
        if (Math.abs(position - clipEnd) < snapThresholdPx) {
          return { time: clip.end_time, target: 'clip-end', clipId: clip.id };
        }
      }
    }
    
    return null;
  }, [clips, currentClipId, pixelsPerSecond, snapThresholdPx]);

  return { getSnapInfo, snapThresholdPx };
}