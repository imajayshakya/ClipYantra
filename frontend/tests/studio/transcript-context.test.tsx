import React from 'react';
import { fireEvent, render, screen } from '@testing-library/react';
import { LeftContextPanel } from '@/components/editor/LeftContextPanel';
import { useDraftContext } from '@/components/editor/DraftProvider';

jest.mock('@/components/editor/DraftProvider', () => {
  const actual = jest.requireActual('@/components/editor/DraftProvider');
  return { ...actual, useDraftContext: jest.fn() };
});

jest.mock('@/lib/api', () => ({
  api: {
    get: jest.fn(),
  },
}));

import { api } from '@/lib/api';

describe('CLIP-006 Left Context', () => {
  beforeEach(() => {
    (api.get as jest.Mock).mockReset();
    (api.get as jest.Mock).mockResolvedValue([]);
    (useDraftContext as jest.Mock).mockReturnValue({
      draft: {
        id: 'draft-1',
        sourceVideoId: 'source-1',
        source_asset_id: 'asset-1',
        name: 'Test Draft',
        version: 1,
        metadata: { source_video_name: 'source.mp4', media_asset_id: 'asset-1' },
      },
      editorState: { playheadPosition: 0 },
      tracks: [],
      clips: {},
      setPlayheadPosition: jest.fn(),
    });
  });

  it('renders the transcript, candidate, and source asset tabs', () => {
    render(<LeftContextPanel />);
    expect(screen.getByRole('tab', { name: /Transcript/ })).toBeInTheDocument();
    expect(screen.getByRole('tab', { name: /Candidates/ })).toBeInTheDocument();
    expect(screen.getByRole('tab', { name: /Assets/ })).toBeInTheDocument();
  });

  it('shows an explicit empty state instead of invented transcript data', () => {
    render(<LeftContextPanel />);
    expect(screen.getByText('No transcript segments available')).toBeInTheDocument();
  });

  it('switches context tabs with arrow keys', () => {
    render(<LeftContextPanel />);
    const tabList = screen.getByRole('tablist', { name: 'Context panels' });
    fireEvent.keyDown(tabList, { key: 'ArrowRight' });
    expect(screen.getByRole('tab', { name: /Candidates/ })).toHaveAttribute('aria-selected', 'true');
  });

  it('filters context data by search text', () => {
    render(<LeftContextPanel />);
    fireEvent.change(screen.getByRole('searchbox', { name: 'Search transcript' }), {
      target: { value: 'missing-fixture' },
    });
    expect(screen.getByText('No transcript segments match your search')).toBeInTheDocument();
  });

  it('loads transcript segments and seeks preview on segment activation', async () => {
    const setPlayheadPosition = jest.fn();
    (useDraftContext as jest.Mock).mockReturnValue({
      draft: {
        id: 'draft-1',
        sourceVideoId: 'source-1',
        source_asset_id: 'asset-1',
        name: 'Test Draft',
        version: 1,
        metadata: { source_video_name: 'source.mp4', media_asset_id: 'asset-1' },
      },
      editorState: { playheadPosition: 0 },
      tracks: [],
      clips: {},
      setPlayheadPosition,
    });
    (api.get as jest.Mock).mockImplementation((url: string) => {
      if (url.includes('/transcripts/') && url.endsWith('/missing')) return Promise.resolve({ segments: [] });
      if (url.endsWith('/transcripts')) {
        return Promise.resolve([{ id: 'transcript-1' }]);
      }
      if (url.includes('/transcripts/transcript-1')) {
        return Promise.resolve({
          segments: [{
            id: 'segment-1',
            start_ms: 2500,
            end_ms: 5000,
            text: 'Opening <mark>highlight</mark>',
            speaker: 'Host',
            confidence: 0.98,
          }],
        });
      }
      if (url.includes('/scenes')) return Promise.resolve({ scenes: [] });
      if (url.includes('/candidates')) return Promise.resolve({ items: [] });
      return Promise.resolve([]);
    });

    render(<LeftContextPanel />);
    expect(await screen.findByText(/Opening/)).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: /Segment at 0:02.50/ }));
    expect(setPlayheadPosition).toHaveBeenCalledWith(2.5);

    fireEvent.change(screen.getByRole('searchbox', { name: 'Search transcript' }), {
      target: { value: 'Opening' },
    });
    expect(await screen.findByText('Opening')).toBeInTheDocument();

    fireEvent.keyDown(screen.getByRole('button', { name: /Segment at 0:02.50/ }), { key: ' ' });
    expect(setPlayheadPosition).toHaveBeenCalledWith(2.5);
  });
});
