import { act, renderHook } from '@testing-library/react';
import { useTranscriptSync } from '@/hooks/useTranscriptSync';

const segments = [
  { id: 'segment-1', start: 0, end: 5, text: 'Opening hook', speaker: 'Host' },
  { id: 'segment-2', start: 5, end: 10, text: 'Detailed explanation', speaker: 'Guest' },
];

describe('useTranscriptSync', () => {
  it('seeks preview to a clicked segment', () => {
    const onSeek = jest.fn();
    const { result } = renderHook(() => useTranscriptSync(segments, 0, onSeek));

    act(() => result.current.seekToSegment(segments[1]));
    expect(onSeek).toHaveBeenCalledWith(5);
  });

  it('filters by text and speaker', () => {
    const { result } = renderHook(() => useTranscriptSync(segments, 0, jest.fn()));

    act(() => result.current.setQuery('guest'));
    expect(result.current.filteredSegments).toEqual([segments[1]]);

    act(() => result.current.setQuery('hook'));
    expect(result.current.filteredSegments).toEqual([segments[0]]);
  });

  it('tracks the active segment and supports auto-scroll toggle', () => {
    const { result } = renderHook(() => useTranscriptSync(segments, 6, jest.fn()));

    expect(result.current.activeSegmentId).toBe('segment-2');

    act(() => result.current.setAutoScroll(false));
    expect(result.current.autoScroll).toBe(false);
  });
});
