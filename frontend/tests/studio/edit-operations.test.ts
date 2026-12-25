import {
  applyCropPreset,
  mergeAdjacentClips,
  splitClip,
  trimClip,
  validateCaptionTiming,
} from '@/hooks/useEditOperations';
import type { TimelineClip } from '@/types/draft';

const clip: TimelineClip = {
  id: 'clip-1',
  track_id: 'track-1',
  source_asset_id: 'asset-1',
  name: 'Clip',
  start_time: 1,
  end_time: 5,
  source_start_time: 1,
  source_end_time: 5,
  media_type: 'video',
  volume: 1,
  opacity: 1,
  transform: {
    position: { x: 0, y: 0 },
    scale: { x: 1, y: 1 },
    rotation: 0,
    anchor_point: { x: 0.5, y: 0.5 },
    opacity: 1,
  },
  effects: [],
  crop: { top: 0, right: 0, bottom: 0, left: 0 },
  locked: false,
  created_at: '2026-12-22T00:00:00Z',
  updated_at: '2026-12-22T00:00:00Z',
};

describe('CLIP-004 edit operations', () => {
  it('trims a clip with numeric bounds', () => {
    expect(trimClip(clip, 2, 4)).toMatchObject({ start_time: 2, end_time: 4 });
  });

  it('rejects invalid trim bounds', () => {
    expect(() => trimClip(clip, 5, 5)).toThrow('Invalid trim bounds');
  });

  it('splits a clip at the playhead', () => {
    const [left, right] = splitClip(clip, 3);
    expect(left.end_time).toBe(3);
    expect(right.start_time).toBe(3);
  });

  it('rejects split outside clip bounds', () => {
    expect(() => splitClip(clip, 5)).toThrow('Split time must be inside');
  });

  it('merges adjacent clips from the same source', () => {
    const right = { ...clip, id: 'clip-2', start_time: 5, end_time: 7, source_start_time: 5, source_end_time: 7 };
    const merged = mergeAdjacentClips({ ...clip, end_time: 5 }, right);
    expect(merged.start_time).toBe(1);
    expect(merged.end_time).toBe(7);
  });

  it('rejects merge for non-adjacent clips', () => {
    expect(() => mergeAdjacentClips(clip, { ...clip, id: 'clip-2', start_time: 6, end_time: 8 }))
      .toThrow('Merge clips must be adjacent');
  });

  it('rejects merge for source-noncontiguous clips', () => {
    expect(() => mergeAdjacentClips(
      { ...clip, end_time: 5, source_end_time: 5 },
      { ...clip, id: 'clip-2', start_time: 5, end_time: 7, source_start_time: 6, source_end_time: 8 },
    )).toThrow('contiguous source bounds');
  });

  it('validates caption timing', () => {
    expect(validateCaptionTiming(1, 3)).toBe(true);
    expect(validateCaptionTiming(3, 3)).toBe(false);
  });

  it('applies platform-safe crop presets', () => {
    expect(applyCropPreset('9:16')).toEqual({ top: 5, right: 5, bottom: 5, left: 5 });
    expect(applyCropPreset('1:1')).toEqual({ top: 10, right: 10, bottom: 10, left: 10 });
  });
});
