'use client';

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { api } from '@/lib/api';

// Types
export interface Story {
  id: string;
  workspace_id: string;
  owner_user_id?: string;
  template_id?: string;
  title: string;
  logline?: string;
  synopsis?: string;
  genre?: string;
  target_audience?: string;
  target_length_minutes?: number;
  content_profile: 'screenplay' | 'novel' | 'short_story' | 'series';
  status: 'draft' | 'generating' | 'review' | 'approved' | 'archived';
  version: number;
  media_asset_ids: string[];
  generation_config: Record<string, unknown>;
  story_metadata: Record<string, unknown>;
  created_at: string;
  updated_at: string;
}

export interface StoryDetail extends Story {
  template?: StoryTemplate;
  characters?: StoryCharacter[];
  beats?: StoryBeat[];
  generations?: StoryGeneration[];
}

export interface StoryTemplate {
  id: string;
  workspace_id?: string;
  name: string;
  description?: string;
  category?: string;
  structure: Record<string, unknown>;
  default_characters: Array<Record<string, unknown>>;
  default_beats: Array<Record<string, unknown>>;
  is_public: boolean;
  is_system: boolean;
  created_at: string;
  updated_at: string;
}

export interface StoryCharacter {
  id: string;
  story_id: string;
  name: string;
  archetype?: string;
  description?: string;
  personality_traits: string[];
  backstory?: string;
  goals: string[];
  conflicts: string[];
  visual_references: string[];
  metadata: Record<string, unknown>;
  sort_order: number;
  created_at: string;
  updated_at: string;
}

export interface StoryBeat {
  id: string;
  story_id: string;
  act_number: number;
  beat_number: number;
  title: string;
  description?: string;
  content_summary?: string;
  estimated_duration_seconds?: number;
  sort_order: number;
  metadata: Record<string, unknown>;
  created_at: string;
  updated_at: string;
}

export interface StoryGeneration {
  id: string;
  story_id: string;
  provider: string;
  model: string;
  prompt_version: string;
  input_payload: Record<string, unknown>;
  output_payload?: Record<string, unknown>;
  status: 'pending' | 'running' | 'completed' | 'failed';
  error_message?: string;
  tokens_used?: number;
  cost_usd?: number;
  started_at?: string;
  completed_at?: string;
  created_at: string;
}

export interface CreateBeatRequest {
  story_id: string;
  position: number;
  beat_type: string;
  title: string;
  description?: string;
  content_summary?: string;
  estimated_duration_seconds?: number;
  sort_order: number;
  metadata: Record<string, unknown>;
}

export interface UpdateBeatRequest {
  title?: string;
  description?: string;
  content_summary?: string;
  estimated_duration_seconds?: number;
  sort_order?: number;
  metadata?: Record<string, unknown>;
  beat_type?: string;
}

export interface CreateStoryRequest {
  workspace_id: string;
  template_id?: string;
  title: string;
  description?: string;
  content_profile: 'screenplay' | 'novel' | 'short_story' | 'series';
  media_asset_ids: string[];
  generation_config?: Record<string, unknown>;
}

export interface UpdateStoryRequest {
  title?: string;
  description?: string;
  content_profile?: 'screenplay' | 'novel' | 'short_story' | 'series';
  status?: 'draft' | 'generating' | 'review' | 'approved' | 'archived';
  generation_config?: Record<string, unknown>;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
  has_next: boolean;
  has_prev: boolean;
}

export interface StoryListParams {
  page?: number;
  page_size?: number;
  status?: string;
  content_profile?: string;
  workspace_id?: string;
}

// Query keys
export const storyKeys = {
  all: ['stories'] as const,
  lists: () => [...storyKeys.all, 'list'] as const,
  list: (params: StoryListParams) => [...storyKeys.lists(), params] as const,
  details: () => [...storyKeys.all, 'detail'] as const,
  detail: (id: string) => [...storyKeys.details(), id] as const,
  characters: (storyId: string) => [...storyKeys.detail(storyId), 'characters'] as const,
  beats: (storyId: string) => [...storyKeys.detail(storyId), 'beats'] as const,
  generations: (storyId: string) => [...storyKeys.detail(storyId), 'generations'] as const,
};

// API functions
const storyApi = {
  list: async (params: StoryListParams): Promise<PaginatedResponse<Story>> => {
    const searchParams = new URLSearchParams();
    if (params.page) searchParams.set('page', params.page.toString());
    if (params.page_size) searchParams.set('page_size', params.page_size.toString());
    if (params.status) searchParams.set('status', params.status);
    if (params.content_profile) searchParams.set('content_profile', params.content_profile);
    if (params.workspace_id) searchParams.set('workspace_id', params.workspace_id);

    return api.get(`/stories?${searchParams.toString()}`);
  },

  get: async (id: string): Promise<StoryDetail> => {
    return api.get(`/stories/${id}`);
  },

  getDetail: async (id: string): Promise<StoryDetail> => {
    return api.get(`/stories/${id}/detail`);
  },

  create: async (data: CreateStoryRequest): Promise<Story> => {
    return api.post('/stories', data);
  },

  update: async (id: string, data: UpdateStoryRequest): Promise<Story> => {
    return api.patch(`/stories/${id}`, data);
  },

  delete: async (id: string): Promise<{ message: string }> => {
    return api.delete(`/stories/${id}`);
  },

  createBeat: async (storyId: string, data: CreateBeatRequest): Promise<StoryBeat> => {
    return api.post(`/stories/${storyId}/beats`, data);
  },

  updateBeat: async ({
    storyId,
    beatId,
    data,
  }: {
    storyId: string;
    beatId: string;
    data: UpdateBeatRequest;
  }): Promise<StoryBeat> => {
    return api.patch(`/stories/${storyId}/beats/${beatId}`, data);
  },

  deleteBeat: async ({ storyId, beatId }: { storyId: string; beatId: string }): Promise<{ message: string }> => {
    return api.delete(`/stories/${storyId}/beats/${beatId}`);
  },

  generate: async (id: string, config?: Record<string, unknown>): Promise<StoryGeneration> => {
    return api.post(`/stories/${id}/generate`, config || {});
  },

  export: async (id: string, format: string): Promise<any> => {
    return api.post(`/stories/${id}/export`, { format });
  },
};

// Hooks
export function useStories(params: StoryListParams = {}) {
  return useQuery({
    queryKey: storyKeys.list(params),
    queryFn: () => storyApi.list(params),
    staleTime: 30000,
  });
}

export function useStory(id: string) {
  return useQuery({
    queryKey: storyKeys.detail(id),
    queryFn: () => storyApi.get(id),
    enabled: !!id,
    staleTime: 30000,
  });
}

export function useStoryDetail(id: string) {
  return useQuery({
    queryKey: storyKeys.detail(id),
    queryFn: () => storyApi.getDetail(id),
    enabled: !!id,
    staleTime: 30000,
  });
}

export function useStoryCharacters(storyId: string) {
  return useQuery({
    queryKey: storyKeys.characters(storyId),
    queryFn: () => api.get<StoryCharacter[]>(`/stories/${storyId}/characters`),
    enabled: !!storyId,
    staleTime: 30000,
  });
}

export function useStoryBeats(storyId: string) {
  return useQuery({
    queryKey: storyKeys.beats(storyId),
    queryFn: () => api.get<StoryBeat[]>(`/stories/${storyId}/beats`),
    enabled: !!storyId,
    staleTime: 30000,
  });
}

export function useCreateStory() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (data: CreateStoryRequest) => storyApi.create(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: storyKeys.lists() });
    },
  });
}

export function useUpdateStory() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: UpdateStoryRequest }) =>
      storyApi.update(id, data),
    onSuccess: (updatedStory) => {
      queryClient.setQueryData(storyKeys.detail(updatedStory.id), updatedStory);
      queryClient.invalidateQueries({ queryKey: storyKeys.lists() });
    },
  });
}

export function useDeleteStory() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (id: string) => storyApi.delete(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: storyKeys.lists() });
    },
  });
}

export function useCreateBeat(storyId: string) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (data: CreateBeatRequest) => storyApi.createBeat(storyId, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: storyKeys.beats(storyId) });
    },
  });
}

export function useUpdateBeat(storyId: string) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ beatId, data }: { beatId: string; data: UpdateBeatRequest }) =>
      storyApi.updateBeat({ storyId, beatId, data }),
    onSuccess: (updatedBeat) => {
      queryClient.setQueryData(storyKeys.detail(updatedBeat.story_id), (old: StoryDetail | undefined) => {
        if (!old) return old;
        if (old.beats) {
          old.beats = old.beats.map((b) => (b.id === updatedBeat.id ? updatedBeat : b));
        }
        return old;
      });
      queryClient.invalidateQueries({ queryKey: storyKeys.beats(storyId) });
    },
  });
}

export function useDeleteBeat(storyId: string) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ beatId }: { beatId: string }) => storyApi.deleteBeat({ storyId, beatId }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: storyKeys.beats(storyId) });
    },
  });
}

export function useExportStory() {
  return useMutation({
    mutationFn: ({ id, format }: { id: string; format: string }) => storyApi.export(id, format),
  });
}
