// PUB-001 tests for SocialAccounts component

import { render, screen, fireEvent, waitFor, act } from '@testing-library/react';
import { SocialAccounts } from '@/components/publishing/accounts';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ReactNode } from 'react';

// Mock the hook
jest.mock('@/hooks/usePublishing', () => ({
  useSocialAccounts: jest.fn(),
  useDisconnectSocialAccount: jest.fn(),
}));

import { useSocialAccounts, useDisconnectSocialAccount } from '@/hooks/usePublishing';

const mockAccounts = [
  {
    id: 'account-1',
    workspace_id: 'workspace-1',
    platform: 'instagram',
    platform_user_id: 'ig_user_123',
    username: 'testuser_ig',
    email: 'test@example.com',
    profile_picture_url: 'https://example.com/pic.jpg',
    status: 'connected' as const,
    scopes: ['instagram_basic'],
    token_expires_at: '2025-12-31T00:00:00Z',
    connected_at: '2024-01-01T00:00:00Z',
    updated_at: '2024-01-01T00:00:00Z',
  },
  {
    id: 'account-2',
    workspace_id: 'workspace-1',
    platform: 'youtube',
    platform_user_id: 'yt_channel_456',
    username: 'testuser_yt',
    email: null,
    profile_picture_url: null,
    status: 'connected' as const,
    scopes: ['youtube.readonly'],
    token_expires_at: null,
    connected_at: '2024-01-15T00:00:00Z',
    updated_at: '2024-01-15T00:00:00Z',
  },
];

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

describe('SocialAccounts', () => {
  let mockUseSocialAccounts: any;
  let mockUseDisconnectSocialAccount: any;

  beforeEach(() => {
    mockUseSocialAccounts = {
      data: {
        items: mockAccounts,
        total: 2,
        page: 1,
        page_size: 10,
        total_pages: 1,
        has_next: false,
        has_prev: false,
      },
      isLoading: false,
      error: null,
      refetch: jest.fn(),
    };
    mockUseDisconnectSocialAccount = {
      mutateAsync: jest.fn().mockResolvedValue({ message: 'Account disconnected' }),
      isPending: false,
      isError: false,
    };

    (useSocialAccounts as jest.Mock).mockReturnValue(mockUseSocialAccounts);
    (useDisconnectSocialAccount as jest.Mock).mockReturnValue(mockUseDisconnectSocialAccount);
  });

  afterEach(() => {
    jest.clearAllMocks();
  });

  it('renders connected accounts list', () => {
    render(<SocialAccounts />, { wrapper: createWrapper() });

    expect(screen.getByText('Connected Social Accounts')).toBeInTheDocument();
    expect(screen.getByText('testuser_ig')).toBeInTheDocument();
    expect(screen.getByText('testuser_yt')).toBeInTheDocument();
    const instagramTexts = screen.getAllByText(/Instagram/);
    expect(instagramTexts.length).toBeGreaterThan(0);
    const youtubeTexts = screen.getAllByText(/YouTube/);
    expect(youtubeTexts.length).toBeGreaterThan(0);
    const connectedBadges = screen.getAllByText('Connected');
    expect(connectedBadges.length).toBe(2);
  });

  it('shows empty state when no accounts', () => {
    mockUseSocialAccounts.data = {
      items: [],
      total: 0,
      page: 1,
      page_size: 10,
      total_pages: 0,
      has_next: false,
      has_prev: false,
    };

    render(<SocialAccounts />, { wrapper: createWrapper() });

    expect(screen.getByText('No connected accounts')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Connect Your First Account/i })).toBeInTheDocument();
  });

  it('shows connect account button', () => {
    const onConnect = jest.fn();
    render(<SocialAccounts onConnect={onConnect} />, { wrapper: createWrapper() });

    const connectButton = screen.getByRole('button', { name: /Connect Account/i });
    expect(connectButton).toBeInTheDocument();

    fireEvent.click(connectButton);
    expect(onConnect).toHaveBeenCalled();
  });

  it('disconnects an account when clicking trash button', async () => {
    render(<SocialAccounts />, { wrapper: createWrapper() });

    // Click the disconnect (trash) button for the first account
    const disconnectButtons = screen.getAllByRole('button', { name: /Disconnect testuser_ig/i });
    expect(disconnectButtons.length).toBeGreaterThan(0);

    // Mock window.confirm to return true
    const originalConfirm = window.confirm;
    window.confirm = jest.fn(() => true);

    fireEvent.click(disconnectButtons[0]!);

    await waitFor(() => {
      expect(mockUseDisconnectSocialAccount.mutateAsync).toHaveBeenCalledWith('account-1');
    });

    window.confirm = originalConfirm;
  });

  it('shows loading state', () => {
    mockUseSocialAccounts.isLoading = true;

    render(<SocialAccounts />, { wrapper: createWrapper() });

    expect(screen.getByText(/Loading connected accounts/i)).toBeInTheDocument();
  });

  it('shows error state when API fails', () => {
    mockUseSocialAccounts.error = new Error('Failed to load');
    mockUseSocialAccounts.isLoading = false;

    render(<SocialAccounts />, { wrapper: createWrapper() });

    expect(screen.getByText(/Failed to load connected accounts/i)).toBeInTheDocument();
  });
});
