'use client';

import { useCallback, useState } from 'react';
import {
  DragEndEvent,
  DragStartEvent,
  KeyboardSensor,
  PointerSensor,
  useSensor,
  useSensors,
} from '@dnd-kit/core';
import {
  arrayMove,
  SortableContext,
  sortableKeyboardCoordinates,
  useSortable,
  verticalListSortingStrategy,
} from '@dnd-kit/sortable';
import { CSS } from '@dnd-kit/utilities';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '@/lib/api';
import type { StoryBeat } from '@/hooks/useStory';

// ============================================================================
// Types
// ============================================================================

export interface BeatDragItem {
  id: string;
  actIndex: number;
  beatIndex: number;
  beatType: string;
  title: string;
  description?: string;
  durationEstimateMinutes?: number;
  candidateId?: string;
  dialogue?: string;
  visualNotes?: string;
}

export interface ActSection {
  actIndex: number;
  label: string;
  beats: BeatDragItem[];
}

export interface BeatReorderData {
  storyId: string;
  beats: Array<{
    id: string;
    act_index: number;
    beat_index: number;
  }>;
}

export interface UseBeatDragDropOptions {
  storyId: string;
  initialActs: ActSection[];
  onReorder?: (acts: ActSection[]) => void;
}

// ============================================================================
// Sortable Beat Item Component
// ============================================================================

interface SortableBeatItemProps {
  beat: BeatDragItem;
  actIndex: number;
  index: number;
  isSelected?: boolean;
  onSelect?: (beatId: string) => void;
  children: React.ReactNode;
}

export function SortableBeatItem({
  beat,
  actIndex,
  index,
  isSelected = false,
  onSelect,
  children,
}: SortableBeatItemProps) {
  const { attributes, listeners, setNodeRef, transform, transition, isDragging } = useSortable({
    id: beat.id,
  });

  const style = {
    transform: CSS.Transform.toString(transform),
    transition,
    opacity: isDragging ? 0.5 : 1,
  };

  const handleClick = () => {
    onSelect?.(beat.id);
  };

  return (
    <div
      ref={setNodeRef}
      style={style}
      className={
        'group relative cursor-grab active:cursor-grabbing ' +
        'transition-all duration-200 ' +
        (isSelected ? 'ring-2 ring-brand-500 ' : '') +
        (isDragging ? 'z-50 scale-[1.02] shadow-lg ' : '')
      }
      onClick={handleClick}
      {...attributes}
      {...listeners}
    >
      {children}
    </div>
  );
}

// ============================================================================
// Sortable Act Section Component
// ============================================================================

interface SortableActSectionProps {
  act: ActSection;
  actIndex: number;
  selectedBeatId?: string;
  onBeatSelect: (beatId: string) => void;
  renderBeatCard: (beat: BeatDragItem, index: number) => React.ReactNode;
  emptyDropZoneLabel?: string;
}

export function SortableActSection({
  act,
  actIndex,
  selectedBeatId,
  onBeatSelect,
  renderBeatCard,
  emptyDropZoneLabel = 'Drop beats here',
}: SortableActSectionProps) {
  return (
    <div className="space-y-3">
      {/* Act Header */}
      <div className="flex items-center gap-3 rounded-lg border border-border bg-surface-50 px-2 py-2">
        <div className="flex h-8 w-8 items-center justify-center rounded-full bg-brand-100 text-sm font-bold text-brand-700">
          {actIndex + 1}
        </div>
        <h3 className="text-heading-sm font-semibold text-text-primary">{act.label}</h3>
        <div className="h-px flex-1 bg-border" />
        <span className="bg-background rounded px-2 py-1 text-body-xs text-text-muted">
          {act.beats.length} beat{act.beats.length !== 1 ? 's' : ''}
        </span>
      </div>

      {/* Sortable Beat List */}
      <SortableContext items={act.beats.map((b) => b.id)} strategy={verticalListSortingStrategy}>
        {act.beats.map((beat, index) => (
          <SortableBeatItem
            key={beat.id}
            beat={beat}
            actIndex={actIndex}
            index={index}
            isSelected={selectedBeatId === beat.id}
            onSelect={onBeatSelect}
          >
            {renderBeatCard(beat, index)}
          </SortableBeatItem>
        ))}

        {/* Empty Drop Zone */}
        <div
          className={
            'flex min-h-[80px] items-center justify-center rounded-lg border-2 border-dashed ' +
            'transition-colors duration-200 ' +
            (act.beats.length === 0 ? 'border-brand-300 bg-brand-50' : 'border-transparent')
          }
          role="status"
          aria-label={emptyDropZoneLabel}
        >
          <div className="px-4 text-center text-text-muted">
            <div className="text-body-sm font-medium">{emptyDropZoneLabel}</div>
            <div className="mt-1 text-body-xs">Act {actIndex + 1}</div>
          </div>
        </div>
      </SortableContext>
    </div>
  );
}

// ============================================================================
// Main Hook
// ============================================================================

export function useBeatDragDrop({ storyId, initialActs, onReorder }: UseBeatDragDropOptions) {
  const queryClient = useQueryClient();
  const [acts, setActs] = useState<ActSection[]>(initialActs);
  const [selectedBeatId, setSelectedBeatId] = useState<string | null>(null);
  const [draggedBeatId, setDraggedBeatId] = useState<string | null>(null);

  // Optimistic update mutation
  const reorderMutation = useMutation({
    mutationFn: async (data: BeatReorderData) => {
      const response = await api.patch<{ message: string }>(
        `/stories/${data.storyId}/beats/reorder`,
        data
      );
      return response;
    },
    onMutate: async (newData) => {
      // Cancel outgoing refetches
      await queryClient.cancelQueries({ queryKey: ['stories', storyId, 'beats'] });

      // Snapshot previous value
      const previousBeats = queryClient.getQueryData(['stories', storyId, 'beats']);

      // Optimistically update
      queryClient.setQueryData(['stories', storyId, 'beats'], (old: StoryBeat[] | undefined) => {
        if (!old) return old;
        // Map the new positions back to beats
        const beatMap = new Map(old.map((b) => [b.id, b]));
        const updatedBeats = newData.beats
          .map(({ id, act_index, beat_index }) => {
            const beat = beatMap.get(id);
            if (beat) {
              return { ...beat, act_number: act_index + 1, beat_number: beat_index + 1 };
            }
            return null;
          })
          .filter(Boolean) as StoryBeat[];
        // Sort by act then beat number
        return updatedBeats.sort((a, b) => {
          if (a.act_number !== b.act_number) return a.act_number - b.act_number;
          return a.beat_number - b.beat_number;
        });
      });

      return { previousBeats };
    },
    onError: (_err, _newData, context) => {
      // Rollback on error
      if (context?.previousBeats) {
        queryClient.setQueryData(['stories', storyId, 'beats'], context.previousBeats);
      }
    },
    onSettled: () => {
      queryClient.invalidateQueries({ queryKey: ['stories', storyId, 'beats'] });
    },
  });

  // Handle drag start
  const handleDragStart = useCallback((event: DragStartEvent) => {
    setDraggedBeatId(event.active.id as string);
  }, []);

  // Handle drag end
  const handleDragEnd = useCallback(
    async (event: DragEndEvent) => {
      const { active, over } = event;
      setDraggedBeatId(null);

      if (!over) return;

      const activeId = active.id as string;
      const overId = over.id as string;

      // If dropped on same item, do nothing
      if (activeId === overId) return;

      // Find the source act and beat
      let sourceActIndex = -1;
      let sourceBeatIndex = -1;
      let sourceBeat: BeatDragItem | null = null;

      for (let i = 0; i < acts.length; i++) {
        const act = acts[i];
        if (!act) continue;
        const beatIndex = act.beats.findIndex((b) => b.id === activeId);
        if (beatIndex !== -1 && beatIndex < act.beats.length) {
          sourceActIndex = i;
          sourceBeatIndex = beatIndex;
          const foundBeat = act.beats[beatIndex];
          if (foundBeat) {
            sourceBeat = foundBeat;
          } else {
            return;
          }
          break;
        }
      }

      if (!sourceBeat) return;

      // Find the target act and beat
      let targetActIndex = -1;
      let targetBeatIndex = -1;

      // Check if dropped on a beat (reorder within/between acts)
      for (let i = 0; i < acts.length; i++) {
        const act = acts[i];
        if (!act) continue;
        const beatIndex = act.beats.findIndex((b) => b.id === overId);
        if (beatIndex !== -1 && beatIndex < act.beats.length) {
          targetActIndex = i;
          targetBeatIndex = beatIndex;
          break;
        }
      }
      // If we found a target beat, validate it exists
      if (targetActIndex !== -1 && targetBeatIndex !== -1) {
        const targetBeat = acts[targetActIndex]?.beats[targetBeatIndex];
        if (!targetBeat) {
          targetActIndex = -1;
          targetBeatIndex = -1;
        }
      }

      // Check if dropped on an act drop zone (empty area)
      if (targetActIndex === -1) {
        // Check if overId matches an act drop zone pattern
        // We'll use act index from data attribute or find the act with empty drop zone
        // For simplicity, check if overId starts with 'act-dropzone-'
        const actDropZoneMatch = overId.match(/^act-dropzone-(\d+)$/);
        if (actDropZoneMatch && actDropZoneMatch[1]) {
          targetActIndex = parseInt(actDropZoneMatch[1], 10);
          if (targetActIndex < acts.length) {
            targetBeatIndex = acts[targetActIndex]?.beats.length ?? 0;
          }
        }
      }

      if (targetActIndex === -1) return;
      if (targetActIndex >= acts.length) return;
      if (sourceActIndex >= acts.length) return;
      if (!sourceBeat) return;

      // Create new acts array with the move applied
      const newActs = acts.map((act) => ({ ...act, beats: [...act.beats] }));

      // Remove from source
      const sourceAct = newActs[sourceActIndex];
      if (sourceAct && sourceBeatIndex < sourceAct.beats.length) {
        sourceAct.beats.splice(sourceBeatIndex, 1);
      }

      // Insert at target
      const targetAct = newActs[targetActIndex];
      if (targetAct && targetBeatIndex <= targetAct.beats.length) {
        if (targetActIndex === sourceActIndex && targetBeatIndex > sourceBeatIndex) {
          // Moving down within same act - adjust index after removal
          targetBeatIndex--;
        }
        targetAct.beats.splice(targetBeatIndex, 0, {
          ...sourceBeat,
          actIndex: targetActIndex,
          beatIndex: targetBeatIndex,
        });
      }

      // Update beat indices for all beats
      newActs.forEach((act, aIdx) => {
        act.beats.forEach((beat, bIdx) => {
          beat.actIndex = aIdx;
          beat.beatIndex = bIdx;
        });
      });

      // Update local state optimistically
      setActs(newActs);
      onReorder?.(newActs);

      // Prepare API payload
      const reorderData: BeatReorderData = {
        storyId,
        beats: newActs.flatMap((act) =>
          act.beats.map((beat) => ({
            id: beat.id,
            act_index: beat.actIndex,
            beat_index: beat.beatIndex,
          }))
        ),
      };

      // Call API
      await reorderMutation.mutateAsync(reorderData);
    },
    [acts, storyId, onReorder, reorderMutation]
  );

  // Set up sensors
  const sensors = useSensors(
    useSensor(PointerSensor, {
      activationConstraint: {
        distance: 8,
      },
    }),
    useSensor(KeyboardSensor, {
      coordinateGetter: sortableKeyboardCoordinates,
    })
  );

  // Update acts when initialActs change
  // (e.g., when data is fetched from server)
  const updateActs = useCallback((newActs: ActSection[]) => {
    setActs(newActs);
  }, []);

  // Select a beat
  const selectBeat = useCallback((beatId: string | null) => {
    setSelectedBeatId(beatId);
  }, []);

  // Get all beats flattened for API calls
  const getFlattenedBeats = useCallback(() => {
    return acts.flatMap((act) => act.beats);
  }, [acts]);

  // Get beats for a specific act
  const getBeatsForAct = useCallback(
    (actIndex: number) => {
      return acts[actIndex]?.beats || [];
    },
    [acts]
  );

  return {
    // State
    acts,
    selectedBeatId,
    draggedBeatId,
    isReordering: reorderMutation.isPending,

    // Actions
    updateActs,
    selectBeat,
    getFlattenedBeats,
    getBeatsForAct,

    // DnD handlers
    sensors,
    handleDragStart,
    handleDragEnd,

    // Components
    SortableBeatItem,
    SortableActSection,
  };
}

// ============================================================================
// Utility: Convert API beats to Act Sections
// ============================================================================

export function beatsToActSections(beats: StoryBeat[]): ActSection[] {
  const actMap = new Map<number, BeatDragItem[]>();

  // Group beats by act_number (1-based)
  beats.forEach((beat) => {
    const actIndex = (beat.act_number || 1) - 1;
    if (!actMap.has(actIndex)) {
      actMap.set(actIndex, []);
    }
    actMap.get(actIndex)!.push({
      id: beat.id,
      actIndex,
      beatIndex: (beat.beat_number || 1) - 1,
      beatType: (beat.metadata?.beatType as string) || 'scene',
      title: beat.title,
      durationEstimateMinutes: beat.estimated_duration_seconds
        ? Math.round(beat.estimated_duration_seconds / 60)
        : undefined,
      candidateId: beat.metadata?.candidateId as string | undefined,
      dialogue: beat.metadata?.dialogue as string | undefined,
      visualNotes: beat.metadata?.visualNotes as string | undefined,
    });
  });

  // Convert to ActSection array (ensure 3 acts)
  const sections: ActSection[] = [];
  for (let i = 0; i < 3; i++) {
    const actBeats = actMap.get(i) || [];
    // Sort by beat_number
    actBeats.sort((a, b) => a.beatIndex - b.beatIndex);
    // Update indices
    actBeats.forEach((beat, idx) => {
      beat.beatIndex = idx;
      beat.actIndex = i;
    });
    sections.push({
      actIndex: i,
      label: `Act ${i + 1}`,
      beats: actBeats,
    });
  }

  return sections;
}
