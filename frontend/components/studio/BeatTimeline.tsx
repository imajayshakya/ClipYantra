'use client';

import { useCallback, useMemo } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Plus, Sparkles, ChevronLeft, ChevronRight, GripVertical } from '@/components/ui/icons';
import { Button } from '@/components/ui/button';
import { Card, CardContent } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import {
  useBeatDragDrop,
  beatsToActSections,
  type ActSection,
  type BeatDragItem,
  SortableActSection,
} from '@/hooks/useBeatDragDrop';
import { BeatCard } from './BeatCard';
import {
  useStoryBeats,
  useCreateBeat,
  useUpdateBeat,
  useDeleteBeat,
} from '@/hooks/useStory';
import { useStoryCharacters } from '@/hooks/useCharacters';
import { api } from '@/lib/api';
import type { StoryBeat } from '@/hooks/useStory';

// ============================================================================
// Types
// ============================================================================

interface BeatTimelineProps {
  storyId: string;
  workspaceId: string;
  readOnly?: boolean;
  onBeatSelect?: (beat: BeatDragItem | null) => void;
  // Optional props for testing or pre-fetched data
  initialActs?: ActSection[];
  candidates?: Array<{
    id: string;
    title: string;
    thumbnailUrl?: string;
    duration?: number;
  }>;
  // Testing-only props
  isLoading?: boolean;
  error?: string | null;
}

// ============================================================================
// Beat Timeline Component
// ============================================================================

export function BeatTimeline({
  storyId,
  workspaceId,
  readOnly = false,
  onBeatSelect,
  initialActs: providedInitialActs,
  candidates: providedCandidates,
  isLoading: providedIsLoading,
  error: providedError,
}: BeatTimelineProps) {
  // Fetch beats from API
  const { data: storyBeats, isLoading: beatsLoading, error: beatsError } = useStoryBeats(storyId);

  // Fetch candidates for linking
  const { data: candidatesData, isLoading: candidatesLoading } = useQuery({
    queryKey: ['candidates', storyId],
    queryFn: async () => {
      const response = await api.get<
        Array<{
          id: string;
          title: string;
          thumbnail_url?: string;
          duration?: number;
        }>
      >(`/stories/${storyId}/candidates`);
      return response;
    },
    enabled: !!storyId,
    staleTime: 60000,
  });

  // Fetch story characters (for reference)
  const { data: storyCharacters } = useStoryCharacters(storyId);

  // Convert API beats to act sections (if not provided via props)
  const computedInitialActs = useMemo(() => {
    if (!storyBeats) return getDefaultActs();
    return beatsToActSections(storyBeats);
  }, [storyBeats]);

  // Use provided acts or computed acts
  const initialActs = providedInitialActs ?? computedInitialActs;

  // Default empty acts (3 acts)
  function getDefaultActs(): ActSection[] {
    return [
      { actIndex: 0, label: 'Act 1: Setup', beats: [] },
      { actIndex: 1, label: 'Act 2: Confrontation', beats: [] },
      { actIndex: 2, label: 'Act 3: Resolution', beats: [] },
    ];
  }

  // Format candidates for BeatCard (use provided or fetched)
  const candidates =
    providedCandidates ??
    useMemo(() => {
      if (!candidatesData) return [];
      return candidatesData.map((c) => ({
        id: c.id,
        title: c.title,
        thumbnailUrl: c.thumbnail_url,
        duration: c.duration,
      }));
    }, [candidatesData]);

  // Handle beat selection
  const handleBeatSelect = useCallback(
    (beatId: string) => {
      const beat = initialActs.flatMap((act) => act.beats).find((b) => b.id === beatId) || null;
      onBeatSelect?.(beat);
    },
    [initialActs, onBeatSelect]
  );

  // Handle beat update
  const updateBeatMutation = useUpdateBeat(storyId);
  const handleBeatUpdate = useCallback(
    async (beatId: string, data: Partial<BeatDragItem>) => {
      try {
        const updateData: UpdateBeatRequest = {
          title: data.title,
          description: data.description,
          content_summary: data.content_summary,
          estimated_duration_seconds: data.durationEstimateMinutes
            ? data.durationEstimateMinutes * 60
            : undefined,
          sort_order: data.beatIndex,
          metadata: {
            visualNotes: data.visualNotes,
            candidateId: data.candidateId,
            dialogue: data.dialogue,
            beatType: data.beatType,
          },
          beat_type: data.beatType,
        };
        await updateBeatMutation.mutateAsync({ beatId, data: updateData });
      } catch (error) {
        console.error('Failed to update beat:', error);
      }
    },
    [updateBeatMutation]
  );

  // Handle candidate link/unlink
  const handleCandidateLink = useCallback(
    async (beatId: string, candidateId: string | null) => {
      try {
        if (candidateId) {
          await api.post(`/stories/${storyId}/beats/${beatId}/candidate`, {
            candidate_id: candidateId,
          });
        } else {
          await api.delete(`/stories/${storyId}/beats/${beatId}/candidate`);
        }
      } catch (error) {
        console.error('Failed to link/unlink candidate:', error);
      }
    },
    [storyId]
  );

  // Handle beat delete
  const deleteBeatMutation = useDeleteBeat(storyId);
  const handleBeatDelete = useCallback(
    async (beatId: string) => {
      try {
        await deleteBeatMutation.mutateAsync({ beatId });
      } catch (error) {
        console.error('Failed to delete beat:', error);
      }
    },
    [deleteBeatMutation]
  );

  // Handle add new beat
  const createBeatMutation = useCreateBeat(storyId);
  const handleAddBeat = useCallback(async () => {
    try {
      const newBeat = await createBeatMutation.mutateAsync({
        story_id: storyId,
        position: 0, // Will be set by backend
        beat_type: 'scene',
        title: 'New Beat',
        description: '',
        content_summary: '',
        estimated_duration_seconds: 0,
        sort_order: 0,
        metadata: {},
      });
      // Invalidate to refetch
    } catch (error) {
      console.error('Failed to create beat:', error);
    }
  }, [createBeatMutation]);

  // Local function to update acts (passed to drag-drop hook)
  const updateActs = useCallback((newActs: ActSection[]) => {
    // This will be handled by the hook's internal state
    // The hook returns its own updateActs, but we need a local one for the callback
  }, []);

  // Use the drag-drop hook
  const {
    acts,
    selectedBeatId,
    draggedBeatId,
    isReordering,
    sensors,
    handleDragStart,
    handleDragEnd,
    SortableActSection,
    updateActs: updateActsFromHook,
    selectBeat,
  } = useBeatDragDrop({
    storyId,
    initialActs,
    onReorder: updateActs,
  });

  // Sync selected beat with parent
  const selectedBeat = useMemo(() => {
    if (!selectedBeatId) return null;
    return acts.flatMap((act) => act.beats).find((b) => b.id === selectedBeatId) || null;
  }, [acts, selectedBeatId]);

  // Render beat card
  const renderBeatCard = useCallback(
    (beat: BeatDragItem, index: number) => (
      <BeatCard
        key={beat.id}
        beat={beat}
        actIndex={beat.actIndex}
        beatIndex={index}
        candidates={candidates}
        isSelected={selectedBeatId === beat.id}
        onSelect={selectBeat}
        onUpdate={handleBeatUpdate}
        onDelete={handleBeatDelete}
        onCandidateLink={handleCandidateLink}
        readOnly={readOnly}
      />
    ),
    [
      candidates,
      selectedBeatId,
      selectBeat,
      handleBeatUpdate,
      handleBeatDelete,
      handleCandidateLink,
      readOnly,
    ]
  );

  // Use provided loading/error states for testing, otherwise use hook values
  const isLoading = providedIsLoading ?? beatsLoading;
  const error = providedError ?? (beatsError ? 'Failed to load beats' : null);

  // Loading state
  if (isLoading) {
    return (
      <div className="space-y-6" role="status" aria-label="Loading beats">
        {[0, 1, 2].map((i) => (
          <Card key={i} className="animate-pulse">
            <CardContent className="p-4">
              <div className="mb-4 h-8 w-1/4 rounded bg-surface-100" />
              <div className="space-y-3">
                {[0, 1, 2].map((j) => (
                  <div key={j} className="h-20 rounded bg-surface-100" />
                ))}
              </div>
            </CardContent>
          </Card>
        ))}
      </div>
    );
  }

  // Error state
  if (error) {
    return (
      <div className="py-12 text-center">
        <div className="mb-4 text-error">{error}</div>
        <Button variant="outline" onClick={() => window.location.reload()}>
          Retry
        </Button>
      </div>
    );
  }

  return (
    <div className="flex h-full flex-col">
      {/* Toolbar */}
      <div className="mb-6 flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-4">
          <h2 className="text-heading-lg font-bold text-text-primary">Beat Canvas</h2>
          <Badge variant="secondary" className="gap-1">
            <GripVertical className="h-3 w-3" />
            Drag to reorder
          </Badge>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="outline" asChild disabled={candidatesLoading}>
            <Sparkles className="mr-2 h-4 w-4" />
            Generate Beats
          </Button>
          <Button onClick={handleAddBeat} disabled={readOnly}>
            <Plus className="mr-2 h-4 w-4" />
            Add Beat
          </Button>
        </div>
      </div>

      {/* Reordering indicator */}
      {isReordering && (
        <div className="mb-4 flex items-center gap-2 rounded-lg border border-brand-200 bg-brand-50 p-2 text-sm text-brand-700">
          <div className="h-4 w-4 animate-spin rounded-full border-2 border-brand-500 border-t-transparent" />
          Saving new order...
        </div>
      )}

      {/* Acts Grid */}
      <div className="flex-1 overflow-auto">
        <div className="grid h-full grid-cols-1 gap-6 lg:grid-cols-3">
          {acts.map((act, actIndex) => (
            <SortableActSection
              key={act.actIndex}
              act={act}
              actIndex={actIndex}
              selectedBeatId={selectedBeatId ?? undefined}
              onBeatSelect={selectBeat}
              renderBeatCard={renderBeatCard}
              emptyDropZoneLabel={'Drop beats into Act ' + (actIndex + 1)}
            />
          ))}
        </div>
      </div>

      {/* Empty state when no beats at all */}
      {acts.every((act) => act.beats.length === 0) && (
        <div className="flex flex-1 items-center justify-center">
          <div className="px-6 py-12 text-center">
            <div className="mx-auto mb-4 h-16 w-16 text-text-muted">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" className="h-full w-full">
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={1.5}
                  d="M9 17V7m0 10a2 2 0 01-2 2H5a2 2 0 01-2-2V7a2 2 0 012-2h2a2 2 0 012 2m0 10a2 2 0 002 2h2a2 2 0 002-2M9 7a2 2 0 012-2h2a2 2 0 012 2m0 10V7m0 10a2 2 0 002 2h2a2 2 0 002-2V7a2 2 0 00-2-2h-2a2 2 0 00-2 2"
                />
              </svg>
            </div>
            <h3 className="mb-2 text-heading-md font-semibold text-text-primary">No beats yet</h3>
            <p className="mb-6 max-w-md text-body-md text-text-secondary">
              Start structuring your story by adding beats to each act. Beats are the building
              blocks of your narrative.
            </p>
            <Button onClick={handleAddBeat} size="lg" disabled={readOnly}>
              <Plus className="mr-2 h-4 w-4" />
              Add First Beat
            </Button>
          </div>
        </div>
      )}
    </div>
  );
}
