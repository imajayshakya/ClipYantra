// PUB-003 tests for PolicyRules component

import { render, screen, fireEvent, waitFor, act } from '@testing-library/react';
import { PolicyRules } from '@/components/publishing/policy-rules';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ReactNode } from 'react';

// Mock the hooks
jest.mock('@/hooks/usePublishing', () => ({
  usePolicyRules: jest.fn(),
  useCreatePolicyRule: jest.fn(),
}));

import { usePolicyRules, useCreatePolicyRule } from '@/hooks/usePublishing';

const mockPolicyRule = {
  id: 'rule-1',
  policy_id: 'policy-1',
  condition_type: 'clip_count',
  condition_value: '5',
  action: 'auto_publish',
  priority: 1,
  created_at: '2024-01-01T00:00:00Z',
};

const mockPolicyRuleList = {
  items: [mockPolicyRule],
  total: 1,
};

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

describe('PolicyRules', () => {
  let mockUsePolicyRules: any;
  let mockUseCreatePolicyRule: any;

  beforeEach(() => {
    mockUsePolicyRules = {
      data: mockPolicyRuleList,
      isLoading: false,
      error: null,
      refetch: jest.fn(),
    };
    mockUseCreatePolicyRule = {
      mutateAsync: jest.fn().mockResolvedValue(mockPolicyRule),
      isPending: false,
      isError: false,
    };

    (usePolicyRules as jest.Mock).mockReturnValue(mockUsePolicyRules);
    (useCreatePolicyRule as jest.Mock).mockReturnValue(mockUseCreatePolicyRule);
  });

  afterEach(() => {
    jest.clearAllMocks();
  });

  it('renders policy rules heading', () => {
    render(<PolicyRules policyId="policy-1" />, { wrapper: createWrapper() });

    expect(screen.getByRole('heading', { name: 'Auto-Publish Policy Rules' })).toBeInTheDocument();
  });

  it('shows rule list items', () => {
    render(<PolicyRules policyId="policy-1" />, { wrapper: createWrapper() });

    expect(screen.getByText('clip_count')).toBeInTheDocument();
    expect(screen.getByText(/5/)).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: 'Auto-Publish Policy Rules' })).toBeInTheDocument();
    expect(screen.getByText(/Priority: 1/)).toBeInTheDocument();
  });

  it('shows empty state when no rules', () => {
    mockUsePolicyRules.data = { items: [], total: 0 };

    render(<PolicyRules policyId="policy-1" />, { wrapper: createWrapper() });

    expect(screen.getByText(/No auto-publish rules configured/i)).toBeInTheDocument();
  });

  it('shows loading state', () => {
    mockUsePolicyRules.isLoading = true;
    mockUsePolicyRules.data = null;

    render(<PolicyRules policyId="policy-1" />, { wrapper: createWrapper() });

    expect(screen.getByText(/Loading policy rules/i)).toBeInTheDocument();
  });

  it('shows error state when API fails', () => {
    mockUsePolicyRules.error = new Error('Failed to load');
    mockUsePolicyRules.isLoading = false;
    mockUsePolicyRules.data = null;

    render(<PolicyRules policyId="policy-1" />, { wrapper: createWrapper() });

    expect(screen.getByText(/Failed to load policy rules/i)).toBeInTheDocument();
  });

  it('shows add rule form', () => {
    render(<PolicyRules policyId="policy-1" />, { wrapper: createWrapper() });

    expect(screen.getByLabelText(/Condition Type/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/Condition Value/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/Action/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/Priority/i)).toBeInTheDocument();
  });

  it('creates a rule with valid data', async () => {
    render(<PolicyRules policyId="policy-1" />, { wrapper: createWrapper() });

    const conditionSelect = screen.getByLabelText(/Condition Type/i) as HTMLSelectElement;
    fireEvent.change(conditionSelect, { target: { value: 'engagement_threshold' } });

    const valueInput = screen.getByPlaceholderText(/e\.g\. 5/i) as HTMLInputElement;
    fireEvent.change(valueInput, { target: { value: '100' } });

    const actionSelect = screen.getByLabelText(/Action/i) as HTMLSelectElement;
    fireEvent.change(actionSelect, { target: { value: 'require_approval' } });

    const priorityInput = screen.getByPlaceholderText(/1/i) as HTMLInputElement;
    fireEvent.change(priorityInput, { target: { value: '2' } });

    fireEvent.click(screen.getByRole('button', { name: /Add Rule/i }));

    await waitFor(() => {
      expect(mockUseCreatePolicyRule.mutateAsync).toHaveBeenCalledWith({
        policyId: 'policy-1',
        data: {
          condition_type: 'engagement_threshold',
          condition_value: '100',
          action: 'require_approval',
          priority: 2,
        },
      });
    });
  });

  it('refetches rules after create', async () => {
    render(<PolicyRules policyId="policy-1" />, { wrapper: createWrapper() });

    const conditionSelect = screen.getByLabelText(/Condition Type/i) as HTMLSelectElement;
    fireEvent.click(conditionSelect);
    fireEvent.click(screen.getByText('Clip Count'));

    fireEvent.click(screen.getByRole('button', { name: /Add Rule/i }));

    await waitFor(() => {
      expect(mockUsePolicyRules.refetch).toHaveBeenCalled();
    });
  });
});

export default PolicyRules;
