// PUB-001 tests for OAuthConnect component

import { render, screen, fireEvent, waitFor, act } from '@testing-library/react';
import { OAuthConnect } from '@/components/publishing/oauth-connect';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ReactNode } from 'react';

// Mock the hook
jest.mock('@/hooks/usePublishing', () => ({
  useConnectSocialAccount: jest.fn(),
}));

import { useConnectSocialAccount } from '@/hooks/usePublishing';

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

describe('OAuthConnect', () => {
  let mockUseConnectSocialAccount: any;

  beforeEach(() => {
    mockUseConnectSocialAccount = {
      mutateAsync: jest.fn().mockResolvedValue({
        authorization_url: 'https://instagram.com/oauth/authorize?state=abc123',
        state: 'abc123',
      }),
      isPending: false,
      isError: false,
    };

    (useConnectSocialAccount as jest.Mock).mockReturnValue(mockUseConnectSocialAccount);
  });

  afterEach(() => {
    jest.clearAllMocks();
  });

  it('renders platform selection buttons', () => {
    render(<OAuthConnect />, { wrapper: createWrapper() });

    expect(screen.getByText('Connect Social Account')).toBeInTheDocument();
    expect(screen.getByText('Instagram')).toBeInTheDocument();
    expect(screen.getByText('Facebook')).toBeInTheDocument();
    expect(screen.getByText('YouTube')).toBeInTheDocument();
  });

  it('selects a platform', () => {
    render(<OAuthConnect />, { wrapper: createWrapper() });

    const instagramButton = screen.getByRole('button', { name: /Instagram/i });
    fireEvent.click(instagramButton);

    expect(screen.getByText(/Instagram selected/i)).toBeInTheDocument();
  });

  it('calls connect mutation and redirects on success', async () => {
    const originalLocation = window.location;
    delete (window as any).location;
    (window as any).location = { href: '' };

    render(<OAuthConnect />, { wrapper: createWrapper() });

    // Select Instagram
    fireEvent.click(screen.getByRole('button', { name: /Instagram/i }));

    // Click connect
    const connectButton = screen.getByRole('button', { name: /Connect Instagram/i });
    fireEvent.click(connectButton);

    await waitFor(() => {
      expect(mockUseConnectSocialAccount.mutateAsync).toHaveBeenCalledWith({
        platform: 'instagram',
        redirect_uri: 'http://localhost:3000/publishing/oauth/callback',
      });
    });

    expect((window as any).location.href).toBe(
      'https://instagram.com/oauth/authorize?state=abc123'
    );

    (window as any).location = originalLocation;
  });

  it('disables connect button when no platform selected', () => {
    render(<OAuthConnect />, { wrapper: createWrapper() });

    const connectButton = screen.getByRole('button', { name: /Connect/i });
    expect(connectButton).toBeDisabled();
  });

  it('shows error state when connection fails', async () => {
    mockUseConnectSocialAccount.mutateAsync = jest
      .fn()
      .mockRejectedValue(new Error('Connect failed'));
    mockUseConnectSocialAccount.isError = true;

    render(<OAuthConnect />, { wrapper: createWrapper() });

    fireEvent.click(screen.getByRole('button', { name: /Instagram/i }));

    await act(async () => {
      await mockUseConnectSocialAccount
        .mutateAsync({
          platform: 'instagram',
          redirect_uri: 'http://localhost:3000/publishing/oauth/callback',
        })
        .catch(() => {});
    });

    expect(screen.getByText(/Connection failed/i)).toBeInTheDocument();
  });

  it('calls onSuccess callback after successful connect', async () => {
    const onSuccess = jest.fn();
    render(<OAuthConnect onSuccess={onSuccess} />, { wrapper: createWrapper() });

    fireEvent.click(screen.getByRole('button', { name: /Instagram/i }));
    fireEvent.click(screen.getByRole('button', { name: /Connect Instagram/i }));

    await waitFor(() => {
      expect(onSuccess).toHaveBeenCalled();
    });
  });

  it('calls onCancel when cancel clicked', () => {
    const onCancel = jest.fn();
    render(<OAuthConnect onCancel={onCancel} />, { wrapper: createWrapper() });

    // Select a platform so Cancel button is enabled
    fireEvent.click(screen.getByRole('button', { name: /Instagram/i }));

    fireEvent.click(screen.getByRole('button', { name: /Cancel/i }));
    expect(onCancel).toHaveBeenCalled();
  });
});
