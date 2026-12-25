'use client';

import { useCallback, useEffect, useMemo, useRef, useState } from 'react';

export interface TranscriptSegment {
  id: string;
  start: number;
  end: number;
  text: string;
  speaker?: string;
  confidence?: number;
}

export function useTranscriptSync(
  segments: TranscriptSegment[],
  playheadPosition: number,
  onSeek: (position: number) => void,
) {
  const [query, setQuery] = useState('');
  const [autoScroll, setAutoScroll] = useState(true);
  const activeRef = useRef<HTMLLIElement | null>(null);

  const filteredSegments = useMemo(() => {
    const normalized = query.trim().toLowerCase();
    if (!normalized) return segments;
    return segments.filter(segment =>
      segment.text.toLowerCase().includes(normalized)
      || segment.speaker?.toLowerCase().includes(normalized),
    );
  }, [query, segments]);

  const activeSegmentId = useMemo(() => {
    const active = segments.find(segment =>
      playheadPosition >= segment.start && playheadPosition < segment.end,
    );
    return active?.id ?? null;
  }, [playheadPosition, segments]);

  useEffect(() => {
    if (autoScroll) {
      activeRef.current?.scrollIntoView({ block: 'nearest' });
    }
  }, [activeSegmentId, autoScroll]);

  const seekToSegment = useCallback((segment: TranscriptSegment) => {
    onSeek(segment.start);
  }, [onSeek]);

  const setActiveRef = useCallback((segmentId: string, node: HTMLLIElement | null) => {
    if (segmentId === activeSegmentId) activeRef.current = node;
  }, [activeSegmentId]);

  const highlightText = useCallback((text: string) => {
    const normalized = query.trim();
    if (!normalized) return text;
    const escaped = normalized.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
    return text.replace(new RegExp(`(${escaped})`, 'gi'), '\u0000$1\u0001');
  }, [query]);

  return {
    query,
    setQuery,
    autoScroll,
    setAutoScroll,
    filteredSegments,
    activeSegmentId,
    seekToSegment,
    setActiveRef,
    highlightText,
  };
}
