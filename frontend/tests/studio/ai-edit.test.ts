import { parseInstructionLocally } from '@/hooks/useAIEdit';

describe('CLIP-007 AI edit allow-list', () => {
  it('parses trim instructions', () => {
    expect(parseInstructionLocally('trim 2 seconds from start')).toEqual({
      operation: 'TrimRange',
      start_ms: 2000,
      end_ms: null,
    });
  });

  it('parses split instructions', () => {
    expect(parseInstructionLocally('split at 00:30')).toEqual({
      operation: 'SplitAt',
      time_ms: 30000,
    });
  });

  it('parses aspect ratio instructions', () => {
    expect(parseInstructionLocally('set aspect ratio to 9:16')).toEqual({
      operation: 'SetAspectRatio',
      aspect_ratio: '9:16',
    });
  });

  it('rejects arbitrary shell or provider instructions', () => {
    expect(parseInstructionLocally('run ffmpeg and publish this clip')).toBeNull();
  });

  it('rejects out-of-range trim, gain, and timecode values', () => {
    expect(parseInstructionLocally('trim 400 seconds from start')).toBeNull();
    expect(parseInstructionLocally('adjust audio gain by 99 dB')).toBeNull();
    expect(parseInstructionLocally('split at 00:99')).toBeNull();
    expect(parseInstructionLocally('add b-roll at 00:99')).toBeNull();
  });
});
