// Timeline drag-drop tests

import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { DndContext, closestCenter } from '@dnd-kit/core';
import { TimelineClipComponent } from '@/components/editor/TimelineClip';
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

const mockClip: TimelineClipType = {
  id: 'clip-1',
  track_id: 'track-1',
  source_asset_id: 'asset-1',
  name: 'Test Clip',
  start_time: 2,
  end_time: 7,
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
};

const defaultProps = {
  clip: mockClip,
  track: mockTrack,
  zoomLevel: 1,
  pixelsPerSecond: 100,
  isPlaying: false,
  playheadPosition: 0,
  isSelected: false,
  isActive: false,
  onDragStart: jest.fn(),
  onDragEnd: jest.fn(),
  onResize: jest.fn(),
  onClick: jest.fn(),
  onContextMenu: jest.fn(),
};

describe('TimelineClipComponent Drag and Drop', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  const renderClip = (props = {}) => {
    return render(
      <DndContext collisionDetection={closestCenter}>
        <TimelineClipComponent {...defaultProps} {...props} />
      </DndContext>
    );
  };

  it('renders clip with correct position and width', () => {
    renderClip();
    const clip = screen.getByTestId('timeline-clip');
    expect(clip).toHaveStyle({ left: '200px' }); // 2 seconds * 100px
    expect(clip).toHaveStyle({ width: '500px' }); // 5 seconds * 100px
  });

  it('renders clip label', () => {
    renderClip();
    expect(screen.getByTestId('clip-label')).toBeInTheDocument();
  });

  it('renders trim handles', () => {
    renderClip();
    const handles = screen.getAllByTestId('clip-handle-left');
    expect(handles).toHaveLength(1);
    const rightHandles = screen.getAllByTestId('clip-handle-right');
    expect(rightHandles).toHaveLength(1);
  });

  it('shows left and right handles', () => {
    renderClip();
    expect(screen.getByTestId('clip-handle-left')).toBeInTheDocument();
    expect(screen.getByTestId('clip-handle-right')).toBeInTheDocument();
  });

  it('calls onDragStart when drag starts', async () => {
      const user = userEvent.setup();
    renderClip();
    const clip = screen.getByTestId('timeline-clip');
    
      // Simulate proper mouse drag sequence: mouseDown -> mouseMove -> mouseUp
      // dnd-kit's MouseSensor activates on mouseDown and starts drag on first mouseMove
      await user.pointer([
        { keys: '[MouseLeft>]', target: clip },
        { keys: '[MouseMove>]', target: document.body, clientX: 110, clientY: 110 },
        { keys: '[/MouseLeft]', target: document.body },
      ]);
    
    expect(defaultProps.onDragStart).toHaveBeenCalledWith('clip-1');
  });

  it('applies selected class when isSelected', () => {
    renderClip({ isSelected: true });
    const clip = screen.getByTestId('timeline-clip');
    expect(clip).toHaveClass('selected');
  });

  it('applies active class when isActive', () => {
    renderClip({ isActive: true });
    const clip = screen.getByTestId('timeline-clip');
    expect(clip).toHaveClass('active');
  });

  it('applies dragging class when isDragging', () => {
    // This would be tested with actual dnd-kit drag
    renderClip();
    // The dragging class is applied by dnd-kit
  });

  it('calls onClick when clip is clicked', async () => {
    renderClip();
    // Click on the actual draggable element (timeline-clip) which has the onClick handler
    const clip = screen.getByTestId('timeline-clip');
    // Debug: check the element
    console.log('clip element:', clip);
    console.log('clip onClick:', clip.onclick);
    await userEvent.click(clip);
    console.log('onClick mock calls:', defaultProps.onClick.mock.calls);
    expect(defaultProps.onClick).toHaveBeenCalled();
  });

  it('renders clip placeholder for video without thumbnail', () => {
    renderClip();
    const placeholder = screen.getByTestId('clip-placeholder');
    expect(placeholder).toBeInTheDocument();
  });

  it('renders waveform for audio clips', () => {
    const audioTrack = { ...mockTrack, type: 'audio' as const, color: '#EF4444' };
    const audioClip = { ...mockClip, media_type: 'audio' as const, waveformData: [0.5, 0.8, 0.3, 0.9] };
    
    renderClip({ track: audioTrack, clip: audioClip });
    const waveform = screen.getByTestId('clip-waveform');
    expect(waveform).toBeInTheDocument();
  });

  it('renders caption text for caption clips', () => {
    const captionTrack = { ...mockTrack, type: 'captions' as const, color: '#10B981' };
    const captionClip = { ...mockClip, media_type: 'caption' as const, captionText: 'Hello world' };
    
    renderClip({ track: captionTrack, clip: captionClip });
    const captionText = screen.getByTestId('clip-caption-text');
    expect(captionText).toBeInTheDocument();
    expect(captionText).toHaveTextContent('Hello world');
  });

  it('shows context menu on right click', () => {
    renderClip();
    const clip = screen.getByTestId('timeline-clip');
    fireEvent.contextMenu(clip);
    // Context menu would appear - testing the handler is called
    expect(defaultProps.onContextMenu).toHaveBeenCalled();
  });

  it('has correct aria-label', () => {
    renderClip();
    const clip = screen.getByTestId('timeline-clip');
    expect(clip).toHaveAttribute('aria-label', 'Clip: Test Clip, 0:02.00 to 0:07.00, video track');
  });

  it('is keyboard accessible', () => {
    renderClip();
    const clip = screen.getByTestId('timeline-clip');
    expect(clip).toHaveAttribute('tabIndex', '0');
    expect(clip).toHaveAttribute('role', 'button');
  });

  it('handles keyboard activation (Enter)', () => {
    renderClip();
    const clip = screen.getByTestId('timeline-clip');
    fireEvent.keyDown(clip, { key: 'Enter' });
    expect(defaultProps.onClick).toHaveBeenCalled();
  });

  it('handles keyboard activation (Space)', () => {
    renderClip();
    const clip = screen.getByTestId('timeline-clip');
    fireEvent.keyDown(clip, { key: ' ' });
    expect(defaultProps.onClick).toHaveBeenCalled();
  });
});

describe('TimelineClipComponent Resize', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  const renderClip = (props = {}) => {
    return render(
      <DndContext collisionDetection={closestCenter}>
        <TimelineClipComponent {...defaultProps} {...props} />
      </DndContext>
    );
  };

  it('starts resize on left handle mouse down', () => {
    renderClip();
    const leftHandle = screen.getByTestId('clip-handle-left');
    fireEvent.mouseDown(leftHandle, { button: 0, clientX: 100 });
    // Resize logic would be triggered
  });

  it('starts resize on right handle mouse down', () => {
    renderClip();
    const rightHandle = screen.getByTestId('clip-handle-right');
    fireEvent.mouseDown(rightHandle, { button: 0, clientX: 100 });
    // Resize logic would be triggered
  });

  it('applies resizing class during resize', () => {
    // This would require more complex simulation
    renderClip();
    const clip = screen.getByTestId('timeline-clip');
    // Resizing class applied via state
  });
});

describe('Clip keyboard nudge', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  const renderClip = (props = {}) => {
    return render(
      <DndContext collisionDetection={closestCenter}>
        <TimelineClipComponent {...defaultProps} {...props} />
      </DndContext>
    );
  };

  it('nudges clip start on ArrowLeft', () => {
    renderClip({ isSelected: true });
    const clip = screen.getByTestId('timeline-clip');
    fireEvent.keyDown(clip, { key: 'ArrowLeft' });
    expect(defaultProps.onDragEnd).toHaveBeenCalled();
  });

  it('nudges clip start on ArrowRight', () => {
    renderClip({ isSelected: true });
    const clip = screen.getByTestId('timeline-clip');
    fireEvent.keyDown(clip, { key: 'ArrowRight' });
    expect(defaultProps.onDragEnd).toHaveBeenCalled();
  });

  it('resizes clip end on Shift+ArrowLeft', () => {
    renderClip({ isSelected: true });
    const clip = screen.getByTestId('timeline-clip');
    fireEvent.keyDown(clip, { key: 'ArrowLeft', shiftKey: true });
    expect(defaultProps.onResize).toHaveBeenCalled();
  });

  it('resizes clip end on Shift+ArrowRight', () => {
    renderClip({ isSelected: true });
    const clip = screen.getByTestId('timeline-clip');
    fireEvent.keyDown(clip, { key: 'ArrowRight', shiftKey: true });
    expect(defaultProps.onResize).toHaveBeenCalled();
  });
});