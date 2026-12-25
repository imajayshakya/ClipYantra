'use client';

import { useCallback } from 'react';
import type { ClipCrop, TimelineClip } from '@/types/draft';

export type PlatformPreset = '9:16' | '1:1' | '16:9';

export function trimClip(clip: TimelineClip, startTime: number, endTime: number): TimelineClip {
  if (
    startTime < 0 ||
    endTime <= startTime ||
    endTime - startTime < 1 ||
    startTime < clip.start_time ||
    endTime > clip.end_time
  ) {
    throw new Error('Invalid trim bounds');
  }

  const sourceDuration = clip.source_end_time - clip.source_start_time;
  const originalDuration = clip.end_time - clip.start_time;
  const sourcePerTimelineUnit = sourceDuration / originalDuration;
  const sourceStartOffset = (startTime - clip.start_time) * sourcePerTimelineUnit;
  const sourceEndOffset = (clip.end_time - endTime) * sourcePerTimelineUnit;

  return {
    ...clip,
    start_time: startTime,
    end_time: endTime,
    source_start_time: clip.source_start_time + sourceStartOffset,
    source_end_time: clip.source_end_time - sourceEndOffset,
  };
}

export function splitClip(clip: TimelineClip, splitTime: number): [TimelineClip, TimelineClip] {
  if (splitTime <= clip.start_time || splitTime >= clip.end_time) {
    throw new Error('Split time must be inside the clip');
  }

  const left = { ...clip, end_time: splitTime };
  const right = {
    ...clip,
    id: `${clip.id}-right`,
    name: `${clip.name} (right)`,
    start_time: splitTime,
  };
  const sourceOffset = clip.source_end_time - clip.source_start_time;
  const originalDuration = clip.end_time - clip.start_time;
  const splitOffset = ((splitTime - clip.start_time) / originalDuration) * sourceOffset;
  left.source_end_time = clip.source_start_time + splitOffset;
  right.source_start_time = clip.source_start_time + splitOffset;
  return [left, right];
}

export function mergeAdjacentClips(left: TimelineClip, right: TimelineClip): TimelineClip {
  if (left.source_asset_id !== right.source_asset_id) {
    throw new Error('Merge clips must use the same source');
  }
  if (left.end_time !== right.start_time) {
    throw new Error('Merge clips must be adjacent');
  }
  if (left.source_end_time !== right.source_start_time) {
    throw new Error('Merge clips must have contiguous source bounds');
  }

  return {
    ...left,
    end_time: right.end_time,
    source_end_time: right.source_end_time,
  };
}

export function validateCaptionTiming(startTime: number, endTime: number): boolean {
  return startTime >= 0 && endTime > startTime;
}

export function applyCropPreset(preset: PlatformPreset): ClipCrop {
  if (preset === '9:16') return { top: 5, right: 5, bottom: 5, left: 5 };
  if (preset === '1:1') return { top: 10, right: 10, bottom: 10, left: 10 };
  return { top: 0, right: 0, bottom: 0, left: 0 };
}

interface UseEditOperationsOptions {
  onTrim: (clip: TimelineClip) => void;
  onSplit: (left: TimelineClip, right: TimelineClip) => void;
  onMerge: (merged: TimelineClip, removedClipId: string) => void;
  onUpdateCaption: (clip: TimelineClip) => void;
  onUpdateCrop: (clip: TimelineClip) => void;
}

export function useEditOperations({
  onTrim,
  onSplit,
  onMerge,
  onUpdateCaption,
  onUpdateCrop,
}: UseEditOperationsOptions) {
  const trim = useCallback(
    (clip: TimelineClip, startTime: number, endTime: number) => onTrim(trimClip(clip, startTime, endTime)),
    [onTrim],
  );

  const split = useCallback(
    (clip: TimelineClip, splitTime: number) => {
      const [left, right] = splitClip(clip, splitTime);
      onSplit(left, right);
    },
    [onSplit],
  );

  const merge = useCallback(
    (left: TimelineClip, right: TimelineClip) => {
      onMerge(mergeAdjacentClips(left, right), right.id);
    },
    [onMerge],
  );

  const applyCaption = useCallback(
    (clip: TimelineClip, text: string, startTime: number, endTime: number) => {
      if (!text.trim() || !validateCaptionTiming(startTime, endTime)) {
        throw new Error('Invalid caption text or timing');
      }
      onUpdateCaption({ ...clip, name: text });
    },
    [onUpdateCaption],
  );

  const applyCrop = useCallback(
    (clip: TimelineClip, crop: ClipCrop) => onUpdateCrop({ ...clip, crop }),
    [onUpdateCrop],
  );

  return { trim, split, merge, applyCaption, applyCrop };
}
