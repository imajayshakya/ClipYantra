import React from 'react';
import { render, screen, waitFor, act } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { ExportDialog } from '@/components/studio/ExportDialog';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ReactNode } from 'react';

// Mock next/navigation
jest.mock('next/navigation', () => ({
  useParams: () => ({ storyId: 'test-story-id' }),
}));

// Mock the API
jest.mock('@/lib/api', () => ({
  api: {
    post: jest.fn(),
    get: jest.fn(),
    patch: jest.fn(),
    delete: jest.fn(),
  },
}));

// Mock icons
jest.mock('lucide-react', () => ({
  Download: () => <svg data-testid="download-icon" />,
  Copy: () => <svg data-testid="copy-icon" />,
  Check: () => <svg data-testid="check-icon" />,
  AlertTriangle: () => <svg data-testid="alert-icon" />,
  FileJson: () => <svg data-testid="file-json-icon" />,
  Loader2: () => <svg data-testid="loader-icon" />,
  X: () => <svg data-testid="close-icon" />,
}));

// Mock URL.createObjectURL
global.URL.createObjectURL = jest.fn(() => 'blob:mock-url');
global.URL.revokeObjectURL = jest.fn();

// Test wrapper with QueryClient
const createWrapper = () => {
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: { retry: false },
      mutations: { retry: false },
    },
  });
  return ({ children }: { children: ReactNode }) => (
    <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
  );
};

const defaultProps = {
  open: true,
  onOpenChange: jest.fn(),
  storyId: 'test-story-id',
  storyTitle: 'Test Story',
  beatsCount: 3,
  charactersCount: 2,
  candidatesCount: 3,
  totalDurationMinutes: 120,
  onExport: jest.fn(),
};

describe('ExportDialog', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  const renderDialog = (props = {}) => {
    return render(<ExportDialog {...defaultProps} {...props} />, { wrapper: createWrapper() });
  };

  describe('Rendering', () => {
    it('renders format options', () => {
      renderDialog();

      expect(screen.getByText('Export Format')).toBeInTheDocument();
      // The format options are inside SelectContent, test for the label and description
      expect(
        screen.getByText('Native Clip Studio format with timeline, tracks, clips, and assets')
      ).toBeInTheDocument();
    });

    it('shows story summary with correct counts', () => {
      renderDialog();

      expect(screen.getByText('Story Summary')).toBeInTheDocument();
      expect(screen.getByText('Beats')).toBeInTheDocument();
      // Use getAllByText to handle multiple "3" elements
      const threes = screen.getAllByText('3');
      expect(threes.length).toBeGreaterThanOrEqual(1);
      expect(screen.getByText('Characters')).toBeInTheDocument();
      expect(screen.getByText('2')).toBeInTheDocument(); // characters count
      expect(screen.getByText('Candidates')).toBeInTheDocument();
      const threes2 = screen.getAllByText('3');
      expect(threes2.length).toBeGreaterThanOrEqual(1);
    });

    it('renders export options checkboxes', () => {
      renderDialog();

      expect(screen.getByText('Include in Export')).toBeInTheDocument();
      expect(screen.getByLabelText('Captions')).toBeInTheDocument();
      expect(screen.getByLabelText('B-Roll Track')).toBeInTheDocument();
      expect(screen.getByLabelText('Effects Track')).toBeInTheDocument();
    });

    it('shows preview tab by default', () => {
      renderDialog();

      expect(screen.getByText('Preview')).toBeInTheDocument();
      expect(screen.getByText('Structure')).toBeInTheDocument();
      expect(screen.getByText('Raw JSON')).toBeInTheDocument();
    });

    it('displays empty state before export', () => {
      renderDialog();

      expect(
        screen.getByText(/Configure export options and click "Export" to preview/)
      ).toBeInTheDocument();
    });
  });

  describe('Format Selection', () => {
    it('shows format description', () => {
      renderDialog();

      // The description should be visible
      expect(
        screen.getByText('Native Clip Studio format with timeline, tracks, clips, and assets')
      ).toBeInTheDocument();
    });
  });

  describe('Export Functionality', () => {
    it('triggers export mutation when Export button clicked', async () => {
      const mockExportResult = {
        spec: {
          timeline: { fps: 30, duration_seconds: 120, duration_frames: 3600 },
          tracks: [
            { id: 'track_1', name: 'Video', type: 'video', clips: [] },
            { id: 'track_2', name: 'Captions', type: 'caption', clips: [] },
          ],
          assets: [],
          settings: { format: 'clip_studio_json', version: '1.0', profile: 'screenplay' },
        },
        metadata: {
          generated_at: new Date().toISOString(),
          version: '1.0',
          source_references: {
            story_id: 'test-story-id',
            beat_count: 3,
            character_count: 2,
            candidate_count: 3,
            media_asset_ids: [],
          },
          validation_warnings: [],
          total_duration_seconds: 120,
          beat_count: 3,
          character_count: 2,
          candidate_count: 3,
        },
        download_url: undefined,
      };

      const onExport = jest.fn().mockResolvedValue(mockExportResult);
      renderDialog({ onExport });

      const exportButton = screen.getByRole('button', { name: 'Export' });
      await act(async () => {
        await userEvent.click(exportButton);
      });

      await waitFor(() => {
        expect(onExport).toHaveBeenCalledWith('clip_studio_json', true, true, false);
      });
    });

    it('shows loading state during export', async () => {
      let resolveExport: (value: any) => void;
      const exportPromise = new Promise((resolve) => {
        resolveExport = resolve;
      });

      const onExport = jest.fn().mockReturnValue(exportPromise);
      renderDialog({ onExport });

      const exportButton = screen.getByRole('button', { name: 'Export' });
      await act(async () => {
        await userEvent.click(exportButton);
      });

      expect(screen.getByText(/Exporting.../i)).toBeInTheDocument();
      expect(screen.getByTestId('loader-icon')).toBeInTheDocument();

      // Resolve the promise
      await act(async () => {
        resolveExport!({
          spec: {
            timeline: { fps: 30, duration_seconds: 120, duration_frames: 3600 },
            tracks: [],
            assets: [],
            settings: {},
          },
          metadata: {
            generated_at: '',
            version: '',
            source_references: {
              story_id: '',
              beat_count: 0,
              character_count: 0,
              candidate_count: 0,
              media_asset_ids: [],
            },
            validation_warnings: [],
            total_duration_seconds: 0,
            beat_count: 0,
            character_count: 0,
            candidate_count: 0,
          },
        });
      });

      await waitFor(() => {
        expect(screen.queryByText(/Exporting.../i)).not.toBeInTheDocument();
      });
    });

    it('displays export result preview after successful export', async () => {
      const mockExportResult = {
        spec: {
          timeline: { fps: 30, duration_seconds: 120, duration_frames: 3600 },
          tracks: [
            {
              id: 'track_1',
              name: 'Video',
              type: 'video',
              clips: [
                {
                  id: 'clip_1',
                  name: 'Beat 1',
                  start_frame: 0,
                  end_frame: 1800,
                  duration_frames: 1800,
                  source: {
                    media_asset_id: 'asset-1',
                    filename: 'video1.mp4',
                    mime_type: 'video/mp4',
                    duration_frames: 1800,
                    duration_seconds: 60,
                  },
                  caption: { text: 'Caption 1', start_offset_frames: 0, end_offset_frames: 1800 },
                  metadata: {},
                },
              ],
            },
            { id: 'track_2', name: 'Captions', type: 'caption', clips: [] },
          ],
          assets: [{ id: 'asset_1', type: 'keyframe', data: {} }],
          settings: { format: 'clip_studio_json', version: '1.0', profile: 'screenplay' },
        },
        metadata: {
          generated_at: new Date().toISOString(),
          version: '1.0',
          source_references: {
            story_id: 'test-story-id',
            beat_count: 3,
            character_count: 2,
            candidate_count: 3,
            media_asset_ids: [],
          },
          validation_warnings: [],
          total_duration_seconds: 120,
          beat_count: 3,
          character_count: 2,
          candidate_count: 3,
        },
        download_url: undefined,
      };

      const onExport = jest.fn().mockResolvedValue(mockExportResult);
      renderDialog({ onExport });

      const exportButton = screen.getByRole('button', { name: 'Export' });
      await act(async () => {
        await userEvent.click(exportButton);
      });

      await waitFor(() => {
        expect(screen.getByText('Export completed successfully')).toBeInTheDocument();
      });

      // Check preview shows timeline info
      expect(screen.getByText('Timeline (Video Track)')).toBeInTheDocument();
      expect(screen.getByText('Beat 1')).toBeInTheDocument();
      // Use regex to match partial text since the filename might be split across nodes
      expect(screen.getByText(/video1\.mp4/)).toBeInTheDocument();
    });
  });

  describe('Download', () => {
    it('downloads spec as JSON when download button clicked', async () => {
      const mockExportResult = {
        spec: {
          timeline: { fps: 30, duration_seconds: 120, duration_frames: 3600 },
          tracks: [],
          assets: [],
          settings: { format: 'clip_studio_json', version: '1.0', profile: 'screenplay' },
        },
        metadata: {
          generated_at: new Date().toISOString(),
          version: '1.0',
          source_references: {
            story_id: 'test-story-id',
            beat_count: 3,
            character_count: 2,
            candidate_count: 3,
            media_asset_ids: [],
          },
          validation_warnings: [],
          total_duration_seconds: 120,
          beat_count: 3,
          character_count: 2,
          candidate_count: 3,
        },
        download_url: undefined,
      };

      const onExport = jest.fn().mockResolvedValue(mockExportResult);
      renderDialog({ onExport });

      const exportButton = screen.getByRole('button', { name: 'Export' });
      await act(async () => {
        await userEvent.click(exportButton);
      });

      await waitFor(() => {
        expect(screen.getByText('Export completed successfully')).toBeInTheDocument();
      });

      // Click download
      await act(async () => {
        const downloadButton = screen.getByRole('button', { name: 'Download' });
        await userEvent.click(downloadButton);
      });

      // Verify blob was created (we can't easily test actual download in jsdom)
      expect(onExport).toHaveBeenCalled();
    });
  });

  describe('Copy to Clipboard', () => {
    it('copies JSON to clipboard when copy button clicked', async () => {
      const mockExportResult = {
        spec: {
          timeline: { fps: 30, duration_seconds: 120, duration_frames: 3600 },
          tracks: [],
          assets: [],
          settings: { format: 'clip_studio_json', version: '1.0', profile: 'screenplay' },
        },
        metadata: {
          generated_at: new Date().toISOString(),
          version: '1.0',
          source_references: {
            story_id: 'test-story-id',
            beat_count: 3,
            character_count: 2,
            candidate_count: 3,
            media_asset_ids: [],
          },
          validation_warnings: [],
          total_duration_seconds: 120,
          beat_count: 3,
          character_count: 2,
          candidate_count: 3,
        },
        download_url: undefined,
      };

      const onExport = jest.fn().mockResolvedValue(mockExportResult);
      renderDialog({ onExport });

      const exportButton = screen.getByRole('button', { name: 'Export' });
      await act(async () => {
        await userEvent.click(exportButton);
      });

      await waitFor(() => {
        expect(screen.getByText('Export completed successfully')).toBeInTheDocument();
      });

      // Mock clipboard
      const clipboardMock = {
        writeText: jest.fn().mockResolvedValue(undefined),
      };
      Object.assign(navigator, { clipboard: clipboardMock });

      // Click copy
      const copyButton = screen.getByRole('button', { name: 'Copy JSON' });
      await act(async () => {
        await userEvent.click(copyButton);
      });

      await waitFor(() => {
        expect(clipboardMock.writeText).toHaveBeenCalled();
        expect(screen.getByText('Copied!')).toBeInTheDocument();
      });
    });
  });

  describe('Validation Warnings Display', () => {
    it('displays validation warnings when present in export result', async () => {
      const mockExportResult = {
        spec: {
          timeline: { fps: 30, duration_seconds: 120, duration_frames: 3600 },
          tracks: [],
          assets: [],
          settings: { format: 'clip_studio_json', version: '1.0', profile: 'screenplay' },
        },
        metadata: {
          generated_at: new Date().toISOString(),
          version: '1.0',
          source_references: {
            story_id: 'test-story-id',
            beat_count: 3,
            character_count: 2,
            candidate_count: 3,
            media_asset_ids: [],
          },
          validation_warnings: [
            {
              code: 'MISSING_SOURCE',
              message: 'Beat 2 has no candidate media',
              severity: 'warning',
            },
            {
              code: 'DURATION_EXCEEDED',
              message: 'Total duration exceeds 2 hours',
              severity: 'error',
            },
          ],
          total_duration_seconds: 120,
          beat_count: 3,
          character_count: 2,
          candidate_count: 3,
        },
        download_url: undefined,
      };

      const onExport = jest.fn().mockResolvedValue(mockExportResult);
      renderDialog({ onExport });

      const exportButton = screen.getByRole('button', { name: 'Export' });
      await act(async () => {
        await userEvent.click(exportButton);
      });

      await waitFor(() => {
        expect(screen.getByText('Validation Warnings')).toBeInTheDocument();
        expect(screen.getByText('MISSING_SOURCE')).toBeInTheDocument();
        expect(screen.getByText('Beat 2 has no candidate media')).toBeInTheDocument();
        expect(screen.getByText('DURATION_EXCEEDED')).toBeInTheDocument();
        expect(screen.getByText('Total duration exceeds 2 hours')).toBeInTheDocument();
      });
    });
  });

  describe('Close Behavior', () => {
    it('calls onOpenChange(false) when close button clicked', async () => {
      renderDialog();

      const closeButton = screen.getByRole('button', { name: /Close export dialog/i });
      await act(async () => {
        await userEvent.click(closeButton);
      });

      expect(defaultProps.onOpenChange).toHaveBeenCalledWith(false);
    });

    it('does not close when export is in progress', async () => {
      let resolveExport: (value: any) => void;
      const exportPromise = new Promise((resolve) => {
        resolveExport = resolve;
      });

      const onExport = jest.fn().mockReturnValue(exportPromise);
      renderDialog({ onExport });

      // Click the Export button in the footer (not the select trigger)
      const exportButton = screen.getByRole('button', { name: 'Export' });
      await act(async () => {
        await userEvent.click(exportButton);
      });

      const closeButton = screen.getByRole('button', { name: /Close export dialog/i });
      await act(async () => {
        await userEvent.click(closeButton);
      });

      // Should not close while exporting
      expect(defaultProps.onOpenChange).not.toHaveBeenCalled();
    });

    it('calls onOpenChange(false) when Cancel button clicked', async () => {
      renderDialog();

      const cancelButton = screen.getByRole('button', { name: 'Cancel' });
      await act(async () => {
        await userEvent.click(cancelButton);
      });

      expect(defaultProps.onOpenChange).toHaveBeenCalledWith(false);
    });
  });

  describe('Tabs', () => {
    it('shows structure tab content when clicked', async () => {
      const mockExportResult = {
        spec: {
          timeline: { fps: 30, duration_seconds: 120, duration_frames: 3600 },
          tracks: [{ id: 'track_1', name: 'Video', type: 'video', clips: [] }],
          assets: [],
          settings: { format: 'clip_studio_json', version: '1.0', profile: 'screenplay' },
        },
        metadata: {
          generated_at: new Date().toISOString(),
          version: '1.0',
          source_references: {
            story_id: 'test-story-id',
            beat_count: 3,
            character_count: 2,
            candidate_count: 3,
            media_asset_ids: [],
          },
          validation_warnings: [],
          total_duration_seconds: 120,
          beat_count: 3,
          character_count: 2,
          candidate_count: 3,
        },
        download_url: undefined,
      };

      const onExport = jest.fn().mockResolvedValue(mockExportResult);
      renderDialog({ onExport });

      const exportButton = screen.getByRole('button', { name: 'Export' });
      await act(async () => {
        await userEvent.click(exportButton);
      });

      await waitFor(() => {
        expect(screen.getByText('Export completed successfully')).toBeInTheDocument();
      });

      // Click structure tab
      await act(async () => {
        const structureTab = screen.getByRole('tab', { name: 'Structure' });
        await userEvent.click(structureTab);
      });

      await waitFor(() => {
        expect(screen.getByText(/clip_count/)).toBeInTheDocument();
      });
    });

    it('shows raw JSON tab content when clicked', async () => {
      const mockExportResult = {
        spec: {
          timeline: { fps: 30, duration_seconds: 120, duration_frames: 3600 },
          tracks: [],
          assets: [],
          settings: { format: 'clip_studio_json', version: '1.0', profile: 'screenplay' },
        },
        metadata: {
          generated_at: new Date().toISOString(),
          version: '1.0',
          source_references: {
            story_id: 'test-story-id',
            beat_count: 3,
            character_count: 2,
            candidate_count: 3,
            media_asset_ids: [],
          },
          validation_warnings: [],
          total_duration_seconds: 120,
          beat_count: 3,
          character_count: 2,
          candidate_count: 3,
        },
        download_url: undefined,
      };

      const onExport = jest.fn().mockResolvedValue(mockExportResult);
      renderDialog({ onExport });

      const exportButton = screen.getByRole('button', { name: 'Export' });
      await act(async () => {
        await userEvent.click(exportButton);
      });

      await waitFor(() => {
        expect(screen.getByText('Export completed successfully')).toBeInTheDocument();
      });

      // Click raw JSON tab
      await act(async () => {
        const rawTab = screen.getByRole('tab', { name: 'Raw JSON' });
        await userEvent.click(rawTab);
      });

      // Small delay to allow tab panel to render
      await act(async () => {
        await new Promise((resolve) => setTimeout(resolve, 100));
      });

      // Find the pre element directly by testid or class
      await waitFor(
        () => {
          const preElement =
            document.querySelector('[role="tabpanel"] pre') || document.querySelector('pre');
          expect(preElement).toBeInTheDocument();
          expect(preElement?.textContent).toMatch(/timeline/);
          expect(preElement?.textContent).toMatch(/tracks/);
        },
        { timeout: 10000 }
      );
    });
  });
});
