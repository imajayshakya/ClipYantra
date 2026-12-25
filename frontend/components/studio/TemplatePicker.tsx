'use client';

import { useState } from 'react';
import { cn } from '@/lib/utils';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardFooter, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { ChevronRight, Check, Sparkles } from 'lucide-react';
import { StoryTemplate } from '@/hooks/useTemplates';

interface TemplatePickerProps {
  templates: StoryTemplate[];
  selectedTemplateId?: string;
  onSelect: (templateId: string) => void;
  onPreview?: (template: StoryTemplate) => void;
  showSystemBadge?: boolean;
  className?: string;
  emptyMessage?: string;
  emptyAction?: React.ReactNode | (() => React.ReactNode);
}

export function TemplatePicker({
  templates,
  selectedTemplateId,
  onSelect,
  onPreview,
  showSystemBadge = true,
  className,
  emptyMessage = 'No templates available',
  emptyAction,
}: TemplatePickerProps) {
  const [hoveredId, setHoveredId] = useState<string | null>(null);

  if (templates.length === 0) {
    return (
      <div
        className={cn(
          'flex flex-col items-center justify-center px-6 py-12 text-center',
          className
        )}
      >
        <div className="text-muted-foreground mb-4">
          <Sparkles className="mx-auto mb-4 h-12 w-12 opacity-50" />
          <p className="text-lg">{emptyMessage}</p>
        </div>
        {emptyAction && (
          <div className="mt-4">
            {typeof emptyAction === 'function' ? emptyAction() : emptyAction}
          </div>
        )}
      </div>
    );
  }

  // Group templates by type
  const systemTemplates = templates.filter((t) => t.is_system);
  const workspaceTemplates = templates.filter((t) => !t.is_system);

  return (
    <div className={cn('space-y-6', className)}>
      {systemTemplates.length > 0 && (
        <section>
          <div className="mb-4 flex items-center justify-between">
            <h2 className="text-foreground flex items-center gap-2 text-sm font-semibold">
              <Sparkles className="text-primary h-4 w-4" />
              System Templates
            </h2>
            {showSystemBadge && (
              <Badge variant="secondary" className="gap-1">
                <span className="relative flex h-2 w-2">
                  <span className="bg-primary absolute inline-flex h-full w-full animate-ping rounded-full opacity-75"></span>
                  <span className="bg-primary relative inline-flex h-2 w-2 rounded-full"></span>
                </span>
                Built-in
              </Badge>
            )}
          </div>
          <TemplateGrid
            templates={systemTemplates}
            selectedTemplateId={selectedTemplateId}
            onSelect={onSelect}
            onPreview={onPreview}
            hoveredId={hoveredId}
            setHoveredId={setHoveredId}
          />
        </section>
      )}

      {workspaceTemplates.length > 0 && (
        <section>
          <h2 className="text-foreground mb-4 flex items-center gap-2 text-sm font-semibold">
            <span className="bg-muted h-4 w-4 rounded" />
            Workspace Templates
          </h2>
          <TemplateGrid
            templates={workspaceTemplates}
            selectedTemplateId={selectedTemplateId}
            onSelect={onSelect}
            onPreview={onPreview}
            hoveredId={hoveredId}
            setHoveredId={setHoveredId}
          />
        </section>
      )}

      {systemTemplates.length === 0 && workspaceTemplates.length === 0 && (
        <div className="text-muted-foreground py-12 text-center">
          <p>{emptyMessage}</p>
        </div>
      )}
    </div>
  );
}

interface TemplateGridProps {
  templates: StoryTemplate[];
  selectedTemplateId?: string;
  onSelect: (templateId: string) => void;
  onPreview?: (template: StoryTemplate) => void;
  hoveredId: string | null;
  setHoveredId: (id: string | null) => void;
}

function TemplateGrid({
  templates,
  selectedTemplateId,
  onSelect,
  onPreview,
  hoveredId,
  setHoveredId,
}: TemplateGridProps) {
  return (
    <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
      {templates.map((template) => (
        <TemplateCard
          key={template.id}
          template={template}
          isSelected={selectedTemplateId === template.id}
          onSelect={onSelect}
          onPreview={onPreview}
          isHovered={hoveredId === template.id}
          onMouseEnter={() => setHoveredId(template.id)}
          onMouseLeave={() => setHoveredId(null)}
        />
      ))}
    </div>
  );
}

interface TemplateCardProps {
  template: StoryTemplate;
  isSelected: boolean;
  onSelect: (templateId: string) => void;
  onPreview?: (template: StoryTemplate) => void;
  isHovered: boolean;
  onMouseEnter: () => void;
  onMouseLeave: () => void;
}

function TemplateCard({
  template,
  isSelected,
  onSelect,
  onPreview,
  isHovered,
  onMouseEnter,
  onMouseLeave,
}: TemplateCardProps) {
  const categoryLabels: Record<string, string> = {
    screenplay: 'Screenplay',
    novel: 'Novel',
    short_story: 'Short Story',
    series: 'Series',
  };

  const categoryColors: Record<string, string> = {
    screenplay: 'bg-blue-100 text-blue-800 dark:bg-blue-900/30 dark:text-blue-400',
    novel: 'bg-purple-100 text-purple-800 dark:bg-purple-900/30 dark:text-purple-400',
    short_story: 'bg-green-100 text-green-800 dark:bg-green-900/30 dark:text-green-400',
    series: 'bg-orange-100 text-orange-800 dark:bg-orange-900/30 dark:text-orange-400',
  };

  const structure = template.structure as Record<string, unknown>;
  const actCount = (structure?.acts as unknown[])?.length || 0;
  const beatCount = (structure?.beats as unknown[])?.length || 0;
  const characterCount = (template.default_characters as unknown[])?.length || 0;

  return (
    <Card
      className={cn(
        'relative cursor-pointer overflow-hidden transition-all duration-200',
        'hover:border-primary/50 hover:shadow-lg',
        isSelected && 'border-primary bg-primary/5 border-2 shadow-lg',
        isHovered && !isSelected && 'border-primary/30 shadow-md'
      )}
      onMouseEnter={onMouseEnter}
      onMouseLeave={onMouseLeave}
      onClick={() => onSelect(template.id)}
    >
      {/* Selection indicator */}
      {isSelected && <div className="bg-primary/5 pointer-events-none absolute inset-0 z-10" />}

      {/* Template type badge */}
      <div className="absolute right-3 top-3 z-20 flex gap-1">
        {template.is_system && (
          <Badge variant="outline" className="gap-1 text-xs">
            <Sparkles className="h-3 w-3" />
            System
          </Badge>
        )}
        {template.is_public && !template.is_system && (
          <Badge variant="secondary" className="text-xs">
            Public
          </Badge>
        )}
      </div>

      <CardHeader className="pb-3">
        <div className="flex items-start justify-between gap-2">
          <div className="min-w-0 flex-1">
            <CardTitle className="truncate pr-8 text-lg">{template.name}</CardTitle>
            {template.category && (
              <Badge className={cn('mt-2 text-xs', categoryColors[template.category])}>
                {categoryLabels[template.category] || template.category}
              </Badge>
            )}
          </div>
          {isSelected && <Check className="text-primary h-5 w-5 flex-shrink-0" />}
        </div>

        {template.description && (
          <p className="text-muted-foreground mt-2 line-clamp-2 text-sm">{template.description}</p>
        )}
      </CardHeader>

      <CardContent className="space-y-3 pb-3">
        {/* Stats */}
        <div className="text-muted-foreground flex items-center gap-4 text-xs">
          {actCount > 0 && (
            <span className="flex items-center gap-1">
              <span className="font-medium">{actCount}</span> Act{actCount !== 1 ? 's' : ''}
            </span>
          )}
          {beatCount > 0 && (
            <span className="flex items-center gap-1">
              <span className="font-medium">{beatCount}</span> Beat{beatCount !== 1 ? 's' : ''}
            </span>
          )}
          {characterCount > 0 && (
            <span className="flex items-center gap-1">
              <span className="font-medium">{characterCount}</span> Character
              {characterCount !== 1 ? 's' : ''}
            </span>
          )}
        </div>

        {/* Structure preview */}
        {actCount > 0 && (structure?.acts as unknown[])?.length && (
          <div className="max-h-24 space-y-1 overflow-hidden">
            {(structure!.acts as unknown[])?.slice(0, 3).map((act: unknown, i: number) => {
              const actObj = act as Record<string, unknown>;
              return (
                <div key={i} className="text-muted-foreground flex items-center gap-2 text-xs">
                  <span className="bg-muted-foreground/50 h-1 w-1 flex-shrink-0 rounded-full"></span>
                  <span className="truncate font-medium">
                    {String(actObj.name || actObj.title || `Act ${i + 1}`)}
                  </span>
                  {(actObj.beats as unknown[])?.length && (
                    <span className="text-muted-foreground/50">
                      ({(actObj.beats as unknown[]).length} beats)
                    </span>
                  )}
                </div>
              );
            })}
            {(structure!.acts as unknown[]).length > 3 && (
              <div className="text-muted-foreground/50 pl-5 text-xs">
                +{(structure!.acts as unknown[]).length - 3} more acts
              </div>
            )}
          </div>
        )}
      </CardContent>

      <CardFooter className="flex items-center justify-between pb-3 pt-0">
        <div className="text-muted-foreground flex items-center gap-2 text-xs">
          {template.created_at && (
            <time dateTime={template.created_at}>
              {new Date(template.created_at).toLocaleDateString()}
            </time>
          )}
        </div>

        <div className="flex items-center gap-2">
          {onPreview && (
            <Button
              variant="outline"
              size="sm"
              onClick={(e) => {
                e.stopPropagation();
                onPreview(template);
              }}
              className="h-8 px-3 text-xs"
            >
              Preview
            </Button>
          )}
          <Button
            variant={isSelected ? 'primary' : 'outline'}
            size="sm"
            onClick={(e) => {
              e.stopPropagation();
              onSelect(template.id);
            }}
            className="h-8 px-3 text-xs"
            disabled={isSelected}
          >
            {isSelected ? 'Selected' : 'Select'}
            <ChevronRight className="ml-1 h-3 w-3" />
          </Button>
        </div>
      </CardFooter>
    </Card>
  );
}

// Export a simpler variant for inline use
export function TemplatePickerInline({
  templates,
  selectedTemplateId,
  onSelect,
  className,
}: {
  templates: StoryTemplate[];
  selectedTemplateId?: string;
  onSelect: (templateId: string) => void;
  className?: string;
}) {
  return (
    <div className={cn('flex flex-wrap gap-3', className)}>
      {templates.map((template) => (
        <Button
          key={template.id}
          variant={selectedTemplateId === template.id ? 'primary' : 'outline'}
          onClick={() => onSelect(template.id)}
          className="gap-2"
        >
          <span className="font-medium">{template.name}</span>
          {template.category && (
            <Badge variant="secondary" className="text-xs">
              {template.category}
            </Badge>
          )}
        </Button>
      ))}
    </div>
  );
}
