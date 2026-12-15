'use client';

import { useState } from 'react';
import { useForm, Controller } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import {
  ChevronDown,
  ChevronUp,
  Film,
  MessageSquare,
  Eye,
  Edit,
  X,
  Check,
  Link,
  Image,
  Mic,
  Trash2,
  GripVertical,
} from '@/components/ui/icons';
import { Button } from '@/components/ui/button';
import { Card, CardContent } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Textarea } from '@/components/ui/textarea';
import { Select } from '@/components/ui/select';
import { Badge } from '@/components/ui/badge';
import { cn } from '@/lib/utils';
import type { BeatDragItem } from '@/hooks/useBeatDragDrop';

// ============================================================================
// Types & Schemas
// ============================================================================

const beatTypes = [
  { value: 'opening', label: 'Opening' },
  { value: 'inciting_incident', label: 'Inciting Incident' },
  { value: 'plot_point_1', label: 'Plot Point 1' },
  { value: 'rising_action', label: 'Rising Action' },
  { value: 'midpoint', label: 'Midpoint' },
  { value: 'plot_point_2', label: 'Plot Point 2' },
  { value: 'climax', label: 'Climax' },
  { value: 'falling_action', label: 'Falling Action' },
  { value: 'resolution', label: 'Resolution' },
  { value: 'epilogue', label: 'Epilogue' },
  { value: 'custom', label: 'Custom' },
] as const;

export type BeatType = (typeof beatTypes)[number]['value'];

const beatTypeSchema = z.enum(beatTypes.map((t) => t.value) as [BeatType, ...BeatType[]]);

const beatSchema = z.object({
  beatType: beatTypeSchema.default('custom'),
  title: z.string().min(1, 'Title is required').max(200),
  description: z.string().max(2000).optional(),
  dialogue: z.string().max(5000).optional(),
  visualNotes: z.string().max(5000).optional(),
  durationEstimateMinutes: z.number().int().min(0).max(480).optional(),
  candidateId: z.string().uuid().optional().nullable(),
});

export type BeatFormData = z.infer<typeof beatSchema>;

interface BeatCardProps {
  beat: BeatDragItem;
  actIndex: number;
  beatIndex: number;
  candidates: Array<{ id: string; title: string; thumbnailUrl?: string; duration?: number }>;
  isSelected?: boolean;
  isEditing?: boolean;
  onSelect?: (beatId: string) => void;
  onUpdate?: (beatId: string, data: Partial<BeatDragItem>) => void;
  onDelete?: (beatId: string) => void;
  onCandidateLink?: (beatId: string, candidateId: string | null) => void;
  onSave?: (beatId: string, data: Partial<BeatDragItem>) => void;
  onCancel?: () => void;
  readOnly?: boolean;
}

// ============================================================================
// Beat Type Badge Component
// ============================================================================

function BeatTypeBadge({ beatType }: { beatType: string }) {
  const typeInfo = beatTypes.find((t) => t.value === beatType);
  return (
    <Badge variant="secondary" className="gap-1 text-xs">
      <Film className="h-3 w-3" />
      {typeInfo?.label || beatType.replace(/_/g, ' ').replace(/\b\w/g, (l) => l.toUpperCase())}
    </Badge>
  );
}

// ============================================================================
// Candidate Picker Component
// ============================================================================

function CandidatePicker({
  value,
  candidates,
  onChange,
  disabled,
}: {
  value: string | null | undefined;
  candidates: Array<{ id: string; title: string; thumbnailUrl?: string; duration?: number }>;
  onChange: (candidateId: string | null) => void;
  disabled?: boolean;
}) {
  const selectedCandidate = candidates.find((c) => c.id === value);

  const options: Array<{ value: string; label: string }> = [
    { value: '', label: 'Unlink candidate' },
    ...candidates.map((c) => ({ value: c.id, label: c.title })),
  ];

  return (
    <div className="relative">
      <Select
        value={value || ''}
        onValueChange={(v) => onChange(v || null)}
        disabled={disabled}
        options={options}
        placeholder="Link candidate..."
        className={cn(
          'w-full',
          !value && 'text-text-muted',
          disabled && 'cursor-not-allowed opacity-50'
        )}
      />
    </div>
  );
}

// ============================================================================
// Trait Chips Editor
// ============================================================================

interface TraitChipsEditorProps {
  value: Record<string, unknown>;
  onChange: (traits: Record<string, unknown>) => void;
  disabled?: boolean;
}

function TraitChipsEditor({ value, onChange, disabled }: TraitChipsEditorProps) {
  const [traits, setTraits] = useState<Array<{ key: string; value: string }>>(
    Object.entries(value).map(([key, val]) => ({ key, value: String(val ?? '') }))
  );
  const [newTraitKey, setNewTraitKey] = useState('');
  const [newTraitValue, setNewTraitValue] = useState('');

  const addTrait = () => {
    if (newTraitKey.trim() && newTraitValue.trim()) {
      const newTraits: Array<{ key: string; value: string }> = [
        ...traits,
        { key: newTraitKey.trim(), value: newTraitValue.trim() },
      ];
      setTraits(newTraits);
      onChange(
        Object.fromEntries(newTraits.map((t: { key: string; value: string }) => [t.key, t.value]))
      );
      setNewTraitKey('');
      setNewTraitValue('');
    }
  };

  const removeTrait = (index: number) => {
    const newTraits = traits.filter((_, i) => i !== index);
    setTraits(newTraits);
    onChange(
      Object.fromEntries(newTraits.map((t: { key: string; value: string }) => [t.key, t.value]))
    );
  };

  const updateTrait = (index: number, field: 'key' | 'value', val: string) => {
    const newTraits: Array<{ key: string; value: string }> = [...traits];
    const existingTrait = newTraits[index];
    if (existingTrait) {
      newTraits[index] = { ...existingTrait, [field]: val };
      setTraits(newTraits);
      onChange(Object.fromEntries(newTraits.map((t) => [t.key, t.value] as [string, string])));
    }
  };

  return (
    <div className="space-y-2">
      {/* Existing traits */}
      {traits.length > 0 && (
        <div className="flex flex-wrap gap-2">
          {traits.map((trait, index) => (
            <div
              key={index}
              className="flex items-center gap-1 rounded-lg bg-surface-100 px-2 py-1"
            >
              <input
                type="text"
                value={trait.key}
                onChange={(e) => updateTrait(index, 'key', e.target.value)}
                disabled={disabled}
                className="w-24 border-none bg-transparent text-body-xs font-medium outline-none"
                placeholder="Key"
              />
              <span className="text-text-muted">:</span>
              <input
                type="text"
                value={trait.value}
                onChange={(e) => updateTrait(index, 'value', e.target.value)}
                disabled={disabled}
                className="min-w-[120px] max-w-[200px] flex-1 border-none bg-transparent text-body-xs outline-none"
                placeholder="Value"
              />
              <Button
                type="button"
                variant="ghost"
                size="icon"
                onClick={() => removeTrait(index)}
                disabled={disabled}
                className="h-6 w-6 p-0 text-text-muted hover:text-error"
              >
                <X className="h-3 w-3" />
              </Button>
            </div>
          ))}
        </div>
      )}

      {/* Add new trait */}
      <div className="flex items-center gap-2">
        <input
          type="text"
          value={newTraitKey}
          onChange={(e) => setNewTraitKey(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && addTrait()}
          disabled={disabled}
          placeholder="Trait key"
          className="bg-background w-24 rounded border border-border px-2 py-1 text-body-sm"
        />
        <span className="text-text-muted">:</span>
        <input
          type="text"
          value={newTraitValue}
          onChange={(e) => setNewTraitValue(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && addTrait()}
          disabled={disabled}
          placeholder="Trait value"
          className="bg-background flex-1 rounded border border-border px-2 py-1 text-body-sm"
        />
        <Button
          type="button"
          size="sm"
          onClick={addTrait}
          disabled={disabled || !newTraitKey.trim() || !newTraitValue.trim()}
          className="h-8"
        >
          Add
        </Button>
      </div>
    </div>
  );
}

// ============================================================================
// Beat Card - View Mode
// ============================================================================

function BeatCardView({
  beat,
  actIndex,
  beatIndex,
  candidates,
  isSelected,
  onSelect,
  onCandidateLink,
  onDelete,
  readOnly,
}: BeatCardProps) {
  const candidate = candidates.find((c) => c.id === beat.candidateId);

  return (
    <div
      className={cn(
        'p-4 transition-colors',
        isSelected ? 'border-l-4 border-brand-500 bg-brand-50' : 'hover:bg-surface-50'
      )}
      onClick={() => onSelect?.(beat.id)}
    >
      <div className="flex items-start gap-3">
        {/* Drag handle + position */}
        <div className="flex shrink-0 flex-col items-center gap-1 text-text-muted">
          <GripVertical className="h-5 w-5 cursor-grab opacity-50 hover:opacity-100" />
          <span className="font-mono text-body-xs">
            {actIndex + 1}.{beatIndex + 1}
          </span>
        </div>

        {/* Main content */}
        <div className="min-w-0 flex-1 space-y-3">
          {/* Header: type badge + title */}
          <div className="flex flex-wrap items-center gap-2">
            <BeatTypeBadge beatType={beat.beatType} />
            <h4 className="flex-1 truncate text-body-md font-medium text-text-primary">
              {beat.title || 'Untitled Beat'}
            </h4>
            {beat.durationEstimateMinutes && (
              <Badge variant="outline" className="text-body-xs">
                ⏱ {beat.durationEstimateMinutes} min
              </Badge>
            )}
          </div>

          {/* Candidate link */}
          {beat.candidateId && (
            <div className="flex items-center gap-2 rounded-lg bg-surface-100 p-2">
              <Link className="h-4 w-4 shrink-0 text-text-muted" />
              <div className="min-w-0 flex-1">
                <div className="truncate text-body-sm font-medium text-text-primary">
                  {candidate?.title || 'Linked Candidate'}
                </div>
                {candidate?.duration && (
                  <div className="text-body-xs text-text-muted">
                    {Math.round(candidate.duration / 60)}:
                    {String(candidate.duration % 60).padStart(2, '0')}
                  </div>
                )}
              </div>
              {!readOnly && (
                <Button
                  variant="ghost"
                  size="icon"
                  onClick={(e) => {
                    e.stopPropagation();
                    onCandidateLink?.(beat.id, null);
                  }}
                  className="text-text-muted hover:text-error"
                >
                  <X className="h-4 w-4" />
                </Button>
              )}
            </div>
          )}

          {/* Dialogue preview */}
          {beat.dialogue && (
            <div className="flex items-start gap-2 rounded-lg bg-surface-100 p-2">
              <MessageSquare className="mt-0.5 h-4 w-4 shrink-0 text-text-muted" />
              <div className="min-w-0 flex-1">
                <div className="mb-1 text-body-xs uppercase tracking-wider text-text-muted">
                  Dialogue
                </div>
                <p className="line-clamp-2 text-body-sm text-text-secondary">{beat.dialogue}</p>
              </div>
            </div>
          )}

          {/* Visual notes preview */}
          {beat.visualNotes && (
            <div className="flex items-start gap-2 rounded-lg bg-surface-100 p-2">
              <Eye className="mt-0.5 h-4 w-4 shrink-0 text-text-muted" />
              <div className="min-w-0 flex-1">
                <div className="mb-1 text-body-xs uppercase tracking-wider text-text-muted">
                  Visual Notes
                </div>
                <p className="line-clamp-2 text-body-sm text-text-secondary">{beat.visualNotes}</p>
              </div>
            </div>
          )}
        </div>

        {/* Actions */}
        {!readOnly && (
          <div className="flex shrink-0 flex-col items-end gap-1">
            <Button
              variant="ghost"
              size="icon"
              onClick={(e) => {
                e.stopPropagation();
                onSelect?.(beat.id);
              }}
              className="h-8 w-8"
              aria-label="Edit beat"
            >
              <Edit className="h-4 w-4" />
            </Button>
            <Button
              variant="ghost"
              size="icon"
              onClick={(e) => {
                e.stopPropagation();
                onDelete?.(beat.id);
              }}
              className="h-8 w-8 text-error hover:bg-error/10"
              aria-label="Delete beat"
            >
              <Trash2 className="h-4 w-4" />
            </Button>
          </div>
        )}
      </div>
    </div>
  );
}

// ============================================================================
// Beat Card - Edit Mode
// ============================================================================

function BeatCardEdit({
  beat,
  actIndex,
  beatIndex,
  candidates,
  onSave,
  onCancel,
  onCandidateLink,
}: BeatCardProps) {
  const form = useForm<BeatFormData>({
    resolver: zodResolver(beatSchema),
    defaultValues: {
      beatType: (beat.beatType as BeatType) || 'custom',
      title: beat.title,
      description: beat.description || '',
      dialogue: beat.dialogue || '',
      visualNotes: beat.visualNotes || '',
      durationEstimateMinutes: beat.durationEstimateMinutes,
      candidateId: beat.candidateId || null,
    },
    mode: 'onChange',
  });

  const handleSubmit = (data: BeatFormData) => {
    onSave?.(beat.id, {
      beatType: data.beatType,
      title: data.title,
      description: data.description,
      dialogue: data.dialogue,
      visualNotes: data.visualNotes,
      durationEstimateMinutes: data.durationEstimateMinutes,
      candidateId: data.candidateId ?? undefined,
    });
  };

  return (
    <form
      onSubmit={form.handleSubmit(handleSubmit)}
      className="space-y-4 border-l-4 border-brand-500 bg-brand-50 p-4"
    >
      {/* Header with position */}
      <div className="flex items-center gap-2">
        <span className="text-body-sm font-medium text-brand-700">
          Beat {actIndex + 1}.{beatIndex + 1}
        </span>
        <Controller<BeatFormData>
          name="beatType"
          control={form.control}
          render={({ field }) => {
            const selectValue: string = (field.value as string) ?? 'custom';
            return (
              <Select
                value={selectValue}
                onChange={(e: React.ChangeEvent<HTMLSelectElement>) =>
                  field.onChange(e.target.value as BeatType)
                }
                options={beatTypes.map((type) => ({ value: type.value, label: type.label }))}
                className="w-48"
                fullWidth={false}
              />
            );
          }}
        />
      </div>

      {/* Title */}
      <Controller<BeatFormData>
        name="title"
        control={form.control}
        render={({ field }) => (
          <Input
            placeholder="Beat title"
            value={field.value as string}
            onChange={(e: React.ChangeEvent<HTMLInputElement>) => field.onChange(e.target.value)}
            onBlur={field.onBlur}
            className="w-full"
            fullWidth={true}
          />
        )}
      />

      {/* Description */}
      <Controller<BeatFormData>
        name="description"
        control={form.control}
        render={({ field }) => (
          <Textarea
            placeholder="Description"
            value={field.value as string}
            onChange={(e: React.ChangeEvent<HTMLTextAreaElement>) => field.onChange(e.target.value)}
            onBlur={field.onBlur}
            rows={2}
            className="w-full"
            fullWidth={true}
          />
        )}
      />

      {/* Candidate Linker */}
      <div className="space-y-1">
        <label className="text-body-xs font-medium text-text-secondary">Candidate</label>
        <CandidatePicker
          value={form.watch('candidateId')}
          candidates={candidates}
          onChange={(id) => {
            form.setValue('candidateId', id);
            onCandidateLink?.(beat.id, id);
          }}
        />
      </div>

      {/* Dialogue */}
      <Controller<BeatFormData>
        name="dialogue"
        control={form.control}
        render={({ field }) => (
          <div className="space-y-1">
            <label className="text-body-xs font-medium text-text-secondary">Dialogue</label>
            <Textarea
              placeholder="Character dialogue..."
              value={field.value as string}
              onChange={(e: React.ChangeEvent<HTMLTextAreaElement>) =>
                field.onChange(e.target.value)
              }
              onBlur={field.onBlur}
              rows={3}
              className="w-full"
              fullWidth={true}
            />
          </div>
        )}
      />

      {/* Visual Notes */}
      <Controller<BeatFormData>
        name="visualNotes"
        control={form.control}
        render={({ field }) => (
          <div className="space-y-1">
            <label className="text-body-xs font-medium text-text-secondary">Visual Notes</label>
            <Textarea
              placeholder="Visual direction, camera angles, effects..."
              value={field.value as string}
              onChange={(e: React.ChangeEvent<HTMLTextAreaElement>) =>
                field.onChange(e.target.value)
              }
              onBlur={field.onBlur}
              rows={3}
              className="w-full"
              fullWidth={true}
            />
          </div>
        )}
      />

      {/* Duration */}
      <Controller<BeatFormData>
        name="durationEstimateMinutes"
        control={form.control}
        render={({ field }) => {
          const inputValue = field.value != null ? String(field.value) : '';
          return (
            <div className="space-y-1">
              <label className="text-body-xs font-medium text-text-secondary">
                Duration (minutes)
              </label>
              <Input
                type="number"
                min={0}
                max={480}
                step={1}
                value={inputValue}
                onChange={(e: React.ChangeEvent<HTMLInputElement>) =>
                  field.onChange(e.target.value ? parseInt(e.target.value, 10) : undefined)
                }
                className="w-24"
                onBlur={field.onBlur}
                fullWidth={false}
              />
            </div>
          );
        }}
      />

      {/* Actions */}
      <div className="flex items-center justify-end gap-2 border-t border-border pt-3">
        <Button type="button" variant="ghost" onClick={onCancel} className="text-text-secondary">
          Cancel
        </Button>
        <Button type="submit" className="bg-brand-600 hover:bg-brand-700">
          <Check className="mr-2 h-4 w-4" />
          Save
        </Button>
      </div>
    </form>
  );
}

// ============================================================================
// Beat Card Main Export
// ============================================================================

export function BeatCard({
  beat,
  actIndex,
  beatIndex,
  candidates = [],
  isSelected = false,
  isEditing = false,
  onSelect,
  onUpdate,
  onDelete,
  onCandidateLink,
  readOnly = false,
}: BeatCardProps) {
  const [localEditing, setLocalEditing] = useState(isEditing);

  const handleSave = (beatId: string, data: Partial<BeatDragItem>) => {
    onUpdate?.(beatId, data);
    setLocalEditing(false);
  };

  const handleCancel = () => {
    setLocalEditing(false);
  };

  const handleEdit = () => {
    if (!readOnly) {
      setLocalEditing(true);
      onSelect?.(beat.id);
    }
  };

  if (localEditing || isEditing) {
    return (
      <BeatCardEdit
        beat={beat}
        actIndex={actIndex}
        beatIndex={beatIndex}
        candidates={candidates}
        onSave={handleSave}
        onCancel={handleCancel}
        onCandidateLink={onCandidateLink}
      />
    );
  }

  return (
    <BeatCardView
      beat={beat}
      actIndex={actIndex}
      beatIndex={beatIndex}
      candidates={candidates}
      isSelected={isSelected}
      onSelect={handleEdit}
      onCandidateLink={onCandidateLink}
      onDelete={onDelete}
      readOnly={readOnly}
    />
  );
}

// ============================================================================
// Utility: Format duration
// ============================================================================

export function formatDuration(seconds?: number): string {
  if (!seconds) return '';
  const mins = Math.floor(seconds / 60);
  const secs = seconds % 60;
  return `${mins}:${String(secs).padStart(2, '0')}`;
}
