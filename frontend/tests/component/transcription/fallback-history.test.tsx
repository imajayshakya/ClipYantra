// TRN-002 tests for TranscriptFallbackHistory component

import { render, screen, waitFor } from '@testing-library/react';
import { TranscriptFallbackHistory } from '@/components/transcription/fallback-history';
import { useFallbackHistory } from '@/hooks/useTranscriptionFallback';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ReactNode } from 'react';

// Mock the hook
jest.mock('@/hooks/useTranscriptionFallback', () => ({
  useFallbackHistory: jest.fn(),
}));

// Mock icons used by the component
jest.mock('@/components/ui/icons', () => ({
  Loader2: ({ className }: any) => <svg data-testid="icon-loader" className={className} />,
  CheckCircle2: ({ className }: any) => <svg data-testid="icon-check" className={className} />,
  XCircle: ({ className }: any) => <svg data-testid="icon-x" className={className} />,
  Clock: ({ className }: any) => <svg data-testid="icon-clock" className={className} />,
  Play: ({ className }: any) => <svg data-testid="icon-play" className={className} />,
}));

// Mock table components
jest.mock('@/components/ui/table', () => ({
  Table: ({ children, ...props }: any) => <table {...props}>{children}</table>,
  TableHeader: ({ children, ...props }: any) => <thead {...props}>{children}</thead>,
  TableBody: ({ children, ...props }: any) => <tbody {...props}>{children}</tbody>,
  TableRow: ({ children, ...props }: any) => <tr {...props}>{children}</tr>,
  TableHead: ({ children, ...props }: any) => <th {...props}>{children}</th>,
  TableCell: ({ children, ...props }: any) => <td {...props}>{children}</td>,
}));

const mockUseFallbackHistory = useFallbackHistory as jest.Mock;

const createWrapper = () => {
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: { retry: false },
      mutations: { retry: false },
    },
  });

  function Wrapper({ children }: { children: ReactNode }) {
    return <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>;
  }
  return Wrapper;
};

const defaultHistory = {
  items: [
    {
      id: 'h1',
      transcript_id: 'transcript-1',
      attempt_index: 0,
      provider: 'whisperx',
      error_code: 'PROVIDER_ERROR',
      timestamp: '2025-01-01T00:00:00Z',
      outcome: 'failed',
      error_message: 'timeout',
    },
    {
      id: 'h2',
      transcript_id: 'transcript-1',
      attempt_index: 1,
      provider: 'deepgram',
      error_code: null,
      timestamp: '2025-01-01T00:00:05Z',
      outcome: 'succeeded',
      error_message: null,
    },
  ],
  total: 2,
  page: 1,
  page_size: 2,
  total_pages: 1,
  has_next: false,
  has_prev: false,
};

describe('TranscriptFallbackHistory', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  afterEach(() => {
    jest.clearAllMocks();
  });

  it('renders fallback history table with attempts', () => {
    mockUseFallbackHistory.mockReturnValue({
      data: defaultHistory,
      isLoading: false,
      error: null,
    });

    render(<TranscriptFallbackHistory transcriptId="transcript-1" />, {
      wrapper: createWrapper(),
    });

    expect(screen.getByText('Fallback History')).toBeInTheDocument();
    expect(screen.getByText('2 attempts')).toBeInTheDocument();
    expect(screen.getByText('whisperx')).toBeInTheDocument();
    expect(screen.getByText('deepgram')).toBeInTheDocument();
    expect(screen.getByText('Failed')).toBeInTheDocument();
    expect(screen.getByText('Succeeded')).toBeInTheDocument();
    expect(screen.getByText('PROVIDER_ERROR')).toBeInTheDocument();
  });

  it('shows loading state when fetching history', () => {
    mockUseFallbackHistory.mockReturnValue({
      data: undefined,
      isLoading: true,
      error: null,
    });

    render(<TranscriptFallbackHistory transcriptId="transcript-1" />, {
      wrapper: createWrapper(),
    });

    expect(screen.getByText(/Loading fallback history/i)).toBeInTheDocument();
  });

  it('shows error state when fetch fails', () => {
    mockUseFallbackHistory.mockReturnValue({
      data: null,
      isLoading: false,
      error: new Error('Failed to load'),
    });

    render(<TranscriptFallbackHistory transcriptId="transcript-1" />, {
      wrapper: createWrapper(),
    });

    expect(screen.getByText(/Failed to load fallback history/i)).toBeInTheDocument();
  });

  it('shows empty state when no attempts recorded', () => {
    mockUseFallbackHistory.mockReturnValue({
      data: { ...defaultHistory, items: [] },
      isLoading: false,
      error: null,
    });

    render(<TranscriptFallbackHistory transcriptId="transcript-1" />, {
      wrapper: createWrapper(),
    });

    expect(screen.getByText(/No fallback attempts recorded/i)).toBeInTheDocument();
  });

  it('renders attempt index numbers', () => {
    mockUseFallbackHistory.mockReturnValue({
      data: defaultHistory,
      isLoading: false,
      error: null,
    });

    render(<TranscriptFallbackHistory transcriptId="transcript-1" />, {
      wrapper: createWrapper(),
    });

    expect(screen.getByText('1')).toBeInTheDocument();
    expect(screen.getByText('2')).toBeInTheDocument();
  });

  it('displays error message when present', () => {
    mockUseFallbackHistory.mockReturnValue({
      data: defaultHistory,
      isLoading: false,
      error: null,
    });

    render(<TranscriptFallbackHistory transcriptId="transcript-1" />, {
      wrapper: createWrapper(),
    });

    expect(screen.getByText('timeout')).toBeInTheDocument();
  });

  it('displays em dash when error code is null', () => {
    mockUseFallbackHistory.mockReturnValue({
      data: defaultHistory,
      isLoading: false,
      error: null,
    });

    render(<TranscriptFallbackHistory transcriptId="transcript-1" />, {
      wrapper: createWrapper(),
    });

    // The second item has error_code null, should show '—'
    const allCells = screen.getAllByText('—');
    expect(allCells.length).toBeGreaterThan(0);
  });
});
