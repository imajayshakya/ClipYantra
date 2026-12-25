import React from 'react';
import { fireEvent, render, screen } from '@testing-library/react';
import { RightInspectorPanel } from '@/components/editor/RightInspectorPanel';
import { PreviewCanvas } from '@/components/editor/PreviewCanvas';
import { useDraftContext } from '@/components/editor/DraftProvider';
import type { TimelineClip } from '@/types/draft';

jest.mock('@/components/editor/DraftProvider', () => {
  const actual = jest.requireActual('@/components/editor/DraftProvider');
  return {
    ...actual,
    useDraftContext: jest.fn(),
  };
});

const clip: TimelineClip = {
  id: 'clip-1',
  track_id: 'track-1',
  source_asset_id: 'asset-1',
  name: 'Inspector Clip',
  start_time: 0,
  end_time: 10,
  source_start_time: 0,
  source_end_time: 10,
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

describe('CLIP-005 Inspector Panels', () => {
  const mockUpdateClip = jest.fn();

  beforeEach(() => {
    mockUpdateClip.mockReset();
    (useDraftContext as jest.Mock).mockReturnValue({
      editorState: {
        selectedTrackId: 'track-1',
        selectedClipId: 'clip-1',
        playheadPosition: 4,
        zoomLevel: 1,
        isPlaying: false,
        isDirty: false,
        lastSavedVersion: 1,
      },
      selectedClipId: 'clip-1',
      tracks: [],
      clips: { 'track-1': [clip] },
      updateClip: mockUpdateClip,
      removeClip: jest.fn(),
      addClip: jest.fn(),
      undo: jest.fn(),
      redo: jest.fn(),
    });
  });

  it('renders all five inspector tabs and switches panels by keyboard', () => {
    render(<RightInspectorPanel />);
    expect(screen.getByRole('tab', { name: 'Crop' })).toHaveAttribute('aria-selected', 'true');
    expect(screen.getByRole('tab', { name: 'Caption' })).toBeInTheDocument();
    expect(screen.getByRole('tab', { name: 'Audio' })).toBeInTheDocument();
    expect(screen.getByRole('tab', { name: 'Brand' })).toBeInTheDocument();
    expect(screen.getByRole('tab', { name: /Effects/ })).toBeInTheDocument();

    fireEvent.keyDown(screen.getByRole('tablist', { name: 'Inspector panels' }), { key: 'ArrowRight' });
    expect(screen.getByRole('tab', { name: 'Caption' })).toHaveAttribute('aria-selected', 'true');
  });

  it('offers face-aware crop and numeric platform controls', () => {
    render(<RightInspectorPanel />);
    expect(screen.getByText('Face-aware crop')).toBeInTheDocument();
    expect(screen.getByLabelText('Aspect ratio')).toBeInTheDocument();
    expect(screen.getByLabelText('X Position')).toBeInTheDocument();
  });

  it('supports LUFS targets, normalize, and audio level preview', () => {
    render(<RightInspectorPanel />);
    fireEvent.click(screen.getByRole('tab', { name: 'Audio' }));

    expect(screen.getByRole('radio', { name: '-14 LUFS' })).toBeInTheDocument();
    fireEvent.click(screen.getByRole('radio', { name: '-16 LUFS' }));
    expect(screen.getByRole('radio', { name: '-16 LUFS' })).toHaveAttribute('aria-checked', 'true');
    expect(screen.getByRole('button', { name: 'Normalize to -16 LUFS' })).toBeInTheDocument();
    expect(screen.getByRole('meter', { name: 'Estimated audio level' })).toBeInTheDocument();
  });

  it('applies and cancels pending inspector updates', () => {
    render(<RightInspectorPanel />);
    fireEvent.change(screen.getByLabelText('Width'), { target: { value: '80' } });

    const applyButton = screen.getByRole('button', { name: 'Apply' });
    expect(applyButton).toBeEnabled();

    fireEvent.click(applyButton);
    expect(mockUpdateClip).toHaveBeenCalledWith(
      'clip-1',
      expect.objectContaining({ crop: expect.objectContaining({ width: 80 }) }),
    );

    fireEvent.click(screen.getByRole('button', { name: 'Cancel' }));
    expect((screen.getByLabelText('Width') as HTMLInputElement).value).toBe('100');
  });

  it('dispatches inspector updates to the preview canvas', () => {
    render(
      <>
        <PreviewCanvas />
        <RightInspectorPanel />
      </>,
    );

    fireEvent.change(screen.getByLabelText('Width'), { target: { value: '80' } });
    expect(screen.getByTestId('inspector-crop-overlay')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'Cancel' }));
    expect(screen.queryByTestId('inspector-crop-overlay')).not.toBeInTheDocument();
  });
});
