// Timeline keyboard navigation tests

import React from 'react';
import { render, fireEvent } from '@testing-library/react';
import { useTimelineKeyboard } from '@/hooks/useTimelineKeyboard';
import type { TimelineTrack as TimelineTrackType, TimelineClip as TimelineClipType } from '@/types/draft';

const mockTracks: TimelineTrackType[] = [
  {
    id: 'track-1',
    draft_id: 'draft-1',
    name: 'Video Track 1',
    type: 'video',
    track_index: 0,
    height: 80,
    is_locked: false,
    is_muted: false,
    is_solo: false,
    color: '#3B82F6',
    clips: ['clip-1', 'clip-2'],
    created_at: '2024-01-01T00:00:00Z',
    updated_at: '2024-01-01T00:00:00Z',
  },
  {
    id: 'track-2',
    draft_id: 'draft-1',
    name: 'Audio Track 1',
    type: 'audio',
    track_index: 1,
    height: 60,
    is_locked: false,
    is_muted: false,
    is_solo: false,
    color: '#EF4444',
    clips: ['clip-3'],
    created_at: '2024-01-01T00:00:00Z',
    updated_at: '2024-01-01T00:00:00Z',
  },
];

const mockClips: TimelineClipType[] = [
  {
    id: 'clip-1',
    track_id: 'track-1',
    source_asset_id: 'asset-1',
    name: 'Clip 1',
    start_time: 0,
    end_time: 5,
    source_start_time: 0,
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
    created_at: '2024-01-01T00:00:00Z',
    updated_at: '2024-01-01T00:00:00Z',
  },
  {
    id: 'clip-2',
    track_id: 'track-1',
    source_asset_id: 'asset-2',
    name: 'Clip 2',
    start_time: 6,
    end_time: 10,
    source_start_time: 0,
    source_end_time: 4,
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
    created_at: '2024-01-01T00:00:00Z',
    updated_at: '2024-01-01T00:00:00Z',
  },
  {
    id: 'clip-3',
    track_id: 'track-2',
    source_asset_id: 'asset-3',
    name: 'Audio Clip',
    start_time: 0,
    end_time: 10,
    source_start_time: 0,
    source_end_time: 10,
    media_type: 'audio',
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
    created_at: '2024-01-01T00:00:00Z',
    updated_at: '2024-01-01T00:00:00Z',
  },
];

const defaultCallbacks = {
  onPlayheadSeek: jest.fn(),
  onPlayheadNudge: jest.fn(),
  onClipSelect: jest.fn(),
  onClipNudge: jest.fn(),
  onClipResize: jest.fn(),
  onZoomChange: jest.fn(),
  onFitToWidth: jest.fn(),
  onPlayPause: jest.fn(),
  onStop: jest.fn(),
  onGoToStart: jest.fn(),
  onGoToEnd: jest.fn(),
  onAddTrack: jest.fn(),
  onDeleteSelection: jest.fn(),
  onSplitAtPlayhead: jest.fn(),
  onToggleMute: jest.fn(),
  onToggleSolo: jest.fn(),
  onToggleLock: jest.fn(),
};

function TestComponent(props: any) {
  useTimelineKeyboard({
    clips: mockClips,
    tracks: mockTracks,
    selectedClipIds: [],
    selectedTrackIds: [],
    playheadPosition: 0,
    duration: 60,
    zoomLevel: 1,
    ...props,
  });
  return <div data-testid="test-component" />;
}

const renderWithHook = (props = {}) => {
  const result = render(
    <TestComponent {...defaultCallbacks} {...props} />
  );
  
  // Return the document as event target since hook listens on document
  return {
    ...result,
    eventTarget: document,
  };
};

describe('useTimelineKeyboard', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  describe('Playback controls', () => {
    it('plays/pauses on Space', () => {
      const { eventTarget } = renderWithHook({ isInputFocused: false });
      fireEvent.keyDown(eventTarget, { key: ' ' });
      expect(defaultCallbacks.onPlayPause).toHaveBeenCalled();
    });

    it('plays/pauses on K', () => {
      const { eventTarget } = renderWithHook({ isInputFocused: false });
      fireEvent.keyDown(eventTarget, { key: 'k' });
      expect(defaultCallbacks.onPlayPause).toHaveBeenCalled();
    });

    it('plays/pauses on Enter', () => {
      const { eventTarget } = renderWithHook({ isInputFocused: false });
      fireEvent.keyDown(eventTarget, { key: 'Enter' });
      expect(defaultCallbacks.onPlayPause).toHaveBeenCalled();
    });

    it('does not trigger playback when input is focused', () => {
      const { eventTarget } = renderWithHook({ isInputFocused: true });
      fireEvent.keyDown(eventTarget, { key: ' ' });
      expect(defaultCallbacks.onPlayPause).not.toHaveBeenCalled();
    });
  });

  describe('Playhead navigation', () => {
    it('nudges playhead left on ArrowLeft', () => {
      const { eventTarget } = renderWithHook({ playheadPosition: 5, isInputFocused: false });
      fireEvent.keyDown(eventTarget, { key: 'ArrowLeft' });
      expect(defaultCallbacks.onPlayheadNudge).toHaveBeenCalledWith(-1/30);
    });

    it('nudges playhead right on ArrowRight', () => {
      const { eventTarget } = renderWithHook({ playheadPosition: 5, isInputFocused: false });
      fireEvent.keyDown(eventTarget, { key: 'ArrowRight' });
      expect(defaultCallbacks.onPlayheadNudge).toHaveBeenCalledWith(1/30);
    });

    it('nudges playhead by 1 second with Shift+ArrowLeft', () => {
      const { eventTarget } = renderWithHook({ playheadPosition: 5, isInputFocused: false });
      fireEvent.keyDown(eventTarget, { key: 'ArrowLeft', shiftKey: true });
      expect(defaultCallbacks.onPlayheadNudge).toHaveBeenCalledWith(-1);
    });

    it('nudges playhead by 1 second with Shift+ArrowRight', () => {
      const { eventTarget } = renderWithHook({ playheadPosition: 5, isInputFocused: false });
      fireEvent.keyDown(eventTarget, { key: 'ArrowRight', shiftKey: true });
      expect(defaultCallbacks.onPlayheadNudge).toHaveBeenCalledWith(1);
    });

    it('goes to start on Home', () => {
      const { eventTarget } = renderWithHook({ isInputFocused: false });
      fireEvent.keyDown(eventTarget, { key: 'Home' });
      expect(defaultCallbacks.onPlayheadSeek).toHaveBeenCalledWith(0);
    });

    it('goes to end on End', () => {
      const { eventTarget } = renderWithHook({ duration: 60, isInputFocused: false });
      fireEvent.keyDown(eventTarget, { key: 'End' });
      expect(defaultCallbacks.onPlayheadSeek).toHaveBeenCalledWith(60);
    });

    it('goes to absolute start on Ctrl+Home', () => {
      const { eventTarget } = renderWithHook({ isInputFocused: false });
      fireEvent.keyDown(eventTarget, { key: 'Home', ctrlKey: true });
      expect(defaultCallbacks.onGoToStart).toHaveBeenCalled();
    });

    it('goes to absolute end on Ctrl+End', () => {
      const { eventTarget } = renderWithHook({ duration: 60, isInputFocused: false });
      fireEvent.keyDown(eventTarget, { key: 'End', ctrlKey: true });
      expect(defaultCallbacks.onGoToEnd).toHaveBeenCalled();
    });

    it('jumps back 10 seconds on PageUp', () => {
      const { eventTarget } = renderWithHook({ playheadPosition: 20, isInputFocused: false });
      fireEvent.keyDown(eventTarget, { key: 'PageUp' });
      expect(defaultCallbacks.onPlayheadSeek).toHaveBeenCalledWith(10);
    });

    it('jumps forward 10 seconds on PageDown', () => {
      const { eventTarget } = renderWithHook({ playheadPosition: 20, duration: 60, isInputFocused: false });
      fireEvent.keyDown(eventTarget, { key: 'PageDown' });
      expect(defaultCallbacks.onPlayheadSeek).toHaveBeenCalledWith(30);
    });
  });

  describe('Clip editing', () => {
    it('nudges selected clip left on ArrowLeft', () => {
      const { eventTarget } = renderWithHook({ 
        selectedClipIds: ['clip-1'], 
        isInputFocused: false 
      });
      fireEvent.keyDown(eventTarget, { key: 'ArrowLeft' });
      expect(defaultCallbacks.onClipNudge).toHaveBeenCalledWith('clip-1', -1/30);
    });

    it('nudges selected clip right on ArrowRight', () => {
      const { eventTarget } = renderWithHook({ 
        selectedClipIds: ['clip-1'], 
        isInputFocused: false 
      });
      fireEvent.keyDown(eventTarget, { key: 'ArrowRight' });
      expect(defaultCallbacks.onClipNudge).toHaveBeenCalledWith('clip-1', 1/30);
    });

    it('nudges selected clip by 1 second with Shift', () => {
      const { eventTarget } = renderWithHook({ 
        selectedClipIds: ['clip-1'], 
        isInputFocused: false 
      });
      fireEvent.keyDown(eventTarget, { key: 'ArrowLeft', shiftKey: true });
      expect(defaultCallbacks.onClipNudge).toHaveBeenCalledWith('clip-1', -1);
    });

    it('resizes clip end with Alt+ArrowLeft', () => {
      const { eventTarget } = renderWithHook({ 
        selectedClipIds: ['clip-1'], 
        isInputFocused: false 
      });
      fireEvent.keyDown(eventTarget, { key: 'ArrowLeft', altKey: true });
      expect(defaultCallbacks.onClipResize).toHaveBeenCalledWith('clip-1', 0, 5 - 1/30);
    });

    it('resizes clip end with Alt+ArrowRight', () => {
      const { eventTarget } = renderWithHook({ 
        selectedClipIds: ['clip-1'], 
        isInputFocused: false 
      });
      fireEvent.keyDown(eventTarget, { key: 'ArrowRight', altKey: true });
      expect(defaultCallbacks.onClipResize).toHaveBeenCalledWith('clip-1', 0, 5 + 1/30);
    });

    it('deletes selected clips on Delete', () => {
      const { eventTarget } = renderWithHook({ 
        selectedClipIds: ['clip-1', 'clip-2'], 
        isInputFocused: false 
      });
      fireEvent.keyDown(eventTarget, { key: 'Delete' });
      expect(defaultCallbacks.onDeleteSelection).toHaveBeenCalled();
    });

    it('deletes selected clips on Backspace', () => {
      const { eventTarget } = renderWithHook({ 
        selectedClipIds: ['clip-1'], 
        isInputFocused: false 
      });
      fireEvent.keyDown(eventTarget, { key: 'Backspace' });
      expect(defaultCallbacks.onDeleteSelection).toHaveBeenCalled();
    });

    it('does not delete when input is focused', () => {
      const { eventTarget } = renderWithHook({ 
        selectedClipIds: ['clip-1'], 
        isInputFocused: true 
      });
      fireEvent.keyDown(eventTarget, { key: 'Delete' });
      expect(defaultCallbacks.onDeleteSelection).not.toHaveBeenCalled();
    });
  });

  describe('Track controls', () => {
    it('toggles mute on M key', () => {
      const { eventTarget } = renderWithHook({ 
        selectedTrackIds: ['track-1'], 
        isInputFocused: false 
      });
      fireEvent.keyDown(eventTarget, { key: 'm' });
      expect(defaultCallbacks.onToggleMute).toHaveBeenCalledWith('track-1');
    });

    it('toggles solo on S key', () => {
      const { eventTarget } = renderWithHook({ 
        selectedTrackIds: ['track-1'], 
        isInputFocused: false 
      });
      fireEvent.keyDown(eventTarget, { key: 's' });
      expect(defaultCallbacks.onToggleSolo).toHaveBeenCalledWith('track-1');
    });

    it('toggles lock on L key', () => {
      const { eventTarget } = renderWithHook({ 
        selectedTrackIds: ['track-1'], 
        isInputFocused: false 
      });
      fireEvent.keyDown(eventTarget, { key: 'l' });
      expect(defaultCallbacks.onToggleLock).toHaveBeenCalledWith('track-1');
    });

    it('does not toggle track controls when input focused', () => {
      const { eventTarget } = renderWithHook({ 
        selectedTrackIds: ['track-1'], 
        isInputFocused: true 
      });
      fireEvent.keyDown(eventTarget, { key: 'm' });
      expect(defaultCallbacks.onToggleMute).not.toHaveBeenCalled();
    });
  });

  describe('Zoom controls', () => {
    it('zooms in on = key', () => {
      const { eventTarget } = renderWithHook({ zoomLevel: 1, isInputFocused: false });
      fireEvent.keyDown(eventTarget, { key: '=' });
      expect(defaultCallbacks.onZoomChange).toHaveBeenCalledWith(1.2);
    });

    it('zooms in on + key', () => {
      const { eventTarget } = renderWithHook({ zoomLevel: 1, isInputFocused: false });
      fireEvent.keyDown(eventTarget, { key: '+' });
      expect(defaultCallbacks.onZoomChange).toHaveBeenCalledWith(1.2);
    });

    it('zooms out on - key', () => {
      const { eventTarget } = renderWithHook({ zoomLevel: 1, isInputFocused: false });
      fireEvent.keyDown(eventTarget, { key: '-' });
      expect(defaultCallbacks.onZoomChange).toHaveBeenCalledWith(0.8333333333333334);
    });

    it('fits to width on 0 key', () => {
      const { eventTarget } = renderWithHook({ isInputFocused: false });
      fireEvent.keyDown(eventTarget, { key: '0' });
      expect(defaultCallbacks.onFitToWidth).toHaveBeenCalledWith(1200);
    });

    it('resets zoom on \ key', () => {
      const { eventTarget } = renderWithHook({ zoomLevel: 2, isInputFocused: false });
      fireEvent.keyDown(eventTarget, { key: '\\' });
      expect(defaultCallbacks.onZoomChange).toHaveBeenCalledWith(1);
    });
  });

  describe('Track management', () => {
    it('adds video track on Shift+T', () => {
      const { eventTarget } = renderWithHook({ isInputFocused: false });
      fireEvent.keyDown(eventTarget, { key: 'T', shiftKey: true });
      expect(defaultCallbacks.onAddTrack).toHaveBeenCalledWith('video');
    });

    it('adds B-roll track on Shift+B', () => {
      const { eventTarget } = renderWithHook({ isInputFocused: false });
      fireEvent.keyDown(eventTarget, { key: 'B', shiftKey: true });
      expect(defaultCallbacks.onAddTrack).toHaveBeenCalledWith('broll');
    });

    it('adds effects track on Shift+E', () => {
      const { eventTarget } = renderWithHook({ isInputFocused: false });
      fireEvent.keyDown(eventTarget, { key: 'E', shiftKey: true });
      expect(defaultCallbacks.onAddTrack).toHaveBeenCalledWith('effects');
    });
  });

  describe('Clip operations', () => {
    it('splits at playhead on Shift+U', () => {
      const { eventTarget } = renderWithHook({ 
        selectedClipIds: ['clip-1'], 
        isInputFocused: false 
      });
      fireEvent.keyDown(eventTarget, { key: 'U', shiftKey: true });
      expect(defaultCallbacks.onSplitAtPlayhead).toHaveBeenCalled();
    });

    it('does not split when no clip selected', () => {
      const { eventTarget } = renderWithHook({ 
        selectedClipIds: [], 
        isInputFocused: false 
      });
      fireEvent.keyDown(eventTarget, { key: 'U', shiftKey: true });
      expect(defaultCallbacks.onSplitAtPlayhead).not.toHaveBeenCalled();
    });
  });

  describe('Selection', () => {
    it('clears selection on Escape', () => {
      const { eventTarget } = renderWithHook({ 
        selectedClipIds: ['clip-1'], 
        isInputFocused: false 
      });
      fireEvent.keyDown(eventTarget, { key: 'Escape' });
      expect(defaultCallbacks.onClipSelect).toHaveBeenCalledWith('', false);
    });

    it('cycles through clips on Tab', () => {
      const { eventTarget } = renderWithHook({ 
        selectedClipIds: ['clip-1'], 
        isInputFocused: false 
      });
      fireEvent.keyDown(eventTarget, { key: 'Tab' });
      expect(defaultCallbacks.onClipSelect).toHaveBeenCalledWith('clip-2', false);
    });

    it('cycles backwards on Shift+Tab', () => {
      const { eventTarget } = renderWithHook({ 
        selectedClipIds: ['clip-2'], 
        isInputFocused: false 
      });
      fireEvent.keyDown(eventTarget, { key: 'Tab', shiftKey: true });
      expect(defaultCallbacks.onClipSelect).toHaveBeenCalledWith('clip-1', false);
    });
  });

  describe('Copy/Paste/Undo', () => {
    it('does not interfere with Ctrl+C/V/X/Z shortcuts', () => {
      const { eventTarget } = renderWithHook({ 
        selectedClipIds: ['clip-1'], 
        isInputFocused: false 
      });
      
      // These are handled globally, not in timeline keyboard
      fireEvent.keyDown(eventTarget, { key: 'c', ctrlKey: true });
      fireEvent.keyDown(eventTarget, { key: 'v', ctrlKey: true });
      fireEvent.keyDown(eventTarget, { key: 'x', ctrlKey: true });
      fireEvent.keyDown(eventTarget, { key: 'z', ctrlKey: true });
      fireEvent.keyDown(eventTarget, { key: 'z', ctrlKey: true, shiftKey: true });
      
      // Should not call timeline-specific handlers
      expect(defaultCallbacks.onClipNudge).not.toHaveBeenCalled();
      expect(defaultCallbacks.onClipResize).not.toHaveBeenCalled();
    });
  });
});