'use client';

import { useCallback, useMemo, useState } from 'react';
import { useForm, Controller } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import {
  Plus,
  Search,
  Users,
  Heart,
  Brain,
  Target,
  AlertTriangle,
  Sparkles,
  Trash2,
  Edit,
  Copy,
  X,
  Check,
  Filter,
  ChevronDown,
  ChevronUp,
} from '@/components/ui/icons';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Textarea } from '@/components/ui/textarea';
import { Badge } from '@/components/ui/badge';
import { Select } from '@/components/ui/select';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { cn } from '@/lib/utils';
import { CharacterCard, type CharacterFormData } from './CharacterCard';
import {
  useWorkspaceCharacters,
  useStoryCharacters,
  useCreateLibraryCharacter,
  useAddCharacterToStory,
  useUpdateCharacter,
  useDeleteCharacter,
  useRemoveCharacterFromStory,
  type BaseCharacter,
  type CreateCharacterRequest,
  type CharacterTrait,
  traitsToArray,
  arrayToTraits,
} from '@/hooks/useCharacters';
import { useAuth } from '@/hooks/use-auth';

// ============================================================================
// Types & Schemas
// ============================================================================

const archetypes = [
  { value: 'protagonist', label: 'Protagonist' },
  { value: 'antagonist', label: 'Antagonist' },
  { value: 'mentor', label: 'Mentor' },
  { value: 'ally', label: 'Ally' },
  { value: 'love_interest', label: 'Love Interest' },
  { value: 'trickster', label: 'Trickster' },
  { value: 'guardian', label: 'Guardian' },
  { value: 'herald', label: 'Herald' },
  { value: 'shapeshifter', label: 'Shapeshifter' },
  { value: 'shadow', label: 'Shadow' },
  { value: 'custom', label: 'Custom' },
] as const;

export type Archetype = (typeof archetypes)[number]['value'];

const characterCreateSchema = z.object({
  name: z.string().min(1, 'Name is required').max(100),
  role: z.enum(archetypes.map((a) => a.value) as [Archetype, ...Archetype[]]).default('custom'),
  description: z.string().max(2000).optional(),
  backstory: z.string().max(5000).optional(),
  goals: z.array(z.string()).optional(),
  conflicts: z.array(z.string()).optional(),
  visualReferences: z.array(z.string()).optional(),
  voiceReferenceKey: z.string().optional().nullable(),
  visualReferenceKey: z.string().optional().nullable(),
});

export type CharacterCreateFormData = z.infer<typeof characterCreateSchema>;

interface CharacterPanelProps {
  workspaceId: string;
  storyId?: string;
  readOnly?: boolean;
  defaultTab?: 'library' | 'story';
  onCharacterSelect?: (character: BaseCharacter | null) => void;
}

// ============================================================================
// Character Panel Component
// ============================================================================

export function CharacterPanel({
  workspaceId,
  storyId,
  readOnly = false,
  defaultTab = 'library',
  onCharacterSelect,
}: CharacterPanelProps) {
  const { user } = useAuth();
  const [activeTab, setActiveTab] = useState<'library' | 'story'>(defaultTab);
  const [showCreateForm, setShowCreateForm] = useState(false);
  const [editingCharacterId, setEditingCharacterId] = useState<string | null>(null);
  const [selectedCharacterId, setSelectedCharacterId] = useState<string | null>(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [filterArchetype, setFilterArchetype] = useState<string>('all');

  // Fetch data
  const {
    data: libraryData,
    isLoading: libraryLoading,
    isError: libraryError,
    refetch: refetchLibrary,
  } = useWorkspaceCharacters(workspaceId);
  const {
    data: storyData,
    isLoading: storyLoading,
    isError: storyError,
    refetch: refetchStory,
  } = useStoryCharacters(storyId || '');

  // Mutations
  const createLibraryCharacter = useCreateLibraryCharacter();
  const addCharacterToStory = useAddCharacterToStory();
  const updateCharacter = useUpdateCharacter();
  const deleteCharacter = useDeleteCharacter();
  const removeCharacterFromStory = useRemoveCharacterFromStory();

  // Current characters based on active tab
  const currentCharacters =
    activeTab === 'library' ? libraryData?.items || [] : storyData?.items || [];
  const currentLoading = activeTab === 'library' ? libraryLoading : storyLoading;
  const currentError = activeTab === 'library' ? libraryError : storyError;

  // Filter characters
  const filteredCharacters = useMemo(() => {
    return currentCharacters.filter((character) => {
      const matchesSearch =
        character.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
        character.description?.toLowerCase().includes(searchQuery.toLowerCase()) ||
        Object.values(character.traits).some((v) =>
          String(v).toLowerCase().includes(searchQuery.toLowerCase())
        );

      const matchesArchetype = filterArchetype === 'all' || character.role === filterArchetype;

      return matchesSearch && matchesArchetype;
    });
  }, [currentCharacters, searchQuery, filterArchetype]);

  // Handle create character
  const handleCreateCharacter = async (data: CharacterCreateFormData) => {
    const traits: Record<string, unknown> = {};
    if (data.goals?.length) traits.goals = data.goals;
    if (data.conflicts?.length) traits.conflicts = data.conflicts;
    if (data.visualReferences?.length) traits.visualReferences = data.visualReferences;

    const payload: CreateCharacterRequest = {
      workspace_id: workspaceId,
      name: data.name,
      role: data.role,
      description: data.description,
      backstory: data.backstory,
      traits,
      voice_reference_key: data.voiceReferenceKey ?? undefined,
      visual_reference_key: data.visualReferenceKey ?? undefined,
      visual_references: data.visualReferences,
    };

    try {
      if (activeTab === 'library' || !storyId) {
        await createLibraryCharacter.mutateAsync({ workspaceId, data: payload });
        refetchLibrary();
      } else {
        await addCharacterToStory.mutateAsync({ storyId, data: payload });
        refetchStory();
      }
      setShowCreateForm(false);
    } catch (error) {
      console.error('Failed to create character:', error);
    }
  };

  // Handle update character
  const handleUpdateCharacter = async (characterId: string, data: Partial<BaseCharacter>) => {
    try {
      await updateCharacter.mutateAsync({ characterId, data });
      if (activeTab === 'library') refetchLibrary();
      else refetchStory();
      setEditingCharacterId(null);
    } catch (error) {
      console.error('Failed to update character:', error);
    }
  };

  // Handle delete character
  const handleDeleteCharacter = async (characterId: string) => {
    if (!confirm('Are you sure you want to delete this character?')) return;

    try {
      await deleteCharacter.mutateAsync(characterId);
      if (activeTab === 'library') refetchLibrary();
      else refetchStory();
    } catch (error) {
      console.error('Failed to delete character:', error);
    }
  };

  // Handle add library character to story
  const handleAddToStory = async (characterId: string) => {
    if (!storyId) return;

    try {
      const character = libraryData?.items.find((c) => c.id === characterId);
      if (!character) return;

      await addCharacterToStory.mutateAsync({
        storyId,
        data: {
          workspace_id: workspaceId,
          name: character.name,
          role: character.role,
          description: character.description,
          traits: character.traits,
          voice_reference_key: character.voice_reference_key,
          visual_reference_key: character.visual_reference_key,
        },
      });
      refetchStory();
    } catch (error) {
      console.error('Failed to add character to story:', error);
    }
  };

  // Handle remove character from story
  const handleRemoveFromStory = async (characterId: string) => {
    if (!storyId) return;

    if (!confirm('Remove this character from the story? The library copy will be preserved.'))
      return;

    try {
      await removeCharacterFromStory.mutateAsync({ storyId, characterId });
      refetchStory();
    } catch (error) {
      console.error('Failed to remove character from story:', error);
    }
  };

  // Handle duplicate character (create copy in library)
  const handleDuplicate = async (characterId: string) => {
    const character = libraryData?.items.find((c) => c.id === characterId);
    if (!character) return;

    const payload: CreateCharacterRequest = {
      workspace_id: workspaceId,
      name: `${character.name} (Copy)`,
      role: character.role,
      description: character.description,
      traits: character.traits,
      voice_reference_key: character.voice_reference_key,
      visual_reference_key: character.visual_reference_key,
    };

    try {
      await createLibraryCharacter.mutateAsync({ workspaceId, data: payload });
      refetchLibrary();
    } catch (error) {
      console.error('Failed to duplicate character:', error);
    }
  };

  // Handle character select
  const handleSelect = (characterId: string) => {
    const character = currentCharacters.find((c) => c.id === characterId) || null;
    setSelectedCharacterId(characterId);
    onCharacterSelect?.(character);
  };

  // Create form
  const createForm = useForm<CharacterCreateFormData>({
    resolver: zodResolver(characterCreateSchema),
    defaultValues: {
      name: '',
      role: 'custom',
      description: '',
      backstory: '',
      goals: [''],
      conflicts: [''],
      visualReferences: [''],
      voiceReferenceKey: null,
      visualReferenceKey: null,
    },
    mode: 'onChange',
  });

  const handleCreateSubmit = (data: CharacterCreateFormData) => {
    handleCreateCharacter(data);
    createForm.reset();
  };

  // Loading state
  if (currentLoading) {
    return (
      <div className="flex h-full flex-col" role="status" aria-label="Loading characters">
        <div className="mb-6 flex items-center justify-between">
          <div className="h-8 w-48 animate-pulse rounded bg-surface-100" />
        </div>
        <div className="grid flex-1 grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {[...Array(6)].map((_, i) => (
            <Card key={i} className="animate-pulse">
              <CardContent className="p-4">
                <div className="flex items-center gap-4">
                  <div className="h-16 w-16 rounded-full bg-surface-100" />
                  <div className="flex-1 space-y-2">
                    <div className="h-5 w-3/4 rounded bg-surface-100" />
                    <div className="h-4 w-1/2 rounded bg-surface-100" />
                    <div className="h-4 w-1/3 rounded bg-surface-100" />
                  </div>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      </div>
    );
  }

  // Error state
  if (currentError) {
    return (
      <div className="flex h-full flex-col" role="alert">
        <div className="mb-6 flex items-center justify-between">
          <div className="h-8 w-48 rounded bg-surface-100" />
        </div>
        <div className="flex flex-1 items-center justify-center">
          <div className="px-6 py-12 text-center">
            <AlertTriangle className="mx-auto mb-4 h-16 w-16 text-error" />
            <h3 className="mb-2 text-heading-md font-semibold text-text-primary">
              Failed to load characters
            </h3>
            <p className="mb-6 max-w-md text-body-md text-text-secondary">
              {currentError && typeof currentError === 'object' && 'message' in currentError
                ? String((currentError as Error).message)
                : currentError
                  ? String(currentError)
                  : 'An unexpected error occurred'}
            </p>
            <Button
              variant="outline"
              onClick={() => (activeTab === 'library' ? refetchLibrary() : refetchStory())}
            >
              Retry
            </Button>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="flex h-full flex-col">
      {/* Header */}
      <div className="mb-6 flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-heading-lg font-bold text-text-primary">Character Library</h2>
          <p className="text-body-sm text-text-secondary">
            {activeTab === 'library'
              ? `Workspace characters (${libraryData?.total || 0})`
              : `Story characters (${storyData?.total || 0})`}
          </p>
        </div>

        {/* Tabs */}
        <Tabs
          value={activeTab}
          onValueChange={(value: string) => setActiveTab(value as 'library' | 'story')}
          className="w-full sm:w-auto"
        >
          <TabsList className="grid grid-cols-2">
            <TabsTrigger value="library" disabled={!workspaceId}>
              <Users className="mr-2 h-4 w-4" />
              Library
            </TabsTrigger>
            <TabsTrigger value="story" disabled={!storyId}>
              <Heart className="mr-2 h-4 w-4" />
              Story
            </TabsTrigger>
          </TabsList>
        </Tabs>

        {/* Create Button */}
        {!readOnly && (
          <Button onClick={() => setShowCreateForm(true)}>
            <Plus className="mr-2 h-4 w-4" />
            Create Character
          </Button>
        )}
      </div>

      {/* Search & Filter */}
      <div className="mb-6 flex flex-col gap-4 sm:flex-row">
        <div className="relative flex-1">
          <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-text-muted" />
          <Input
            placeholder="Search characters..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="pl-10"
          />
        </div>
        <Select
          value={filterArchetype}
          onValueChange={setFilterArchetype}
          options={[
            { value: 'all', label: 'All Archetypes' },
            ...archetypes.map((a) => ({ value: a.value, label: a.label })),
          ]}
          placeholder="All archetypes"
          className="w-full sm:w-48"
        />
      </div>

      {/* Character Grid */}
      <div className="flex-1 overflow-auto">
        {filteredCharacters.length === 0 ? (
          <div className="flex flex-1 items-center justify-center">
            <div className="px-6 py-12 text-center">
              <div className="mx-auto mb-4 h-16 w-16 text-text-muted">
                {activeTab === 'library' ? (
                  <Users className="h-full w-full" />
                ) : (
                  <Heart className="h-full w-full" />
                )}
              </div>
              <h3 className="mb-2 text-heading-md font-semibold text-text-primary">
                {searchQuery || filterArchetype !== 'all'
                  ? 'No characters match your filters'
                  : activeTab === 'library'
                    ? 'No characters in library'
                    : 'No characters in story'}
              </h3>
              <p className="mb-6 max-w-md text-body-md text-text-secondary">
                {searchQuery || filterArchetype !== 'all'
                  ? 'Try adjusting your search or filters'
                  : activeTab === 'library'
                    ? 'Create your first character to build your library'
                    : 'Add characters from your library or create new ones for this story'}
              </p>
              {!readOnly && !showCreateForm && (
                <Button onClick={() => setShowCreateForm(true)} size="lg">
                  <Plus className="mr-2 h-4 w-4" />
                  {activeTab === 'library' ? 'Create First Character' : 'Add Character to Story'}
                </Button>
              )}
            </div>
          </div>
        ) : (
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {filteredCharacters.map((character) => (
              <CharacterCard
                key={character.id}
                character={character}
                isLibrary={activeTab === 'library'}
                isSelected={selectedCharacterId === character.id}
                isEditing={editingCharacterId === character.id}
                onSelect={handleSelect}
                onUpdate={handleUpdateCharacter}
                onDelete={activeTab === 'library' ? handleDeleteCharacter : undefined}
                onAddToStory={activeTab === 'library' ? handleAddToStory : undefined}
                onRemoveFromStory={activeTab === 'story' ? handleRemoveFromStory : undefined}
                onDuplicate={activeTab === 'library' ? handleDuplicate : undefined}
                readOnly={readOnly}
              />
            ))}
          </div>
        )}
      </div>

      {/* Create Character Form Modal */}
      {showCreateForm && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4"
          onClick={() => setShowCreateForm(false)}
          role="dialog"
          aria-modal="true"
          aria-labelledby="create-character-title"
        >
          <Card
            className="max-h-[90vh] w-full max-w-2xl overflow-auto"
            onClick={(e) => e.stopPropagation()}
          >
            <CardHeader>
              <CardTitle id="create-character-title" className="flex items-center justify-between">
                Create Character
                <Button
                  variant="ghost"
                  size="icon"
                  onClick={() => setShowCreateForm(false)}
                  className="h-8 w-8"
                >
                  <X className="h-4 w-4" />
                </Button>
              </CardTitle>
            </CardHeader>
            <CardContent>
              <form onSubmit={createForm.handleSubmit(handleCreateSubmit)} className="space-y-6">
                {/* Name + Archetype */}
                <div className="grid gap-4 sm:grid-cols-2">
                  <Controller
                    name="name"
                    control={createForm.control}
                    render={({ field }) => (
                      <div className="space-y-1">
                        <label className="text-body-xs font-medium text-text-secondary">
                          Name *
                        </label>
                        <Input
                          {...field}
                          placeholder="Character name"
                          className="w-full"
                          onBlur={field.onBlur}
                        />
                      </div>
                    )}
                  />
                  <Controller
                    name="role"
                    control={createForm.control}
                    render={({ field }) => (
                      <div className="space-y-1">
                        <label className="text-body-xs font-medium text-text-secondary">
                          Archetype
                        </label>
                        <Select
                          value={field.value}
                          onValueChange={field.onChange}
                          options={archetypes.map((a) => ({ value: a.value, label: a.label }))}
                          placeholder="Select archetype"
                          className="w-full"
                        />
                      </div>
                    )}
                  />
                </div>

                {/* Description */}
                <Controller<CharacterCreateFormData>
                  name="description"
                  control={createForm.control}
                  render={({ field }) => (
                    <div className="space-y-1">
                      <label className="text-body-xs font-medium text-text-secondary">
                        Description
                      </label>
                      <Textarea
                        value={(field.value as string) || ''}
                        onChange={(e) => field.onChange(e.target.value)}
                        onBlur={field.onBlur}
                        placeholder="Brief description"
                        rows={2}
                        className="w-full"
                      />
                    </div>
                  )}
                />

                {/* Backstory */}
                <Controller<CharacterCreateFormData>
                  name="backstory"
                  control={createForm.control}
                  render={({ field }) => (
                    <div className="space-y-1">
                      <label className="text-body-xs font-medium text-text-secondary">
                        Backstory
                      </label>
                      <Textarea
                        value={(field.value as string) || ''}
                        onChange={(e) => field.onChange(e.target.value)}
                        onBlur={field.onBlur}
                        placeholder="Character backstory"
                        rows={3}
                        className="w-full"
                      />
                    </div>
                  )}
                />

                {/* Goals */}
                <div className="space-y-1">
                  <label className="text-body-xs font-medium text-text-secondary">Goals</label>
                  <Controller<CharacterCreateFormData>
                    name="goals"
                    control={createForm.control}
                    render={({ field }) => {
                      const goals = (field.value as string[]) || [];
                      return (
                        <div className="space-y-1">
                          {goals.map((goal: string, index: number) => (
                            <div key={index} className="flex items-center gap-2">
                              <Input
                                value={goal}
                                onChange={(e) => {
                                  const newGoals = [...goals];
                                  newGoals[index] = e.target.value;
                                  field.onChange(newGoals);
                                }}
                                placeholder="Goal"
                                className="flex-1"
                              />
                              <Button
                                type="button"
                                variant="ghost"
                                size="icon"
                                onClick={() => {
                                  const newGoals = goals.filter(
                                    (_: string, i: number) => i !== index
                                  );
                                  field.onChange(newGoals);
                                }}
                                className="h-8 w-8 text-error"
                              >
                                <X className="h-4 w-4" />
                              </Button>
                            </div>
                          ))}
                          <Button
                            type="button"
                            variant="outline"
                            size="sm"
                            onClick={() => field.onChange([...goals, ''])}
                            className="w-full"
                          >
                            <Plus className="mr-1.5 h-3.5 w-3.5" />
                            Add Goal
                          </Button>
                        </div>
                      );
                    }}
                  />
                </div>

                {/* Conflicts */}
                <div className="space-y-1">
                  <label className="text-body-xs font-medium text-text-secondary">
                    Conflicts / Fears
                  </label>
                  <Controller<CharacterCreateFormData>
                    name="conflicts"
                    control={createForm.control}
                    render={({ field }) => {
                      const conflicts = (field.value as string[]) || [];
                      return (
                        <div className="space-y-1">
                          {conflicts.map((conflict: string, index: number) => (
                            <div key={index} className="flex items-center gap-2">
                              <Input
                                value={conflict}
                                onChange={(e) => {
                                  const newConflicts = [...conflicts];
                                  newConflicts[index] = e.target.value;
                                  field.onChange(newConflicts);
                                }}
                                placeholder="Conflict or fear"
                                className="flex-1"
                              />
                              <Button
                                type="button"
                                variant="ghost"
                                size="icon"
                                onClick={() => {
                                  const newConflicts = conflicts.filter(
                                    (_: string, i: number) => i !== index
                                  );
                                  field.onChange(newConflicts);
                                }}
                                className="h-8 w-8 text-error"
                              >
                                <X className="h-4 w-4" />
                              </Button>
                            </div>
                          ))}
                          <Button
                            type="button"
                            variant="outline"
                            size="sm"
                            onClick={() => field.onChange([...conflicts, ''])}
                            className="w-full"
                          >
                            <Plus className="mr-1.5 h-3.5 w-3.5" />
                            Add Conflict
                          </Button>
                        </div>
                      );
                    }}
                  />
                </div>

                {/* References */}
                <div className="grid gap-4 border-t border-border pt-4 sm:grid-cols-2">
                  <div className="space-y-1">
                    <label className="text-body-xs font-medium text-text-secondary">
                      Voice Reference Key
                    </label>
                    <Controller<CharacterCreateFormData>
                      name="voiceReferenceKey"
                      control={createForm.control}
                      render={({ field }) => (
                        <Input
                          value={field.value || ''}
                          onChange={(e) => field.onChange(e.target.value)}
                          onBlur={field.onBlur}
                          placeholder="Storage key for voice audio"
                          className="w-full"
                        />
                      )}
                    />
                  </div>
                  <div className="space-y-1">
                    <label className="text-body-xs font-medium text-text-secondary">
                      Visual Reference Key
                    </label>
                    <Controller<CharacterCreateFormData>
                      name="visualReferenceKey"
                      control={createForm.control}
                      render={({ field }) => (
                        <Input
                          value={field.value || ''}
                          onChange={(e) => field.onChange(e.target.value)}
                          onBlur={field.onBlur}
                          placeholder="Storage key for visual reference"
                          className="w-full"
                        />
                      )}
                    />
                  </div>
                </div>

                {/* Actions */}
                <div className="flex items-center justify-end gap-3 border-t border-border pt-4">
                  <Button type="button" variant="ghost" onClick={() => setShowCreateForm(false)}>
                    Cancel
                  </Button>
                  <Button
                    type="submit"
                    className="bg-brand-600 hover:bg-brand-700"
                    disabled={createForm.formState.isSubmitting}
                  >
                    <Check className="mr-2 h-4 w-4" />
                    Create Character
                  </Button>
                </div>
              </form>
            </CardContent>
          </Card>
        </div>
      )}
    </div>
  );
}
