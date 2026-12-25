// TimelineTrack tests

import React from 'react';
import { render, screen, fireEvent } from '@testing-library/react';
import { DndContext, DragOverlay } from '@dnd-kit/core';
import { TimelineTrack } from '@/components/editor/TimelineTrack';
import type { TimelineTrack as TimelineTrackType, TimelineClip as TimelineClipType } from '@/types/draft';

const mockTrack: TimelineTrackType = {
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
  clips: [],
  created_at: '2024-01-01T00:00:00Z',
  updated_at: '2024-01-01T00:00:00Z',
};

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
];

const defaultProps = {
  track: mockTrack,
  clips: mockClips,
  zoomLevel: 1,
  duration: 60,
  playheadPosition: 0,
  isPlaying: false,
  selectedClipIds: [],
  selectedTrackIds: [],
  onClipSelect: jest.fn(),
  onClipDragStart: jest.fn(),
  onClipDragEnd: jest.fn(),
  onClipResize: jest.fn(),
  onTrackMuteToggle: jest.fn(),
  onTrackSoloToggle: jest.fn(),
  onTrackLockToggle: jest.fn(),
  onTrackHeightChange: jest.fn(),
  onTrackRemove: jest.fn(),
  onAddClip: jest.fn(),
  onSeek: jest.fn(),
  onTrackDragStart: jest.fn(),
  onTrackDragEnd: jest.fn(),
};

// Wrapper to provide DndContext for dnd-kit hooks
const renderWithDndContext = (props = {}) => {
  return render(
    <DndContext collisionDetection={null}>
      <TimelineTrack {...defaultProps} {...props} />
      <DragOverlay />
    </DndContext>
  );
};

describe('TimelineTrack', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('renders track header with track name', () => {
    renderWithDndContext();
    expect(screen.getByDisplayValue('Video Track 1')).toBeInTheDocument();
  });

  it('renders track type indicator with correct color', () => {
    renderWithDndContext();
    const indicator = screen.getByTestId('track-type-indicator');
    expect(indicator).toHaveStyle({ backgroundColor: '#3B82F6' });
  });

  it('renders mute button for video track', () => {
    renderWithDndContext();
    const muteButton = screen.getByLabelText('Mute track');
    expect(muteButton).toBeInTheDocument();
  });

  it('renders solo button', () => {
    renderWithDndContext();
    const soloButton = screen.getByLabelText('Solo track');
    expect(soloButton).toBeInTheDocument();
  });

  it('renders lock button', () => {
    renderWithDndContext();
    const lockButton = screen.getByLabelText('Lock track');
    expect(lockButton).toBeInTheDocument();
  });

  it('renders remove track button', () => {
    renderWithDndContext();
    const removeButton = screen.getByLabelText('Remove track');
    expect(removeButton).toBeInTheDocument();
  });

  it('renders add clip button', () => {
    renderWithDndContext();
    const addButton = screen.getByLabelText('Add clip to track');
    expect(addButton).toBeInTheDocument();
  });

  it('renders clips in track content', () => {
    renderWithDndContext();
    expect(screen.getByTestId('clip-clip-1')).toBeInTheDocument();
    expect(screen.getByTestId('clip-clip-2')).toBeInTheDocument();
  });

  it('shows empty indicator when no clips', () => {
    renderWithDndContext({ clips: [] });
    expect(screen.getByText('Drop clips here')).toBeInTheDocument();
  });

  it('calls onTrackMuteToggle when mute button clicked', () => {
    renderWithDndContext();
    fireEvent.click(screen.getByLabelText('Mute track'));
    expect(defaultProps.onTrackMuteToggle).toHaveBeenCalledWith('track-1');
  });

  it('calls onTrackSoloToggle when solo button clicked', () => {
    renderWithDndContext();
    fireEvent.click(screen.getByLabelText('Solo track'));
    expect(defaultProps.onTrackSoloToggle).toHaveBeenCalledWith('track-1');
  });

  it('calls onTrackLockToggle when lock button clicked', () => {
    renderWithDndContext();
    fireEvent.click(screen.getByLabelText('Lock track'));
    expect(defaultProps.onTrackLockToggle).toHaveBeenCalledWith('track-1');
  });

  it('calls onTrackRemove when remove button clicked', () => {
    renderWithDndContext();
    fireEvent.click(screen.getByLabelText('Remove track'));
    expect(defaultProps.onTrackRemove).toHaveBeenCalledWith('track-1');
  });

  it('calls onAddClip when add clip button clicked', () => {
    renderWithDndContext();
    fireEvent.click(screen.getByLabelText('Add clip to track'));
    expect(defaultProps.onAddClip).toHaveBeenCalledWith('track-1', 0);
  });

  it('applies muted class when track is muted', () => {
    const mutedTrack = { ...mockTrack, is_muted: true };
    renderWithDndContext({ track: mutedTrack });
    const trackElement = screen.getByTestId('timeline-track');
    expect(trackElement).toHaveClass('muted');
  });

  it('applies solo class when track is solo', () => {
    const soloTrack = { ...mockTrack, is_solo: true };
    renderWithDndContext({ track: soloTrack });
    const trackElement = screen.getByTestId('timeline-track');
    expect(trackElement).toHaveClass('solo');
  });

  it('applies locked class when track is locked', () => {
    const lockedTrack = { ...mockTrack, is_locked: true };
    renderWithDndContext({ track: lockedTrack });
    const trackElement = screen.getByTestId('timeline-track');
    expect(trackElement).toHaveClass('locked');
  });

  it('applies selected class when track is selected', () => {
    renderWithDndContext({ selectedTrackIds: ['track-1'] });
    const trackElement = screen.getByTestId('timeline-track');
    expect(trackElement).toHaveClass('selected');
  });

  it('disables track name input when locked', () => {
    const lockedTrack = { ...mockTrack, is_locked: true };
    renderWithDndContext({ track: lockedTrack });
    expect(screen.getByDisplayValue('Video Track 1')).toBeDisabled();
  });

  it('disables add clip button when locked', () => {
    const lockedTrack = { ...mockTrack, is_locked: true };
    renderWithDndContext({ track: lockedTrack });
    expect(screen.getByLabelText('Add clip to track')).toBeDisabled();
  });

  it('calls onSeek when clicking empty track area', () => {
    renderWithDndContext();
    const trackContent = screen.getByTestId('track-content');
    fireEvent.click(trackContent, { clientX: 100, clientY: 50 });
    // Verify seek was called with calculated time
    expect(defaultProps.onSeek).toHaveBeenCalled();
  });

  it('renders grid lines', () => {
    renderWithDndContext();
    const gridLines = screen.getAllByTestId('grid-line');
    expect(gridLines.length).toBeGreaterThan(0);
  });
});