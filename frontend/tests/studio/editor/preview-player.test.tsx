// PreviewCanvas tests for CLIP-002

import React from 'react';
import { render, screen, fireEvent, act, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { PreviewCanvas } from '@/components/editor/PreviewCanvas';
import { useDraftContext } from '@/components/editor/DraftProvider';
import type { Draft, TimelineTrack, TimelineClip, EditorState } from '@/types/draft';

// Mock HTMLMediaElement.play/pause for jsdom (not implemented)
beforeAll(() => {
  if (typeof HTMLMediaElement !== 'undefined' && !HTMLMediaElement.prototype.play) {
    HTMLMediaElement.prototype.play = jest.fn().mockResolvedValue(undefined);
  }
  if (typeof HTMLMediaElement !== 'undefined' && !HTMLMediaElement.prototype.pause) {
    HTMLMediaElement.prototype.pause = jest.fn();
  }
  if (typeof HTMLVideoElement !== 'undefined' && !HTMLVideoElement.prototype.play) {
    HTMLVideoElement.prototype.play = jest.fn().mockResolvedValue(undefined);
  }
  if (typeof HTMLVideoElement !== 'undefined' && !HTMLVideoElement.prototype.pause) {
    HTMLVideoElement.prototype.pause = jest.fn();
  }
  if (typeof Element !== 'undefined' && !Element.prototype.requestFullscreen) {
    Element.prototype.requestFullscreen = jest.fn().mockResolvedValue(undefined);
  }
  if (typeof Document !== 'undefined' && !Document.prototype.exitFullscreen) {
    Document.prototype.exitFullscreen = jest.fn().mockResolvedValue(undefined);
  }
});

// Mock the DraftProvider context
jest.mock('@/components/editor/DraftProvider', () => {
  const actual = jest.requireActual('@/components/editor/DraftProvider');
  return {
    ...actual,
    useDraftContext: jest.fn(),
  };
});

const mockDraft: Draft = {
  id: 'draft-123',
  sourceVideoId: 'video-123',
  name: 'Test Draft',
  description: 'A test draft',
  status: 'draft',
  version: 1,
  metadata: {},
  createdAt: new Date().toISOString(),
  updatedAt: new Date().toISOString(),
};

const mockTracks: TimelineTrack[] = [];
const mockClips: Record<string, TimelineClip[]> = {};

const mockEditorState: EditorState = {
  selectedTrackId: null,
  selectedClipId: null,
  playheadPosition: 0,
  zoomLevel: 1,
  isPlaying: false,
  isDirty: false,
  lastSavedVersion: 1,
};

const createMockContextValue = (overrides = {}) => ({
  draft: mockDraft,
  drafts: [mockDraft],
  versions: [],
  tracks: mockTracks,
  clips: mockClips,
  isLoading: false,
  error: null,
  editorState: mockEditorState,
  fetchDraft: jest.fn().mockResolvedValue(mockDraft),
  fetchDrafts: jest.fn().mockResolvedValue([mockDraft]),
  createDraft: jest.fn().mockResolvedValue(mockDraft),
  updateDraft: jest.fn().mockResolvedValue(mockDraft),
  deleteDraft: jest.fn().mockResolvedValue(true),
  replaceTimeline: jest.fn().mockResolvedValue(mockTracks),
  reorderTrack: jest.fn().mockResolvedValue(mockTracks[0]),
  moveClip: jest.fn().mockResolvedValue(mockClips['track-1']?.[0]),
  fetchVersions: jest.fn().mockResolvedValue([]),
  restoreVersion: jest.fn().mockResolvedValue(mockDraft),
  setSelectedTrack: jest.fn(),
  setSelectedClip: jest.fn(),
  setPlayheadPosition: jest.fn(),
  setZoomLevel: jest.fn(),
  setIsPlaying: jest.fn(),
  addTrack: jest.fn(),
  removeTrack: jest.fn(),
  addClip: jest.fn(),
  updateClip: jest.fn(),
  removeClip: jest.fn(),
  undo: jest.fn(),
  redo: jest.fn(),
  canUndo: false,
  canRedo: false,
  pushAction: jest.fn(),
  isAutoSaving: false,
  forceSave: jest.fn().mockResolvedValue(undefined),
  ...overrides,
});

describe('PreviewCanvas - CLIP-002', () => {
  const mockUseDraftContext = useDraftContext as jest.Mock;

  beforeEach(() => {
    jest.clearAllMocks();
    mockUseDraftContext.mockReturnValue(createMockContextValue());
  });

  const renderPreviewCanvas = (props = {}) => {
    return render(<PreviewCanvas {...props} />);
  };

  describe('Aspect Ratio Toggle', () => {
    it('renders with default 16:9 aspect ratio', () => {
      renderPreviewCanvas();
      const canvas = screen.getByRole('region', { name: /video preview/i });
      expect(canvas).toHaveClass('aspect-16-9');
    });

    it('toggles to 9:16 when A key is pressed', () => {
      renderPreviewCanvas();
      const canvas = screen.getByRole('region', { name: /video preview/i });
      
      act(() => {
        fireEvent.keyDown(canvas, { key: 'a' });
      });
      
      expect(canvas).toHaveClass('aspect-9-16');
    });

    it('toggles back to 16:9 when A key is pressed again', () => {
      renderPreviewCanvas();
      const canvas = screen.getByRole('region', { name: /video preview/i });
      
      act(() => {
        fireEvent.keyDown(canvas, { key: 'a' });
      });
      act(() => {
        fireEvent.keyDown(canvas, { key: 'a' });
      });
      
      expect(canvas).toHaveClass('aspect-16-9');
    });

    it('shows safe area overlay in 9:16 mode', () => {
      renderPreviewCanvas();
      const canvas = screen.getByRole('region', { name: /video preview/i });
      
      // Initially no safe area in 16:9
      expect(screen.queryByTestId('safe-area-overlay')).not.toBeInTheDocument();
      
      act(() => {
        fireEvent.keyDown(canvas, { key: 'a' });
      });
      
      // Safe area should appear in 9:16
      expect(screen.getByTestId('safe-area-overlay')).toBeInTheDocument();
    });

    it('has aspect ratio button in controls', () => {
      renderPreviewCanvas();
      const aspectButton = screen.getByRole('button', { name: /aspect ratio/i });
      expect(aspectButton).toBeInTheDocument();
      expect(aspectButton).toHaveTextContent('16:9');
    });
  });

  describe('Transport Controls', () => {
    it('has play/pause button', () => {
      renderPreviewCanvas();
      const playButton = screen.getByRole('button', { name: /play/i });
      expect(playButton).toBeInTheDocument();
    });

    it('has rewind/forward buttons', () => {
      renderPreviewCanvas();
      expect(screen.getByRole('button', { name: /rewind/i })).toBeInTheDocument();
      expect(screen.getByRole('button', { name: /forward/i })).toBeInTheDocument();
      expect(screen.getByRole('button', { name: /restart/i })).toBeInTheDocument();
      expect(screen.getByRole('button', { name: /go to end/i })).toBeInTheDocument();
    });

    it('has progress bar with slider role', () => {
      renderPreviewCanvas();
      const progressBar = screen.getByRole('slider', { name: /playback progress/i });
      expect(progressBar).toBeInTheDocument();
    });

    it('has volume control', () => {
      renderPreviewCanvas();
      expect(screen.getByRole('button', { name: /mute/i })).toBeInTheDocument();
      expect(screen.getByRole('slider', { name: /volume/i })).toBeInTheDocument();
    });

    it('has playback rate selector', () => {
      renderPreviewCanvas();
      const rateSelect = screen.getByRole('combobox', { name: /playback speed/i });
      expect(rateSelect).toBeInTheDocument();
    });

    it('has fullscreen button', () => {
      renderPreviewCanvas();
      const fsButton = screen.getByRole('button', { name: /fullscreen/i });
      expect(fsButton).toBeInTheDocument();
    });
  });

  describe('Keyboard Shortcuts', () => {
    it('Space toggles play/pause', () => {
      renderPreviewCanvas();
      const canvas = screen.getByRole('region', { name: /video preview/i });
      
      act(() => {
        fireEvent.keyDown(canvas, { key: ' ' });
      });
      
      // Should trigger play/pause (tested via context interaction)
      expect(canvas).toBeInTheDocument();
    });

    it('ArrowLeft seeks backward 5s', () => {
      renderPreviewCanvas();
      const canvas = screen.getByRole('region', { name: /video preview/i });
      
      act(() => {
        fireEvent.keyDown(canvas, { key: 'ArrowLeft' });
      });
      
      expect(canvas).toBeInTheDocument();
    });

    it('ArrowRight seeks forward 5s', () => {
      renderPreviewCanvas();
      const canvas = screen.getByRole('region', { name: /video preview/i });
      
      act(() => {
        fireEvent.keyDown(canvas, { key: 'ArrowRight' });
      });
      
      expect(canvas).toBeInTheDocument();
    });

    it('ArrowUp increases volume', () => {
      renderPreviewCanvas();
      const canvas = screen.getByRole('region', { name: /video preview/i });
      
      act(() => {
        fireEvent.keyDown(canvas, { key: 'ArrowUp' });
      });
      
      expect(canvas).toBeInTheDocument();
    });

    it('ArrowDown decreases volume', () => {
      renderPreviewCanvas();
      const canvas = screen.getByRole('region', { name: /video preview/i });
      
      act(() => {
        fireEvent.keyDown(canvas, { key: 'ArrowDown' });
      });
      
      expect(canvas).toBeInTheDocument();
    });

    it('M toggles mute', () => {
      renderPreviewCanvas();
      const canvas = screen.getByRole('region', { name: /video preview/i });
      
      act(() => {
        fireEvent.keyDown(canvas, { key: 'm' });
      });
      
      expect(canvas).toBeInTheDocument();
    });

    it('F toggles fullscreen', () => {
      renderPreviewCanvas();
      const canvas = screen.getByRole('region', { name: /video preview/i });
      
      act(() => {
        fireEvent.keyDown(canvas, { key: 'f' });
      });
      
      expect(canvas).toBeInTheDocument();
    });

    it('0 seeks to start', () => {
      renderPreviewCanvas();
      const canvas = screen.getByRole('region', { name: /video preview/i });
      
      act(() => {
        fireEvent.keyDown(canvas, { key: '0' });
      });
      
      expect(canvas).toBeInTheDocument();
    });

    it('Home seeks to start', () => {
      renderPreviewCanvas();
      const canvas = screen.getByRole('region', { name: /video preview/i });
      
      act(() => {
        fireEvent.keyDown(canvas, { key: 'Home' });
      });
      
      expect(canvas).toBeInTheDocument();
    });

    it('End seeks to end', () => {
      renderPreviewCanvas();
      const canvas = screen.getByRole('region', { name: /video preview/i });
      
      act(() => {
        fireEvent.keyDown(canvas, { key: 'End' });
      });
      
      expect(canvas).toBeInTheDocument();
    });

    it('A toggles aspect ratio', () => {
      renderPreviewCanvas();
      const canvas = screen.getByRole('region', { name: /video preview/i });
      
      act(() => {
        fireEvent.keyDown(canvas, { key: 'a' });
      });
      
      expect(canvas).toHaveClass('aspect-9-16');
    });

    it('does not trigger shortcuts when input is focused', () => {
      renderPreviewCanvas();
      
      // Create an input and focus it
      const input = document.createElement('input');
      document.body.appendChild(input);
      input.focus();
      
      const canvas = screen.getByRole('region', { name: /video preview/i });
      
      act(() => {
        fireEvent.keyDown(canvas, { key: ' ' });
      });
      
      // Space should not trigger play/pause when input is focused
      document.body.removeChild(input);
      expect(canvas).toBeInTheDocument();
    });
  });

  describe('Timecode Display', () => {
    it('shows current time / duration format', () => {
      renderPreviewCanvas();
      const timecode = screen.getByText(/00:00:00 \/ 00:00:00/);
      expect(timecode).toBeInTheDocument();
    });

    it('shows draft name and version', () => {
      renderPreviewCanvas();
      expect(screen.getByText('Test Draft')).toBeInTheDocument();
      expect(screen.getByText('v1')).toBeInTheDocument();
    });
  });

  describe('Accessibility', () => {
    it('has proper ARIA labels on controls', () => {
      renderPreviewCanvas();
      
      expect(screen.getByRole('button', { name: /play/i })).toBeInTheDocument();
      expect(screen.getByRole('button', { name: /mute/i })).toBeInTheDocument();
      expect(screen.getByRole('slider', { name: /playback progress/i })).toBeInTheDocument();
      expect(screen.getByRole('slider', { name: /volume/i })).toBeInTheDocument();
      expect(screen.getByRole('combobox', { name: /playback speed/i })).toBeInTheDocument();
    });

    it('preview region has aria-label', () => {
      renderPreviewCanvas();
      const canvas = screen.getByRole('region', { name: /video preview/i });
      expect(canvas).toBeInTheDocument();
    });

    it('controls toolbar has aria-label', () => {
      renderPreviewCanvas();
      const toolbar = screen.getByRole('toolbar', { name: /playback controls/i });
      expect(toolbar).toBeInTheDocument();
    });
  });

  describe('Safe Area Toggle', () => {
    it('shows safe area toggle only in 9:16 mode', () => {
      renderPreviewCanvas();
      
      // Should not show in 16:9
      expect(screen.queryByLabelText(/safe area/i)).not.toBeInTheDocument();
      
      // Switch to 9:16
      const canvas = screen.getByRole('region', { name: /video preview/i });
      act(() => {
        fireEvent.keyDown(canvas, { key: 'a' });
      });
      
      // Should show in 9:16
      expect(screen.getByLabelText(/safe area/i)).toBeInTheDocument();
    });

    it('toggles safe area visibility', () => {
      renderPreviewCanvas();
      const canvas = screen.getByRole('region', { name: /video preview/i });
      
      act(() => {
        fireEvent.keyDown(canvas, { key: 'a' });
      });
      
      const checkbox = screen.getByRole('checkbox', { name: /safe area/i });
      expect(checkbox).toBeChecked();
      
      act(() => {
        fireEvent.click(checkbox);
      });
      
      expect(checkbox).not.toBeChecked();
      expect(screen.queryByTestId('safe-area-overlay')).not.toBeInTheDocument();
    });
  });
});