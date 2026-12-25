// Story hooks tests for STORY-001

import { renderHook, act, waitFor } from '@testing-library/react';
import {
  useStories,
  useStory,
  useStoryDetail,
  useCreateStory,
  useUpdateStory,
  useDeleteStory,
  storyKeys,
} from '@/hooks/useStory';
import { api } from '@/lib/api';
import { useUserStore, getUser } from '@/store/user-store';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ReactNode } from 'react';

// Mock the api module
jest.mock('@/lib/api', () => ({
  api: {
    get: jest.fn(),
    post: jest.fn(),
    patch: jest.fn(),
    delete: jest.fn(),
  },
}));

// Mock the user store
jest.mock('@/store/user-store', () => ({
  useUserStore: jest.fn(),
  getUser: jest.fn(),
}));

const mockUser = {
  id: 'user-123',
  email: 'test@example.com',
  name: 'Test User',
  role: 'member',
  workspace_id: 'workspace-123',
  preferences: {
    theme: 'system',
    density: 'comfortable',
    animations: true,
    reducedMotion: false,
    language: 'en',
    dateFormat: 'MM/DD/YYYY',
    timeFormat: '12h',
    notifications: {
      email: { projectUpdates: true, comments: true, mentions: true, exports: true, marketing: false },
      push: { projectUpdates: true, comments: true, mentions: true, exports: true },
      inApp: { projectUpdates: true, comments: true, mentions: true, exports: true },
    },
  },
  createdAt: '2024-01-01T00:00:00Z',
  updatedAt: '2024-01-01T00:00:00Z',
};

const mockStory = {
  id: 'story-123',
  workspace_id: 'workspace-123',
  owner_user_id: 'user-123',
  template_id: 'template-123',
  title: 'Test Story',
  logline: 'A test story logline',
  synopsis: 'A test story synopsis',
  genre: 'drama',
  target_audience: 'adults',
  target_length_minutes: 10,
  content_profile: 'screenplay' as const,
  status: 'draft' as const,
  version: 1,
  media_asset_ids: [],
  generation_config: {},
  story_metadata: {},
  created_at: '2024-01-01T00:00:00Z',
  updated_at: '2024-01-01T00:00:00Z',
};

const mockPaginatedResponse = {
  items: [mockStory],
  total: 1,
  page: 1,
  page_size: 10,
  total_pages: 1,
  has_next: false,
  has_prev: false,
};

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

describe('useStories', () => {
  beforeEach(() => {
    jest.clearAllMocks();
    (useUserStore as jest.Mock).mockReturnValue({ user: mockUser });
    (getUser as jest.Mock).mockReturnValue(mockUser);
  });

  it('fetches stories for the current workspace', async () => {
    (api.get as jest.Mock).mockResolvedValue(mockPaginatedResponse);

    const { result } = renderHook(() => useStories({ workspace_id: 'workspace-123' }), {
      wrapper: createWrapper(),
    });

    expect(result.current.isLoading).toBe(true);

    await waitFor(() => expect(result.current.isSuccess).toBe(true));

    expect(api.get).toHaveBeenCalledWith('/stories?workspace_id=workspace-123');
    expect(result.current.data?.items).toHaveLength(1);
    expect(result.current.data?.items[0].title).toBe('Test Story');
  });

  it('returns error when API fails', async () => {
    (api.get as jest.Mock).mockRejectedValue(new Error('Network error'));

    const { result } = renderHook(() => useStories({ workspace_id: 'workspace-123' }), {
      wrapper: createWrapper(),
    });

    await waitFor(() => expect(result.current.isError).toBe(true));
    expect(result.current.error).toBeInstanceOf(Error);
  });
});

describe('useStory', () => {
  beforeEach(() => {
    jest.clearAllMocks();
    (useUserStore as jest.Mock).mockReturnValue({ user: mockUser });
  });

  it('fetches a single story by ID', async () => {
    (api.get as jest.Mock).mockResolvedValue(mockStory);

    const { result } = renderHook(() => useStory('story-123'), {
      wrapper: createWrapper(),
    });

    await waitFor(() => expect(result.current.isSuccess).toBe(true));

    expect(api.get).toHaveBeenCalledWith('/stories/story-123');
    expect(result.current.data?.title).toBe('Test Story');
  });

  it('does not fetch when no ID is provided', () => {
    const { result } = renderHook(() => useStory(''), {
      wrapper: createWrapper(),
    });

    expect(result.current.isSuccess).toBe(false);
    expect(api.get).not.toHaveBeenCalled();
  });
});

describe('useStoryDetail', () => {
  const mockStoryDetail = {
    ...mockStory,
    template: {
      id: 'template-123',
      workspace_id: 'workspace-123',
      name: 'Hero\'s Journey',
      description: 'Classic story structure',
      category: 'screenplay',
      structure: {},
      default_characters: [],
      default_beats: [],
      is_public: true,
      is_system: true,
      created_at: '2024-01-01T00:00:00Z',
      updated_at: '2024-01-01T00:00:00Z',
    },
    beats: [],
    characters: [],
    generations: [],
  };

  beforeEach(() => {
    jest.clearAllMocks();
    (useUserStore as jest.Mock).mockReturnValue({ user: mockUser });
  });

  it('fetches story detail with template and relations', async () => {
    (api.get as jest.Mock).mockResolvedValue(mockStoryDetail);

    const { result } = renderHook(() => useStoryDetail('story-123'), {
      wrapper: createWrapper(),
    });

    await waitFor(() => expect(result.current.isSuccess).toBe(true));

    expect(api.get).toHaveBeenCalledWith('/stories/story-123/detail');
    expect(result.current.data?.template?.name).toBe("Hero's Journey");
    expect(result.current.data?.beats).toEqual([]);
    expect(result.current.data?.characters).toEqual([]);
  });
});

describe('useCreateStory', () => {
  beforeEach(() => {
    jest.clearAllMocks();
    (useUserStore as jest.Mock).mockReturnValue({ user: mockUser });
    (getUser as jest.Mock).mockReturnValue(mockUser);
  });

  it('creates a story with workspace_id from user store', async () => {
    const mockCreateRequest = {
      workspace_id: 'workspace-123',
      template_id: 'template-123',
      title: 'New Story',
      description: 'A new test story',
      content_profile: 'screenplay',
      media_asset_ids: [],
      generation_config: {},
    };

    (api.post as jest.Mock).mockResolvedValue(mockStory);

    const { result } = renderHook(() => useCreateStory(), {
      wrapper: createWrapper(),
    });

    await act(async () => {
      await result.current.mutateAsync(mockCreateRequest);
    });

    expect(api.post).toHaveBeenCalledWith('/stories', {
      workspace_id: 'workspace-123',
      template_id: 'template-123',
      title: 'New Story',
      description: 'A new test story',
      content_profile: 'screenplay',
      media_asset_ids: [],
      generation_config: {},
    });
  });
});

describe('useUpdateStory', () => {
  beforeEach(() => {
    jest.clearAllMocks();
    (useUserStore as jest.Mock).mockReturnValue({ user: mockUser });
  });

  it('updates a story by ID', async () => {
    const updatedStory = { ...mockStory, title: 'Updated Story' };
    (api.patch as jest.Mock).mockResolvedValue(updatedStory);

    const { result } = renderHook(() => useUpdateStory(), {
      wrapper: createWrapper(),
    });

    await act(async () => {
      await result.current.mutateAsync({
        id: 'story-123',
        data: { title: 'Updated Story' },
      });
    });

    expect(api.patch).toHaveBeenCalledWith('/stories/story-123', { title: 'Updated Story' });
  });
});

describe('useDeleteStory', () => {
  beforeEach(() => {
    jest.clearAllMocks();
    (useUserStore as jest.Mock).mockReturnValue({ user: mockUser });
  });

  it('deletes a story by ID', async () => {
    (api.delete as jest.Mock).mockResolvedValue({ message: 'Story deleted successfully' });

    const { result } = renderHook(() => useDeleteStory(), {
      wrapper: createWrapper(),
    });

    await act(async () => {
      await result.current.mutateAsync('story-123');
    });

    expect(api.delete).toHaveBeenCalledWith('/stories/story-123');
  });
});
