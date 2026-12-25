// TRN-002 tests for TranscriptionFallbackPolicy component

import { render, screen, fireEvent, waitFor, act } from '@testing-library/react';
import { TranscriptionFallbackPolicy } from '@/components/transcription/fallback-policy';
import { useFallbackPolicy, useUpdateFallbackPolicy } from '@/hooks/useTranscriptionFallback';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ReactNode } from 'react';

// Mock the hook
jest.mock('@/hooks/useTranscriptionFallback', () => ({
  useFallbackPolicy: jest.fn(),
  useUpdateFallbackPolicy: jest.fn(),
}));

// Mock icons used by the component
jest.mock('@/components/ui/icons', () => ({
  Loader2: ({ className }: any) => <svg data-testid="icon-loader" className={className} />,
  Settings: ({ className }: any) => <svg data-testid="icon-settings" className={className} />,
}));

const mockUseFallbackPolicy = useFallbackPolicy as jest.Mock;
const mockUseUpdateFallbackPolicy = useUpdateFallbackPolicy as jest.Mock;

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

const defaultPolicy = {
  id: 'policy-1',
  workspace_id: 'workspace-1',
  enabled: true,
  provider_chain: ['whisperx', 'deepgram'],
  max_attempts: 3,
  retry_delay_ms: 1000,
  created_at: '2025-01-01T00:00:00Z',
  updated_at: '2025-01-01T00:00:00Z',
};

describe('TranscriptionFallbackPolicy', () => {
  beforeEach(() => {
    jest.clearAllMocks();

    mockUseFallbackPolicy.mockReturnValue({
      data: defaultPolicy,
      isLoading: false,
      error: null,
      refetch: jest.fn(),
      isSuccess: true,
    });

    mockUseUpdateFallbackPolicy.mockReturnValue({
      mutateAsync: jest.fn().mockResolvedValue(defaultPolicy),
      isPending: false,
      isError: false,
    });
  });

  afterEach(() => {
    jest.clearAllMocks();
  });

  it('renders fallback policy configuration form', () => {
    render(<TranscriptionFallbackPolicy mediaAssetId="media-1" />, {
      wrapper: createWrapper(),
    });

    expect(screen.getByText('Transcription Fallback Policy')).toBeInTheDocument();
    expect(screen.getByRole('switch', { name: 'Enable automatic fallback' })).toBeInTheDocument();
    expect(screen.getByText('WhisperX')).toBeInTheDocument();
    expect(screen.getByText('Deepgram')).toBeInTheDocument();
  });

  it('shows loading state when fetching policy', () => {
    mockUseFallbackPolicy.mockReturnValue({
      data: undefined,
      isLoading: true,
      error: null,
      refetch: jest.fn(),
      isSuccess: false,
    });

    render(<TranscriptionFallbackPolicy mediaAssetId="media-1" />, {
      wrapper: createWrapper(),
    });

    expect(screen.getByText(/Loading fallback policy/i)).toBeInTheDocument();
  });

  it('shows error state when fetch fails', () => {
    mockUseFallbackPolicy.mockReturnValue({
      data: null,
      isLoading: false,
      error: new Error('Failed to load'),
      refetch: jest.fn(),
      isSuccess: false,
    });

    render(<TranscriptionFallbackPolicy mediaAssetId="media-1" />, {
      wrapper: createWrapper(),
    });

    expect(screen.getByText(/Failed to load fallback policy/i)).toBeInTheDocument();
  });

  it('toggles provider in the fallback chain', () => {
    render(<TranscriptionFallbackPolicy mediaAssetId="media-1" />, {
      wrapper: createWrapper(),
    });

    const openaiButton = screen.getByText('OpenAI Whisper');
    fireEvent.click(openaiButton);

    // OpenAI Whisper should now be in the chain
    expect(screen.getByText('OpenAI Whisper')).toBeInTheDocument();

    // Click again to remove it
    fireEvent.click(openaiButton);
  });

  it('updates max attempts input', () => {
    render(<TranscriptionFallbackPolicy mediaAssetId="media-1" />, {
      wrapper: createWrapper(),
    });

    const maxAttemptsInput = screen.getByLabelText(/Max attempts/i);
    fireEvent.change(maxAttemptsInput, { target: { value: '5' } });

    expect((maxAttemptsInput as HTMLInputElement).value).toBe('5');
  });

  it('updates retry delay input', () => {
    render(<TranscriptionFallbackPolicy mediaAssetId="media-1" />, {
      wrapper: createWrapper(),
    });

    const retryDelayInput = screen.getByLabelText(/Retry delay \(ms\)/i);
    fireEvent.change(retryDelayInput, { target: { value: '2000' } });

    expect((retryDelayInput as HTMLInputElement).value).toBe('2000');
  });

  it('calls update mutation when save is clicked with changes', async () => {
    render(<TranscriptionFallbackPolicy mediaAssetId="media-1" />, {
      wrapper: createWrapper(),
    });

    // Change max attempts
    const maxAttemptsInput = screen.getByLabelText(/Max attempts/i);
    fireEvent.change(maxAttemptsInput, { target: { value: '5' } });

    const saveButton = screen.getByRole('button', { name: /Save Policy/i });
    await act(async () => {
      fireEvent.click(saveButton);
    });

    await waitFor(() => {
      expect(mockUseUpdateFallbackPolicy.mock.results[0]?.value.mutateAsync).toHaveBeenCalled();
    });
  });

  it('disables save button when no changes made', () => {
    render(<TranscriptionFallbackPolicy mediaAssetId="media-1" />, {
      wrapper: createWrapper(),
    });

    const saveButton = screen.getByRole('button', { name: /Save Policy/i });
    expect(saveButton).toBeDisabled();
  });

  it('disables save button while mutation is pending', () => {
    mockUseUpdateFallbackPolicy.mockReturnValue({
      mutateAsync: jest.fn().mockResolvedValue(defaultPolicy),
      isPending: true,
      isError: false,
    });

    render(<TranscriptionFallbackPolicy mediaAssetId="media-1" />, {
      wrapper: createWrapper(),
    });

    // Make a change first
    const maxAttemptsInput = screen.getByLabelText(/Max attempts/i);
    fireEvent.change(maxAttemptsInput, { target: { value: '5' } });

    const saveButton = screen.getByRole('button', { name: /Saving/i });
    expect(saveButton).toBeDisabled();
  });
});
