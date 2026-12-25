'use client';

import { useState } from 'react';
import { useForm, Controller } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import {
  Heart,
  Brain,
  Target,
  AlertTriangle,
  Mic,
  Image,
  Trash2,
  Edit,
  Plus,
  Copy,
  Check,
  X,
  Play,
  Pause,
  Volume2,
  VolumeX,
  Download,
  GripVertical,
} from '@/components/ui/icons';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Textarea } from '@/components/ui/textarea';
import { Badge } from '@/components/ui/badge';
import { Avatar, AvatarFallback, AvatarImage } from '@/components/ui/avatar';
import { Select } from '@/components/ui/select';
import { cn } from '@/lib/utils';
import type { BaseCharacter, CharacterTrait } from '@/hooks/useCharacters';

// ============================================================================
// Types & Schemas
// ============================================================================

const archetypes = [
  { value: 'protagonist', label: 'Protagonist', icon: Heart },
  { value: 'antagonist', label: 'Antagonist', icon: AlertTriangle },
  { value: 'mentor', label: 'Mentor', icon: Brain },
  { value: 'ally', label: 'Ally', icon: Target },
  { value: 'love_interest', label: 'Love Interest', icon: Heart },
  { value: 'trickster', label: 'Trickster', icon: Brain },
  { value: 'guardian', label: 'Guardian', icon: AlertTriangle },
  { value: 'herald', label: 'Herald', icon: Target },
  { value: 'shapeshifter', label: 'Shapeshifter', icon: Brain },
  { value: 'shadow', label: 'Shadow', icon: AlertTriangle },
  { value: 'custom', label: 'Custom', icon: Heart },
] as const;

export type Archetype = (typeof archetypes)[number]['value'];

const archetypeSchema = z.enum(archetypes.map((a) => a.value) as [Archetype, ...Archetype[]]);

const characterSchema = z.object({
  name: z.string().min(1, 'Name is required').max(100),
  role: archetypeSchema.default('custom'),
  description: z.string().max(2000).optional(),
  backstory: z.string().max(5000).optional(),
  goals: z.array(z.string()).optional(),
  conflicts: z.array(z.string()).optional(),
  visualReferences: z.array(z.string()).optional(),
  voiceReferenceKey: z.string().optional().nullable(),
  visualReferenceKey: z.string().optional().nullable(),
});

export type CharacterFormData = z.infer<typeof characterSchema>;

interface CharacterCardProps {
  character: BaseCharacter;
  isLibrary?: boolean;
  isSelected?: boolean;
  isEditing?: boolean;
  onSelect?: (characterId: string) => void;
  onUpdate?: (characterId: string, data: Partial<BaseCharacter>) => void;
  onDelete?: (characterId: string) => void;
  onAddToStory?: (characterId: string) => void;
  onRemoveFromStory?: (characterId: string) => void;
  onDuplicate?: (characterId: string) => void;
  readOnly?: boolean;
  onSave?: (characterId: string, data: Partial<BaseCharacter>) => void;
  onCancel?: () => void;
}

// ============================================================================
// Archetype Badge
// ============================================================================

function ArchetypeBadge({ archetype }: { archetype: string }) {
  const info = archetypes.find((a) => a.value === archetype);
  const Icon = info?.icon || Heart;
  return (
    <Badge variant="secondary" className="gap-1">
      <Icon className="h-3 w-3" />
      {info?.label || archetype}
    </Badge>
  );
}

// ============================================================================
// Audio Player for Voice Reference
// ============================================================================

function VoiceReferencePlayer({ key, name, url }: { key: string; name: string; url?: string }) {
  const [isPlaying, setIsPlaying] = useState(false);
  const [progress, setProgress] = useState(0);
  const audioRef = useState<HTMLAudioElement | null>(null);

  const audio = audioRef[0];
  if (!audio && url) {
    const newAudio = new Audio(url);
    newAudio.addEventListener('timeupdate', () => {
      setProgress((newAudio.currentTime / newAudio.duration) * 100);
    });
    newAudio.addEventListener('ended', () => {
      setIsPlaying(false);
      setProgress(0);
    });
    audioRef[1](newAudio);
  }

  const togglePlay = () => {
    if (!audio) return;
    if (isPlaying) {
      audio.pause();
    } else {
      audio.currentTime = (progress / 100) * audio.duration;
      audio.play();
    }
    setIsPlaying(!isPlaying);
  };

  const handleProgressClick = (e: React.MouseEvent<HTMLDivElement>) => {
    if (!audio) return;
    const rect = e.currentTarget.getBoundingClientRect();
    const percent = (e.clientX - rect.left) / rect.width;
    audio.currentTime = percent * audio.duration;
    setProgress(percent * 100);
  };

  const formatTime = (seconds: number) => {
    const mins = Math.floor(seconds / 60);
    const secs = Math.floor(seconds % 60);
    return `${mins}:${String(secs).padStart(2, '0')}`;
  };

  if (!url) {
    return (
      <div className="flex items-center gap-2 text-body-sm text-text-muted">
        <Mic className="h-4 w-4" />
        <span>{name} (no URL)</span>
      </div>
    );
  }

  return (
    <div className="flex items-center gap-2 rounded-lg bg-surface-100 p-2">
      <Button
        variant="ghost"
        size="icon"
        onClick={togglePlay}
        className="h-8 w-8"
        aria-label={isPlaying ? 'Pause' : 'Play'}
      >
        {isPlaying ? <Pause className="h-4 w-4" /> : <Play className="h-4 w-4" />}
      </Button>
      <div className="min-w-0 flex-1">
        <div className="truncate text-body-sm font-medium">{name}</div>
        <div className="flex items-center gap-2">
          <div
            className="relative h-1.5 flex-1 cursor-pointer rounded-full bg-surface-200"
            onClick={handleProgressClick}
          >
            <div
              className="h-full rounded-full bg-brand-500 transition-all"
              style={{ width: `${progress}%` }}
            />
          </div>
          <span className="w-16 text-right font-mono text-body-xs text-text-muted">
            {audio ? formatTime(audio.currentTime) : '0:00'}
          </span>
          <span className="w-16 font-mono text-body-xs text-text-muted">
            {audio && audio.duration ? formatTime(audio.duration) : '0:00'}
          </span>
        </div>
      </div>
      <Button variant="ghost" size="icon" className="h-8 w-8">
        <Download className="h-4 w-4" />
      </Button>
    </div>
  );
}

// ============================================================================
// Image Preview for Visual Reference
// ============================================================================

function VisualReferencePreview({
  key,
  name,
  url,
  mimeType,
}: {
  key: string;
  name: string;
  url?: string;
  mimeType?: string;
}) {
  if (!url) {
    return (
      <div className="flex items-center gap-2 text-body-sm text-text-muted">
        <Image className="h-4 w-4" />
        <span>{name} (no URL)</span>
      </div>
    );
  }

  const isVideo = mimeType?.startsWith('video/');

  return (
    <div className="group relative">
      {isVideo ? (
        <video
          src={url}
          className="aspect-video w-full rounded-lg bg-surface-100"
          muted
          preload="metadata"
        />
      ) : (
        <img
          src={url}
          alt={name}
          className="aspect-video w-full rounded-lg object-cover"
          loading="lazy"
        />
      )}
      <div className="absolute inset-0 flex items-center justify-center gap-2 rounded-lg bg-black/50 opacity-0 transition-opacity group-hover:opacity-100">
        <Button variant="ghost" size="icon" className="h-8 w-8 bg-white/20 text-white">
          <Play className="h-4 w-4" />
        </Button>
        <Button variant="ghost" size="icon" className="h-8 w-8 bg-white/20 text-white">
          <Download className="h-4 w-4" />
        </Button>
      </div>
      <div className="absolute bottom-2 left-2 right-2 truncate rounded bg-black/50 px-2 py-1 text-body-xs text-white">
        {name}
      </div>
    </div>
  );
}

// ============================================================================
// Trait Chips Display
// ============================================================================

function TraitChipsDisplay({ traits }: { traits: Record<string, unknown> }) {
  const entries = Object.entries(traits);
  if (entries.length === 0) return null;

  const traitIcons = {
    personality: Brain,
    goal: Target,
    conflict: AlertTriangle,
    default: Heart,
  } as const;

  return (
    <div className="flex flex-wrap gap-1.5">
      {entries.map(([key, value]) => {
        const lowerKey = key.toLowerCase();
        let IconComponent = traitIcons.default;
        if (lowerKey.includes('personality') || lowerKey.includes('trait'))
          IconComponent = traitIcons.personality;
        else if (lowerKey.includes('goal')) IconComponent = traitIcons.goal;
        else if (lowerKey.includes('conflict') || lowerKey.includes('fear'))
          IconComponent = traitIcons.conflict;

        const displayValue = typeof value === 'string' ? value : JSON.stringify(value);

        return (
          <Badge key={key} variant="outline" className="h-5 gap-1 px-2 text-body-xs">
            <IconComponent className="h-2.5 w-2.5" />
            <span className="max-w-[120px] truncate">
              {key}: {displayValue}
            </span>
          </Badge>
        );
      })}
    </div>
  );
}

// ============================================================================
// Character Card - View Mode
// ============================================================================

function CharacterCardView({
  character,
  isLibrary,
  isSelected,
  onSelect,
  onDelete,
  onAddToStory,
  onRemoveFromStory,
  onDuplicate,
  readOnly,
}: CharacterCardProps) {
  const hasVoiceRef = !!character.voice_reference_key;
  const hasVisualRef = !!character.visual_reference_key;

  return (
    <Card
      className={cn(
        'transition-all duration-200',
        isSelected ? 'bg-brand-50 ring-2 ring-brand-500' : 'hover:shadow-md'
      )}
    >
      <CardContent className="p-4">
        <div className="flex items-start gap-4">
          {/* Avatar */}
          <Avatar className="h-16 w-16 shrink-0">
            <AvatarImage
              src={
                character.visual_reference_key
                  ? `/api/media/${character.visual_reference_key}`
                  : undefined
              }
              alt={character.name}
            />
            <AvatarFallback className="bg-brand-100 text-xl font-bold text-brand-700">
              {character.name.charAt(0).toUpperCase()}
            </AvatarFallback>
          </Avatar>

          {/* Main content */}
          <div className="min-w-0 flex-1 space-y-2">
            {/* Header: name + archetype */}
            <div className="flex flex-wrap items-center gap-2">
              <h4 className="flex-1 truncate text-body-lg font-semibold text-text-primary">
                {character.name}
              </h4>
              <ArchetypeBadge archetype={character.role} />
              {character.sort_order > 0 && (
                <Badge variant="outline" className="text-body-xs">
                  #{character.sort_order}
                </Badge>
              )}
            </div>

            {/* Description */}
            {character.description && (
              <p className="line-clamp-2 text-body-sm text-text-secondary">
                {character.description}
              </p>
            )}

            {/* Backstory preview */}
            {character.backstory && (
              <p className="line-clamp-1 text-body-sm text-text-muted">{character.backstory}</p>
            )}

            {/* Traits */}
            <TraitChipsDisplay traits={character.traits} />

            {/* References */}
            {(hasVoiceRef || hasVisualRef) && (
              <div className="flex items-center gap-4 border-t border-border pt-2">
                {hasVoiceRef && (
                  <div
                    data-testid="voice-player"
                    className="flex items-center gap-1 text-body-xs text-text-muted"
                  >
                    <Mic className="h-3 w-3" />
                    <span>Voice ref</span>
                  </div>
                )}
                {hasVisualRef && (
                  <div
                    data-testid="visual-ref"
                    className="flex items-center gap-1 text-body-xs text-text-muted"
                  >
                    <Image className="h-3 w-3" />
                    <span>Visual ref</span>
                  </div>
                )}
              </div>
            )}
          </div>

          {/* Actions */}
          {!readOnly && (
            <div className="flex shrink-0 flex-col items-end gap-1">
              {!isLibrary && (
                <Button
                  variant="ghost"
                  size="icon"
                  onClick={(e) => {
                    e.stopPropagation();
                    onRemoveFromStory?.(character.id);
                  }}
                  className="h-8 w-8 text-text-muted hover:text-error"
                  aria-label="Remove from story"
                >
                  <Trash2 className="h-4 w-4" />
                </Button>
              )}
              {isLibrary && (
                <Button
                  variant="outline"
                  size="sm"
                  onClick={(e) => {
                    e.stopPropagation();
                    onAddToStory?.(character.id);
                  }}
                  className="h-8"
                  aria-label="Add to story"
                >
                  <Plus className="mr-1.5 h-3.5 w-3.5" />
                  Add to Story
                </Button>
              )}
              <Button
                variant="ghost"
                size="icon"
                onClick={(e) => {
                  e.stopPropagation();
                  onSelect?.(character.id);
                }}
                className="h-8 w-8"
                aria-label="Edit character"
              >
                <Edit className="h-4 w-4" />
              </Button>
              {isLibrary && (
                <Button
                  variant="ghost"
                  size="icon"
                  onClick={(e) => {
                    e.stopPropagation();
                    onDuplicate?.(character.id);
                  }}
                  className="h-8 w-8"
                  aria-label="Duplicate character"
                >
                  <Copy className="h-4 w-4" />
                </Button>
              )}
              {isLibrary && (
                <Button
                  variant="ghost"
                  size="icon"
                  onClick={(e) => {
                    e.stopPropagation();
                    onDelete?.(character.id);
                  }}
                  className="h-8 w-8 text-error hover:bg-error/10"
                  aria-label="Delete character"
                >
                  <Trash2 className="h-4 w-4" />
                </Button>
              )}
            </div>
          )}
        </div>
      </CardContent>
    </Card>
  );
}

// ============================================================================
// Character Card - Edit Mode
// ============================================================================

function CharacterCardEdit({
  character,
  isLibrary,
  onSave,
  onCancel,
}: {
  character: BaseCharacter;
  isLibrary: boolean;
  onSave: (characterId: string, data: Partial<BaseCharacter>) => void;
  onCancel: () => void;
}) {
  const form = useForm<CharacterFormData>({
    resolver: zodResolver(characterSchema),
    defaultValues: {
      name: character.name,
      role: character.role as Archetype,
      description: character.description || '',
      backstory: character.backstory || '',
      goals: Array.isArray(character.traits.goals) ? (character.traits.goals as string[]) : [],
      conflicts: Array.isArray(character.traits.conflicts)
        ? (character.traits.conflicts as string[])
        : [],
      visualReferences: character.visual_references || [],
      voiceReferenceKey: character.voice_reference_key || null,
      visualReferenceKey: character.visual_reference_key || null,
    },
    mode: 'onChange',
  });

  const handleSubmit = (data: CharacterFormData) => {
    const traits: Record<string, unknown> = {};
    if (data.goals?.length) traits.goals = data.goals;
    if (data.conflicts?.length) traits.conflicts = data.conflicts;
    if (data.visualReferences?.length) traits.visualReferences = data.visualReferences;

    onSave?.(character.id, {
      name: data.name,
      role: data.role,
      description: data.description || undefined,
      backstory: data.backstory || undefined,
      traits,
      voice_reference_key: data.voiceReferenceKey || undefined,
      visual_reference_key: data.visualReferenceKey || undefined,
    });
  };

  return (
    <form
      onSubmit={form.handleSubmit(handleSubmit)}
      className="space-y-4 border-l-4 border-brand-500 bg-brand-50 p-4"
    >
      {/* Name + Archetype */}
      <div className="grid gap-4 sm:grid-cols-2">
        <Controller
          name="name"
          control={form.control}
          render={({ field }) => (
            <div className="space-y-1">
              <label className="text-body-xs font-medium text-text-secondary">Name</label>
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
          control={form.control}
          render={({ field }) => (
            <div className="space-y-1">
              <label className="text-body-xs font-medium text-text-secondary">Archetype</label>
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
      <Controller
        name="description"
        control={form.control}
        render={({ field }) => (
          <div className="space-y-1">
            <label className="text-body-xs font-medium text-text-secondary">Description</label>
            <Textarea
              {...field}
              placeholder="Brief description"
              rows={2}
              className="w-full"
              onBlur={field.onBlur}
            />
          </div>
        )}
      />

      {/* Backstory */}
      <Controller
        name="backstory"
        control={form.control}
        render={({ field }) => (
          <div className="space-y-1">
            <label className="text-body-xs font-medium text-text-secondary">Backstory</label>
            <Textarea
              {...field}
              placeholder="Character backstory"
              rows={3}
              className="w-full"
              onBlur={field.onBlur}
            />
          </div>
        )}
      />

      {/* Goals */}
      <div className="space-y-1">
        <label className="text-body-xs font-medium text-text-secondary">Goals</label>
        <Controller<CharacterFormData>
          name="goals"
          control={form.control}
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
                        const newGoals = goals.filter((_: string, i: number) => i !== index);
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
        <label className="text-body-xs font-medium text-text-secondary">Conflicts / Fears</label>
        <Controller<CharacterFormData>
          name="conflicts"
          control={form.control}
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
          <Controller<CharacterFormData>
            name="voiceReferenceKey"
            control={form.control}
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
          <Controller<CharacterFormData>
            name="visualReferenceKey"
            control={form.control}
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
// Character Card Main Export
// ============================================================================

export function CharacterCard({
  character,
  isLibrary = false,
  isSelected = false,
  isEditing = false,
  onSelect,
  onUpdate,
  onDelete,
  onAddToStory,
  onRemoveFromStory,
  onDuplicate,
  readOnly = false,
}: CharacterCardProps) {
  const [localEditing, setLocalEditing] = useState(isEditing);

  const handleSave = (characterId: string, data: Partial<BaseCharacter>) => {
    onUpdate?.(characterId, data);
    setLocalEditing(false);
  };

  const handleCancel = () => {
    setLocalEditing(false);
  };

  const handleEdit = () => {
    if (!readOnly) {
      setLocalEditing(true);
      onSelect?.(character.id);
    }
  };

  if (localEditing || isEditing) {
    return (
      <CharacterCardEdit
        character={character}
        isLibrary={isLibrary}
        onSave={handleSave}
        onCancel={handleCancel}
      />
    );
  }

  return (
    <CharacterCardView
      character={character}
      isLibrary={isLibrary}
      isSelected={isSelected}
      onSelect={handleEdit}
      onDelete={onDelete}
      onAddToStory={onAddToStory}
      onRemoveFromStory={onRemoveFromStory}
      onDuplicate={onDuplicate}
      readOnly={readOnly}
    />
  );
}
