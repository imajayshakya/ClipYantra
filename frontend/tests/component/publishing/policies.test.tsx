// PUB-001 tests for PublishingPolicies component

import { render, screen, fireEvent, waitFor, act } from '@testing-library/react';
import { PublishingPolicies } from '@/components/publishing/policies';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ReactNode } from 'react';

// Mock the hooks
jest.mock('@/hooks/usePublishing', () => ({
  usePublishingPolicies: jest.fn(),
  useCreatePublishingPolicy: jest.fn(),
  useUpdatePublishingPolicy: jest.fn(),
}));

import {
  usePublishingPolicies,
  useCreatePublishingPolicy,
  useUpdatePublishingPolicy,
} from '@/hooks/usePublishing';

const mockPolicies = [
  {
    id: 'policy-1',
    workspace_id: 'workspace-1',
    social_account_id: 'account-1',
    category: 'default',
    mode: 'manual' as const,
    auto_publish_enabled: false,
    require_approval: true,
    created_at: '2024-01-01T00:00:00Z',
    updated_at: '2024-01-01T00:00:00Z',
  },
];

const mockSocialAccounts = [{ id: 'account-1', username: 'testuser_ig', platform: 'instagram' }];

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

describe('PublishingPolicies', () => {
  let mockUsePublishingPolicies: any;
  let mockUseCreatePublishingPolicy: any;
  let mockUseUpdatePublishingPolicy: any;

  beforeEach(() => {
    mockUsePublishingPolicies = {
      data: mockPolicies,
      isLoading: false,
      error: null,
      refetch: jest.fn(),
    };
    mockUseCreatePublishingPolicy = {
      mutateAsync: jest.fn().mockResolvedValue(mockPolicies[0]),
      isPending: false,
      isError: false,
    };
    mockUseUpdatePublishingPolicy = {
      mutateAsync: jest.fn().mockResolvedValue({ ...mockPolicies[0], mode: 'automatic' as const }),
      isPending: false,
      isError: false,
    };

    (usePublishingPolicies as jest.Mock).mockReturnValue(mockUsePublishingPolicies);
    (useCreatePublishingPolicy as jest.Mock).mockReturnValue(mockUseCreatePublishingPolicy);
    (useUpdatePublishingPolicy as jest.Mock).mockReturnValue(mockUseUpdatePublishingPolicy);
  });

  afterEach(() => {
    jest.clearAllMocks();
  });

  it('renders publishing policies heading', () => {
    render(<PublishingPolicies socialAccounts={mockSocialAccounts} />, {
      wrapper: createWrapper(),
    });

    expect(screen.getByText('Publishing Policies')).toBeInTheDocument();
  });

  it('shows default policy creation form', () => {
    render(<PublishingPolicies socialAccounts={mockSocialAccounts} />, {
      wrapper: createWrapper(),
    });

    expect(screen.getByLabelText(/Mode:/i)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Create Policy/i })).toBeInTheDocument();
  });

  it('creates a policy when Create Policy clicked', async () => {
    render(<PublishingPolicies socialAccounts={mockSocialAccounts} />, {
      wrapper: createWrapper(),
    });

    // Select automatic mode
    const modeSelect = screen.getByLabelText(/Mode:/i) as HTMLSelectElement;
    fireEvent.change(modeSelect, { target: { value: 'automatic' } });

    fireEvent.click(screen.getByRole('button', { name: /Create Policy/i }));

    await waitFor(() => {
      expect(mockUseCreatePublishingPolicy.mutateAsync).toHaveBeenCalledWith({
        category: 'default',
        mode: 'automatic',
      });
    });
  });

  it('shows account policies list', () => {
    render(<PublishingPolicies socialAccounts={mockSocialAccounts} />, {
      wrapper: createWrapper(),
    });

    expect(screen.getByText('Account Policies')).toBeInTheDocument();
    expect(screen.getByText('testuser_ig')).toBeInTheDocument();
    const manualTexts = screen.getAllByText('Manual');
    expect(manualTexts.length).toBeGreaterThan(0);
  });

  it('shows empty state when no policies', () => {
    mockUsePublishingPolicies.data = [];

    render(<PublishingPolicies socialAccounts={mockSocialAccounts} />, {
      wrapper: createWrapper(),
    });

    expect(screen.getByText('No publishing policies configured.')).toBeInTheDocument();
  });

  it('shows loading state', () => {
    mockUsePublishingPolicies.isLoading = true;

    render(<PublishingPolicies socialAccounts={mockSocialAccounts} />, {
      wrapper: createWrapper(),
    });

    expect(screen.getByText(/Loading publishing policies/i)).toBeInTheDocument();
  });

  it('shows error state when API fails', () => {
    mockUsePublishingPolicies.error = new Error('Failed to load');
    mockUsePublishingPolicies.isLoading = false;

    render(<PublishingPolicies socialAccounts={mockSocialAccounts} />, {
      wrapper: createWrapper(),
    });

    expect(screen.getByText(/Failed to load publishing policies/i)).toBeInTheDocument();
  });

  it('updates a policy when edit button clicked', async () => {
    render(<PublishingPolicies socialAccounts={mockSocialAccounts} />, {
      wrapper: createWrapper(),
    });

    // Click edit button for the policy
    fireEvent.click(screen.getByRole('button', { name: /Edit policy for testuser_ig/i }));

    // Select automatic mode
    const modeSelect = screen.getByLabelText(/Mode:/i) as HTMLSelectElement;
    fireEvent.change(modeSelect, { target: { value: 'automatic' } });

    fireEvent.click(screen.getByRole('button', { name: /Save/i }));

    await waitFor(() => {
      expect(mockUseUpdatePublishingPolicy.mutateAsync).toHaveBeenCalledWith({
        id: 'policy-1',
        data: { mode: 'automatic' },
      });
    });
  });
});
