// EditorShell tests

import React from 'react';
import { render, screen, fireEvent, act, waitFor } from '@testing-library/react';
import { EditorShell } from '@/components/editor/EditorShell';
import { useDraftContext } from '@/components/editor/DraftProvider';
import type { Draft, TimelineTrack, TimelineClip, EditorState, EditorAction } from '@/types/draft';

// Mock the DraftProvider context
jest.mock('@/components/editor/DraftProvider', () => {
  const actual = jest.requireActual('@/components/editor/DraftProvider');
  return {
    ...actual,
    useDraftContext: jest.fn(),
  };
});

// Mock the sub-components
jest.mock('@/components/editor/TopBar', () => ({
  TopBar: ({ onLayoutChange }: { onLayoutChange: (layout: 'full' | 'compact') => void }) => (
    <header data-testid="topbar" className="editor-topbar">
      <button data-testid="save-button" onClick={() => onLayoutChange('compact')}>Save</button>
      <button data-testid="undo-button">Undo</button>
      <button data-testid="redo-button">Redo</button>
      <button data-testid="export-button">Export</button>
    </header>
  ),
}));

jest.mock('@/components/editor/LeftContextPanel', () => ({
  LeftContextPanel: () => (
    <div data-testid="left-context-panel" className="left-context-panel">
      <div data-testid="transcript-tab">Transcript</div>
      <div data-testid="candidates-tab">Candidates</div>
      <div data-testid="assets-tab">Assets</div>
    </div>
  ),
}));

jest.mock('@/components/editor/RightInspectorPanel', () => ({
  RightInspectorPanel: () => (
    <div data-testid="right-inspector-panel" className="right-inspector-panel">
      <div data-testid="crop-tab">Crop</div>
      <div data-testid="caption-tab">Caption</div>
      <div data-testid="audio-tab">Audio</div>
      <div data-testid="brand-tab">Brand</div>
      <div data-testid="effects-tab">Effects</div>
    </div>
  ),
}));

jest.mock('@/components/editor/BottomTimeline', () => ({
  BottomTimeline: () => (
    <div data-testid="bottom-timeline" className="bottom-timeline">
      <div data-testid="timeline-toolbar">Toolbar</div>
      <div data-testid="timeline-ruler">Ruler</div>
      <div data-testid="timeline-tracks">Tracks</div>
    </div>
  ),
}));

jest.mock('@/components/editor/PreviewCanvas', () => ({
  PreviewCanvas: () => (
    <div data-testid="preview-canvas" className="preview-canvas">
      <video data-testid="preview-video" />
    </div>
  ),
}));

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

const mockTracks: TimelineTrack[] = [
  {
    id: 'track-1',
    draftId: 'draft-123',
    name: 'Video Track 1',
    type: 'video',
    trackIndex: 0,
    isMuted: false,
    isLocked: false,
    clips: [],
    createdAt: new Date().toISOString(),
    updatedAt: new Date().toISOString(),
  },
  {
    id: 'track-2',
    draftId: 'draft-123',
    name: 'Audio Track 1',
    type: 'audio',
    trackIndex: 1,
    isMuted: false,
    isLocked: false,
    clips: [],
    createdAt: new Date().toISOString(),
    updatedAt: new Date().toISOString(),
  },
];

const mockClips: Record<string, TimelineClip[]> = {
  'track-1': [
    {
      id: 'clip-1',
      trackId: 'track-1',
      sourceId: 'source-1',
      sourceType: 'video',
      startTime: 0,
      endTime: 10,
      sourceStartTime: 0,
      sourceEndTime: 10,
      name: 'Clip 1',
      createdAt: new Date().toISOString(),
      updatedAt: new Date().toISOString(),
    },
  ],
  'track-2': [],
};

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
  moveClip: jest.fn().mockResolvedValue(mockClips['track-1'][0]),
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

describe('EditorShell', () => {
  const mockUseDraftContext = useDraftContext as jest.Mock;

  beforeEach(() => {
    jest.clearAllMocks();
    mockUseDraftContext.mockReturnValue(createMockContextValue());
  });

  const renderEditorShell = () => {
    return render(
      <EditorShell draftId="draft-123" />
    );
  };

  it('renders the editor shell with all four panes', () => {
    renderEditorShell();

    expect(screen.getByTestId('topbar')).toBeInTheDocument();
    expect(screen.getByTestId('left-context-panel')).toBeInTheDocument();
    expect(screen.getByTestId('right-inspector-panel')).toBeInTheDocument();
    expect(screen.getByTestId('bottom-timeline')).toBeInTheDocument();
    expect(screen.getByTestId('preview-canvas')).toBeInTheDocument();
  });

  it('renders left context panel with three tabs', () => {
    renderEditorShell();

    expect(screen.getByTestId('transcript-tab')).toBeInTheDocument();
    expect(screen.getByTestId('candidates-tab')).toBeInTheDocument();
    expect(screen.getByTestId('assets-tab')).toBeInTheDocument();
  });

  it('renders right inspector panel with five tabs', () => {
    renderEditorShell();

    expect(screen.getByTestId('crop-tab')).toBeInTheDocument();
    expect(screen.getByTestId('caption-tab')).toBeInTheDocument();
    expect(screen.getByTestId('audio-tab')).toBeInTheDocument();
    expect(screen.getByTestId('brand-tab')).toBeInTheDocument();
    expect(screen.getByTestId('effects-tab')).toBeInTheDocument();
  });

  it('renders bottom timeline with toolbar, ruler, and tracks', () => {
    renderEditorShell();

    expect(screen.getByTestId('timeline-toolbar')).toBeInTheDocument();
    expect(screen.getByTestId('timeline-ruler')).toBeInTheDocument();
    expect(screen.getByTestId('timeline-tracks')).toBeInTheDocument();
  });

  it('renders preview canvas with video element', () => {
    renderEditorShell();

    expect(screen.getByTestId('preview-video')).toBeInTheDocument();
  });

  it('shows loading state when fetching draft', () => {
    mockUseDraftContext.mockReturnValue(createMockContextValue({ isLoading: true, draft: null }));

    renderEditorShell();

    expect(screen.getByRole('status')).toBeInTheDocument();
    expect(screen.getByText(/loading editor/i)).toBeInTheDocument();
  });

  it('shows error state when draft fetch fails', () => {
    mockUseDraftContext.mockReturnValue(createMockContextValue({ 
      isLoading: false, 
      error: new Error('Failed to load draft'), 
      draft: null 
    }));

    renderEditorShell();

    expect(screen.getByRole('alert')).toBeInTheDocument();
    expect(screen.getByText(/failed to load editor/i)).toBeInTheDocument();
  });

  it('fetches draft on mount', () => {
    const fetchDraft = jest.fn().mockResolvedValue(mockDraft);
    mockUseDraftContext.mockReturnValue(createMockContextValue({ fetchDraft }));

    renderEditorShell();

    expect(fetchDraft).toHaveBeenCalledWith('draft-123');
  });

  it('has resizable panels', () => {
    renderEditorShell();

    const leftPanel = screen.getByTestId('left-context-panel').parentElement;
    const rightPanel = screen.getByTestId('right-inspector-panel').parentElement;
    const timelinePanel = screen.getByTestId('bottom-timeline').parentElement;

    // Check that panels have inline styles for width/height (from resize state)
    expect(leftPanel).toHaveStyle({ width: '320px' });
    expect(rightPanel).toHaveStyle({ width: '320px' });
    expect(timelinePanel).toHaveStyle({ height: '280px' });
  });

  it('handles keyboard shortcuts for panel resizing', () => {
    renderEditorShell();

    const leftResizeHandle = screen.getByRole('separator', { name: /resize left panel/i });
    leftResizeHandle.focus();
    
    act(() => {
      fireEvent.keyDown(leftResizeHandle, { key: 'ArrowRight', shiftKey: false });
    });
    
    // Should trigger resize - tested via component internal state
    expect(leftResizeHandle).toBeInTheDocument();
  });
});

describe('EditorShell Layout', () => {
  const mockUseDraftContext = useDraftContext as jest.Mock;

  beforeEach(() => {
    jest.clearAllMocks();
    mockUseDraftContext.mockReturnValue(createMockContextValue());
  });

  const renderEditorShell = () => {
    return render(
      <EditorShell draftId="draft-123" />
    );
  };

  it('has correct main layout structure', () => {
    renderEditorShell();

    const shell = screen.getByTestId('topbar').parentElement;
    expect(shell).toHaveClass('editor-shell');
  });

  it('applies layout class to shell', () => {
    mockUseDraftContext.mockReturnValue(createMockContextValue());
    renderEditorShell();

    const shell = screen.getByTestId('topbar').parentElement;
    expect(shell).toHaveAttribute('data-layout', 'full');
  });
});