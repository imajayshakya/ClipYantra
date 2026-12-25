'use client';

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { api } from '@/lib/api';

// ============================================================================
// Types
// ============================================================================

export interface CharacterTrait {
  key: string;
  value: string;
}

export interface VoiceReference {
  key: string;
  url: string;
  name: string;
  duration?: number;
}

export interface VisualReference {
  key: string;
  url: string;
  name: string;
  mimeType: string;
  width?: number;
  height?: number;
}

export interface BaseCharacter {
  id: string;
  workspace_id: string;
  story_id: string | null;
  name: string;
  role: string;
  description?: string;
  backstory?: string;
  traits: Record<string, unknown>;
  voice_reference_key?: string;
  visual_reference_key?: string;
  visual_references?: string[];
  metadata: Record<string, unknown>;
  sort_order: number;
  created_at: string;
  updated_at: string;
}

export interface LibraryCharacter extends BaseCharacter {
  story_id: null;
}

export interface StoryCharacter extends BaseCharacter {
  story_id: string;
}

export interface CharacterResponse {
  items: BaseCharacter[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
  has_next: boolean;
  has_prev: boolean;
}

export interface CreateCharacterRequest {
  workspace_id: string;
  name: string;
  role: string;
  description?: string;
  backstory?: string;
  traits?: Record<string, unknown>;
  voice_reference_key?: string;
  visual_reference_key?: string;
  visual_references?: string[];
  metadata?: Record<string, unknown>;
}

export interface UpdateCharacterRequest {
  name?: string;
  role?: string;
  description?: string;
  backstory?: string;
  traits?: Record<string, unknown>;
  voice_reference_key?: string | null;
  visual_reference_key?: string | null;
  visual_references?: string[];
  metadata?: Record<string, unknown>;
}

export interface AddCharacterToStoryRequest {
  workspace_id: string;
  name: string;
  role: string;
  description?: string;
  backstory?: string;
  traits?: Record<string, unknown>;
  voice_reference_key?: string;
  visual_reference_key?: string;
  visual_references?: string[];
  metadata?: Record<string, unknown>;
}

// ============================================================================
// Query Keys
// ============================================================================

export const characterKeys = {
  all: ['characters'] as const,
  library: (workspaceId: string) => [...characterKeys.all, 'library', workspaceId] as const,
  story: (storyId: string) => [...characterKeys.all, 'story', storyId] as const,
  detail: (characterId: string) => [...characterKeys.all, 'detail', characterId] as const,
};

// ============================================================================
// API Functions
// ============================================================================

const characterApi = {
  // Library (workspace-scoped) characters
  getLibraryCharacters: async (
    workspaceId: string,
    params?: {
      page?: number;
      page_size?: number;
    }
  ): Promise<CharacterResponse> => {
    const searchParams = new URLSearchParams();
    if (params?.page) searchParams.set('page', params.page.toString());
    if (params?.page_size) searchParams.set('page_size', params.page_size.toString());
    return api.get(`/workspaces/${workspaceId}/characters?${searchParams.toString()}`);
  },

  createLibraryCharacter: async (
    workspaceId: string,
    data: CreateCharacterRequest
  ): Promise<LibraryCharacter> => {
    return api.post(`/workspaces/${workspaceId}/characters`, data);
  },

  // Story-scoped characters
  getStoryCharacters: async (
    storyId: string,
    params?: {
      page?: number;
      page_size?: number;
    }
  ): Promise<CharacterResponse> => {
    const searchParams = new URLSearchParams();
    if (params?.page) searchParams.set('page', params.page.toString());
    if (params?.page_size) searchParams.set('page_size', params.page_size.toString());
    return api.get(`/stories/${storyId}/characters?${searchParams.toString()}`);
  },

  addCharacterToStory: async (
    storyId: string,
    data: AddCharacterToStoryRequest
  ): Promise<StoryCharacter> => {
    return api.post(`/stories/${storyId}/characters`, data);
  },

  // Character by ID
  getCharacter: async (characterId: string): Promise<BaseCharacter> => {
    return api.get(`/characters/${characterId}`);
  },

  updateCharacter: async (
    characterId: string,
    data: UpdateCharacterRequest
  ): Promise<BaseCharacter> => {
    return api.patch(`/characters/${characterId}`, data);
  },

  deleteCharacter: async (characterId: string): Promise<{ message: string }> => {
    return api.delete(`/characters/${characterId}`);
  },

  // Remove character from story (keeps library copy)
  removeCharacterFromStory: async (
    storyId: string,
    characterId: string
  ): Promise<{ message: string }> => {
    return api.delete(`/stories/${storyId}/characters/${characterId}`);
  },
};

// ============================================================================
// Hooks
// ============================================================================

// --- Library Characters (workspace-scoped) ---

export function useWorkspaceCharacters(
  workspaceId: string,
  params?: { page?: number; page_size?: number }
) {
  return useQuery({
    queryKey: characterKeys.library(workspaceId),
    queryFn: () => characterApi.getLibraryCharacters(workspaceId, params),
    enabled: !!workspaceId,
    staleTime: 30000,
  });
}

export function useCreateLibraryCharacter() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ workspaceId, data }: { workspaceId: string; data: CreateCharacterRequest }) =>
      characterApi.createLibraryCharacter(workspaceId, data),
    onSuccess: (newCharacter, { workspaceId }) => {
      queryClient.invalidateQueries({ queryKey: characterKeys.library(workspaceId) });
      queryClient.setQueryData(characterKeys.detail(newCharacter.id), newCharacter);
    },
  });
}

// --- Story Characters (story-scoped) ---

export function useStoryCharacters(
  storyId: string,
  params?: { page?: number; page_size?: number }
) {
  return useQuery({
    queryKey: characterKeys.story(storyId),
    queryFn: () => characterApi.getStoryCharacters(storyId, params),
    enabled: !!storyId,
    staleTime: 30000,
  });
}

export function useAddCharacterToStory() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ storyId, data }: { storyId: string; data: AddCharacterToStoryRequest }) =>
      characterApi.addCharacterToStory(storyId, data),
    onSuccess: (newCharacter, { storyId }) => {
      queryClient.invalidateQueries({ queryKey: characterKeys.story(storyId) });
      queryClient.setQueryData(characterKeys.detail(newCharacter.id), newCharacter);
    },
  });
}

export function useRemoveCharacterFromStory() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ storyId, characterId }: { storyId: string; characterId: string }) =>
      characterApi.removeCharacterFromStory(storyId, characterId),
    onSuccess: (_, { storyId, characterId }) => {
      queryClient.invalidateQueries({ queryKey: characterKeys.story(storyId) });
      queryClient.removeQueries({ queryKey: characterKeys.detail(characterId) });
    },
  });
}

// --- Character Detail ---

export function useCharacter(characterId: string) {
  return useQuery({
    queryKey: characterKeys.detail(characterId),
    queryFn: () => characterApi.getCharacter(characterId),
    enabled: !!characterId,
    staleTime: 30000,
  });
}

export function useUpdateCharacter() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ characterId, data }: { characterId: string; data: UpdateCharacterRequest }) =>
      characterApi.updateCharacter(characterId, data),
    onSuccess: (updatedCharacter) => {
      queryClient.setQueryData(characterKeys.detail(updatedCharacter.id), updatedCharacter);
      // Invalidate both library and story lists since we don't know which one
      queryClient.invalidateQueries({ queryKey: characterKeys.all });
    },
  });
}

export function useDeleteCharacter() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (characterId: string) => characterApi.deleteCharacter(characterId),
    onSuccess: (_, characterId) => {
      queryClient.removeQueries({ queryKey: characterKeys.detail(characterId) });
      queryClient.invalidateQueries({ queryKey: characterKeys.all });
    },
  });
}

// ============================================================================
// Utility Functions
// ============================================================================

/**
 * Convert traits object to array of key-value pairs for editing
 */
export function traitsToArray(traits: Record<string, unknown>): CharacterTrait[] {
  return Object.entries(traits).map(([key, value]) => ({
    key,
    value: String(value),
  }));
}

/**
 * Convert array of key-value pairs back to traits object
 */
export function arrayToTraits(traits: CharacterTrait[]): Record<string, unknown> {
  const result: Record<string, unknown> = {};
  traits.forEach((trait) => {
    if (trait.key.trim()) {
      // Try to parse as JSON for complex values, fallback to string
      try {
        result[trait.key] = JSON.parse(trait.value);
      } catch {
        result[trait.key] = trait.value;
      }
    }
  });
  return result;
}

/**
 * Get trait display value (handles nested objects)
 */
export function getTraitDisplayValue(value: unknown): string {
  if (typeof value === 'string') return value;
  if (typeof value === 'number' || typeof value === 'boolean') return String(value);
  if (Array.isArray(value)) return value.join(', ');
  if (value && typeof value === 'object') return JSON.stringify(value);
  return '';
}

/**
 * Check if character is a library character (not attached to a story)
 */
export function isLibraryCharacter(character: BaseCharacter): boolean {
  return character.story_id === null;
}

/**
 * Check if character is a story character
 */
export function isStoryCharacter(character: BaseCharacter): boolean {
  return character.story_id !== null;
}

/**
 * Sort characters by sort_order then name
 */
export function sortCharacters(characters: BaseCharacter[]): BaseCharacter[] {
  return [...characters].sort((a, b) => {
    if (a.sort_order !== b.sort_order) {
      return a.sort_order - b.sort_order;
    }
    return a.name.localeCompare(b.name);
  });
}
