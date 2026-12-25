// useTimelineKeyboard - Keyboard navigation for playhead, clip selection, nudge, zoom

import { useCallback, useEffect, useRef } from 'react';
import type { TimelineClip, TimelineTrack } from '@/types/draft';

interface UseTimelineKeyboardOptions {
  clips: TimelineClip[];
  tracks: TimelineTrack[];
  selectedClipIds: string[];
  selectedTrackIds: string[];
  playheadPosition: number;
  duration: number;
  zoomLevel: number;
  onPlayheadSeek: (time: number) => void;
  onPlayheadNudge: (delta: number) => void;
  onClipSelect: (clipId: string, multiSelect?: boolean) => void;
  onClipNudge: (clipId: string, delta: number) => void;
  onClipResize: (clipId: string, newStartTime: number, newEndTime: number) => void;
  onZoomChange: (zoom: number) => void;
  onFitToWidth: (containerWidth: number) => void;
  onPlayPause: () => void;
  onStop: () => void;
  onGoToStart: () => void;
  onGoToEnd: () => void;
  onAddTrack: (type: string) => void;
  onDeleteSelection: () => void;
  onSplitAtPlayhead: () => void;
  onToggleMute: (trackId: string) => void;
  onToggleSolo: (trackId: string) => void;
  onToggleLock: (trackId: string) => void;
  containerWidth?: number;
  isInputFocused?: boolean;
}

const ZOOM_STEP = 0.1;
const PLAYHEAD_NUDGE_SMALL = 1 / 30; // 1 frame at 30fps
const PLAYHEAD_NUDGE_LARGE = 1; // 1 second
const CLIP_NUDGE_SMALL = 1 / 30;
const CLIP_NUDGE_LARGE = 1;

export function useTimelineKeyboard({
  clips,
  tracks,
  selectedClipIds,
  selectedTrackIds,
  playheadPosition,
  duration,
  zoomLevel,
  onPlayheadSeek,
  onPlayheadNudge,
  onClipSelect,
  onClipNudge,
  onClipResize,
  onZoomChange,
  onFitToWidth,
  onPlayPause,
  onStop,
  onGoToStart,
  onGoToEnd,
  onAddTrack,
  onDeleteSelection,
  onSplitAtPlayhead,
  onToggleMute,
  onToggleSolo,
  onToggleLock,
  containerWidth = 1200,
  isInputFocused = false,
}: UseTimelineKeyboardOptions) {
  const shortcutsEnabledRef = useRef(!isInputFocused);

  // Track input focus state
  useEffect(() => {
    const handleFocusIn = () => {
      shortcutsEnabledRef.current = false;
    };
    const handleFocusOut = () => {
      shortcutsEnabledRef.current = true;
    };

    document.addEventListener('focusin', handleFocusIn);
    document.addEventListener('focusout', handleFocusOut);

    return () => {
      document.removeEventListener('focusin', handleFocusIn);
      document.removeEventListener('focusout', handleFocusOut);
    };
  }, []);

  const handleKeyDown = useCallback((e: KeyboardEvent) => {
    // Don't handle shortcuts when typing in inputs
    if (!shortcutsEnabledRef.current) return;
    
    // Allow shortcuts in text inputs only for specific keys
    const target = e.target as HTMLElement;
    const isTextInput = target.tagName === 'INPUT' || target.tagName === 'TEXTAREA' || target.isContentEditable;
    
    if (isTextInput && !['Escape', 'F', '0', '\\'].includes(e.key)) {
      return;
    }

    const isShift = e.shiftKey;
    const isAlt = e.altKey;
    const isCtrl = e.ctrlKey || e.metaKey;

    // Playback controls
    switch (e.key) {
      case ' ':
        // Space - Play/Pause
        if (!isTextInput) {
          e.preventDefault();
          onPlayPause();
        }
        break;
        
      case 'Enter':
        // Enter - Play/Pause (alternative)
        if (!isTextInput && !isCtrl && !isShift && !isAlt) {
          e.preventDefault();
          onPlayPause();
        }
        break;
        
      case 'k':
        // K - Play/Pause (Vim-style)
        if (!isTextInput && !isCtrl && !isShift && !isAlt) {
          e.preventDefault();
          onPlayPause();
        }
        break;

      case 'ArrowLeft':
        // Left arrow - Nudge playhead/clip
        e.preventDefault();
        if (selectedClipIds.length > 0) {
          // Nudge selected clips
          const delta = isShift ? -PLAYHEAD_NUDGE_LARGE : -PLAYHEAD_NUDGE_SMALL;
          if (isAlt) {
            // Resize clip end
            selectedClipIds.forEach(clipId => {
              const clip = clips.find(c => c.id === clipId);
              if (clip) {
                onClipResize(clipId, clip.start_time, clip.end_time + delta);
              }
            });
          } else {
            // Move clip
            selectedClipIds.forEach(clipId => {
              onClipNudge(clipId, delta);
            });
          }
        } else {
          // Nudge playhead
          const delta = isShift ? -PLAYHEAD_NUDGE_LARGE : -PLAYHEAD_NUDGE_SMALL;
          onPlayheadNudge(delta);
        }
        break;

      case 'ArrowRight':
        // Right arrow - Nudge playhead/clip
        e.preventDefault();
        if (selectedClipIds.length > 0) {
          // Nudge selected clips
          const delta = isShift ? PLAYHEAD_NUDGE_LARGE : PLAYHEAD_NUDGE_SMALL;
          if (isAlt) {
            // Resize clip end
            selectedClipIds.forEach(clipId => {
              const clip = clips.find(c => c.id === clipId);
              if (clip) {
                onClipResize(clipId, clip.start_time, clip.end_time + delta);
              }
            });
          } else {
            // Move clip
            selectedClipIds.forEach(clipId => {
              onClipNudge(clipId, delta);
            });
          }
        } else {
          // Nudge playhead
          const delta = isShift ? PLAYHEAD_NUDGE_LARGE : PLAYHEAD_NUDGE_SMALL;
          onPlayheadNudge(delta);
        }
        break;

      case 'ArrowUp':
        // Up arrow - Select previous track/clip
        e.preventDefault();
        if (isShift && selectedClipIds.length > 0) {
          // Extend selection to previous clip
          // Find clip with nearest start time before current
        } else if (selectedTrackIds.length > 0) {
          // Select track above
          const currentTrackIndex = tracks.findIndex(t => t.id === selectedTrackIds[0]);
          if (currentTrackIndex > 0) {
            const prevTrack = tracks[currentTrackIndex - 1];
            onClipSelect(prevTrack.clips?.[0]?.id || '', false);
          }
        }
        break;

      case 'ArrowDown':
        // Down arrow - Select next track/clip
        e.preventDefault();
        if (isShift && selectedClipIds.length > 0) {
          // Extend selection to next clip
        } else if (selectedTrackIds.length > 0) {
          // Select track below
          const currentTrackIndex = tracks.findIndex(t => t.id === selectedTrackIds[0]);
          if (currentTrackIndex < tracks.length - 1) {
            const nextTrack = tracks[currentTrackIndex + 1];
            onClipSelect(nextTrack.clips?.[0]?.id || '', false);
          }
        }
        break;

      case 'Home':
        // Home - Go to start
        e.preventDefault();
        if (isCtrl) {
          onGoToStart();
        } else {
          onPlayheadSeek(0);
        }
        break;

      case 'End':
        // End - Go to end
        e.preventDefault();
        if (isCtrl) {
          onGoToEnd();
        } else {
          onPlayheadSeek(duration);
        }
        break;

      case 'PageUp':
        // Page Up - Jump back 10 seconds
        e.preventDefault();
        onPlayheadSeek(Math.max(0, playheadPosition - 10));
        break;

      case 'PageDown':
        // Page Down - Jump forward 10 seconds
        e.preventDefault();
        onPlayheadSeek(Math.min(duration, playheadPosition + 10));
        break;

      case '+':
      case '=':
        // Plus/Equals - Zoom in
        e.preventDefault();
        onZoomChange(Math.min(10, zoomLevel * 1.2));
        break;

      case '-':
        // Minus - Zoom out
        e.preventDefault();
        onZoomChange(Math.max(0.1, zoomLevel / 1.2));
        break;

      case '0':
        // Zero - Fit to width
        if (!isTextInput) {
          e.preventDefault();
          onFitToWidth(containerWidth);
        }
        break;

      case '\\':
        // Backslash - Reset zoom
        if (!isTextInput) {
          e.preventDefault();
          onZoomChange(1);
        }
        break;

      case 'f':
      case 'F':
        // F - Fullscreen (handled by preview)
        break;

      case 'a':
      case 'A':
        // A - Aspect toggle (handled by preview)
        break;

      case 'm':
      case 'M':
        // M - Toggle mute on selected track
        if (!isTextInput && selectedTrackIds.length > 0) {
          e.preventDefault();
          selectedTrackIds.forEach(trackId => onToggleMute(trackId));
        }
        break;

      case 's':
      case 'S':
        // S - Toggle solo on selected track
        if (!isTextInput && selectedTrackIds.length > 0) {
          e.preventDefault();
          selectedTrackIds.forEach(trackId => onToggleSolo(trackId));
        }
        break;

      case 'l':
      case 'L':
        // L - Toggle lock on selected track
        if (!isTextInput && selectedTrackIds.length > 0) {
          e.preventDefault();
          selectedTrackIds.forEach(trackId => onToggleLock(trackId));
        }
        break;

      case 'Delete':
      case 'Backspace':
        // Delete/Backspace - Delete selected clips
        if (!isTextInput && selectedClipIds.length > 0) {
          e.preventDefault();
          onDeleteSelection();
        }
        break;

      case 'd':
      case 'D':
        // D - Duplicate selected clips
        if (!isTextInput && isCtrl && selectedClipIds.length > 0) {
          e.preventDefault();
          // Duplicate logic would go here
        }
        break;

      case 'c':
      case 'C':
        // C - Copy selected clips
        if (!isTextInput && isCtrl && selectedClipIds.length > 0) {
          e.preventDefault();
          // Copy logic would go here
        }
        break;

      case 'v':
      case 'V':
        // V - Paste clips
        if (!isTextInput && isCtrl) {
          e.preventDefault();
          // Paste logic would go here
        }
        break;

      case 'x':
      case 'X':
        // X - Cut selected clips
        if (!isTextInput && isCtrl && selectedClipIds.length > 0) {
          e.preventDefault();
          // Cut logic would go here
        }
        break;

      case 'z':
      case 'Z':
        // Z - Undo (handled by useUndoRedo)
        if (!isTextInput && isCtrl && !isShift) {
          e.preventDefault();
          // Undo handled globally
        }
        // Shift+Z - Redo
        if (!isTextInput && isCtrl && isShift) {
          e.preventDefault();
          // Redo handled globally
        }
        break;

      case 't':
      case 'T':
        // T - Trim mode / Add track
        if (!isTextInput && isShift) {
          e.preventDefault();
          onAddTrack('video');
        }
        break;

      case 'b':
      case 'B':
        // B - Add B-roll track
        if (!isTextInput && isShift) {
          e.preventDefault();
          onAddTrack('broll');
        }
        break;

      case 'e':
      case 'E':
        // E - Add effects track
        if (!isTextInput && isShift) {
          e.preventDefault();
          onAddTrack('effects');
        }
        break;

      case 'u':
      case 'U':
        // U - Split at playhead
        if (!isTextInput && isShift && selectedClipIds.length > 0) {
          e.preventDefault();
          onSplitAtPlayhead();
        }
        break;

      case 'Tab':
        // Tab - Cycle through clips/tracks
        if (selectedClipIds.length > 0) {
          e.preventDefault();
          const currentIndex = clips.findIndex(c => c.id === selectedClipIds[0]);
          let nextIndex = isShift ? currentIndex - 1 : currentIndex + 1;
          if (nextIndex < 0) nextIndex = clips.length - 1;
          if (nextIndex >= clips.length) nextIndex = 0;
          onClipSelect(clips[nextIndex].id, false);
        }
        break;

      case 'Escape':
        // Escape - Clear selection
        if (selectedClipIds.length > 0 || selectedTrackIds.length > 0) {
          e.preventDefault();
          onClipSelect('', false);
        }
        break;
    }
  }, [
    clips,
    tracks,
    selectedClipIds,
    selectedTrackIds,
    playheadPosition,
    duration,
    zoomLevel,
    onPlayheadSeek,
    onPlayheadNudge,
    onClipSelect,
    onClipNudge,
    onClipResize,
    onZoomChange,
    onFitToWidth,
    onPlayPause,
    onStop,
    onGoToStart,
    onGoToEnd,
    onAddTrack,
    onDeleteSelection,
    onSplitAtPlayhead,
    onToggleMute,
    onToggleSolo,
    onToggleLock,
    containerWidth,
    isInputFocused,
  ]);

  useEffect(() => {
    document.addEventListener('keydown', handleKeyDown);
    return () => document.removeEventListener('keydown', handleKeyDown);
  }, [handleKeyDown]);

  return {
    // Expose for testing
    handleKeyDown,
  };
}

// Keyboard shortcut reference for help overlay
export const TIMELINE_KEYBOARD_SHORTCUTS = {
  playback: [
    { key: 'Space', description: 'Play / Pause' },
    { key: 'K', description: 'Play / Pause' },
    { key: 'Enter', description: 'Play / Pause' },
  ],
  navigation: [
    { key: '← / →', description: 'Nudge playhead (1 frame)' },
    { key: 'Shift+← / →', description: 'Nudge playhead (1 second)' },
    { key: '↑ / ↓', description: 'Select track above / below' },
    { key: 'Home', description: 'Go to start' },
    { key: 'End', description: 'Go to end' },
    { key: 'Page Up / Down', description: 'Jump 10 seconds' },
    { key: 'Ctrl+Home', description: 'Go to absolute start' },
    { key: 'Ctrl+End', description: 'Go to absolute end' },
  ],
  clipEditing: [
    { key: '← / → (clip selected)', description: 'Nudge clip (1 frame)' },
    { key: 'Shift+← / → (clip selected)', description: 'Nudge clip (1 second)' },
    { key: 'Alt+← / → (clip selected)', description: 'Resize clip end (1 frame)' },
    { key: 'Delete / Backspace', description: 'Delete selected clips' },
    { key: 'Ctrl+D', description: 'Duplicate clips' },
    { key: 'Ctrl+C / X / V', description: 'Copy / Cut / Paste clips' },
    { key: 'Shift+U', description: 'Split at playhead' },
    { key: 'Tab / Shift+Tab', description: 'Next / Previous clip' },
    { key: 'Escape', description: 'Clear selection' },
  ],
  trackControls: [
    { key: 'M', description: 'Toggle mute (selected track)' },
    { key: 'S', description: 'Toggle solo (selected track)' },
    { key: 'L', description: 'Toggle lock (selected track)' },
  ],
  zoom: [
    { key: '+ / =', description: 'Zoom in' },
    { key: '-', description: 'Zoom out' },
    { key: '0', description: 'Fit to width' },
    { key: '\\', description: 'Reset zoom (100%)' },
  ],
  tracks: [
    { key: 'Shift+T', description: 'Add video track' },
    { key: 'Shift+B', description: 'Add B-roll track' },
    { key: 'Shift+E', description: 'Add effects track' },
  ],
  general: [
    { key: 'Ctrl+Z', description: 'Undo' },
    { key: 'Ctrl+Shift+Z', description: 'Redo' },
    { key: 'Ctrl+S', description: 'Save (global)' },
  ],
};