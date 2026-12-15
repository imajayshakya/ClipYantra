'use client';

import { useState, useCallback, useMemo, useEffect } from 'react';
import {
  useGenerateStory,
  useRegenerateStory,
  useStoryGenerationStatus,
  GENERATION_STAGES,
  StoryGenerationRequest,
  StoryRegenerateRequest,
} from '@/hooks/useStoryGeneration';
import { useStoryGenerations } from '@/hooks/useStory';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Progress } from '@/components/ui/progress';
import { Badge } from '@/components/ui/badge';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
  DialogTrigger,
  DialogFooter,
} from '@/components/ui/dialog';
import { Label } from '@/components/ui/label';
import {
  SelectRoot,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { Textarea } from '@/components/ui/textarea';
import { Input } from '@/components/ui/input';
import { Switch } from '@/components/ui/switch';
import { Separator } from '@/components/ui/separator';
import { ScrollArea } from '@/components/ui/scroll-area';
import {
  Sparkles,
  Loader2,
  CheckCircle,
  XCircle,
  AlertCircle,
  RotateCcw,
  MessageSquare,
  Settings,
  Eye,
  ExternalLink,
  ChevronDown,
  ChevronUp,
  Copy,
  Trash2,
} from '@/components/ui/icons';
import { cn } from '@/lib/utils';
import { api } from '@/lib/api';

interface GenerationPanelProps {
  storyId: string;
  templateId?: string;
  candidateMediaAssetIds?: string[];
  availableTemplates?: Array<{ id: string; name: string }>;
  availableMediaAssets?: Array<{ id: string; name: string; duration_seconds?: number }>;
  onGenerationComplete?: (generationId: string) => void;
  onGenerationError?: (error: string) => void;
}

export function GenerationPanel({
  storyId,
  templateId,
  candidateMediaAssetIds = [],
  availableTemplates = [],
  availableMediaAssets = [],
  onGenerationComplete,
  onGenerationError,
}: GenerationPanelProps) {
  const [isRegenerateOpen, setIsRegenerateOpen] = useState(false);
  const [regenerateConfig, setRegenerateConfig] = useState<StoryRegenerateRequest>({
    template_id: templateId || '',
    candidate_media_asset_ids: candidateMediaAssetIds,
    custom_instructions: '',
  });
  const [showErrorDetails, setShowErrorDetails] = useState(false);
  const [errorDetails, setErrorDetails] = useState<string>('');

  const generateMutation = useGenerateStory();
  const regenerateMutation = useRegenerateStory();
  const { data: generations } = useStoryGenerations(storyId);

  // Get the latest running generation job_id
  const latestRunningGeneration = useMemo(() => {
    if (!generations) return null;
    return generations.find((g) => g.status === 'running' || g.status === 'pending') || null;
  }, [generations]);

  const jobId = latestRunningGeneration?.id || null;
  const isGenerating = generateMutation.isPending || regenerateMutation.isPending || !!jobId;

  // SSE status polling
  const {
    latestEvent,
    isConnected,
    error: sseError,
    disconnect,
  } = useStoryGenerationStatus(storyId, jobId, !!jobId);

  // Current stage from SSE
  const currentStage = latestEvent?.stage || 'load_context';
  const currentProgress = latestEvent?.progress || 0;
  const currentStatus = latestEvent?.status || 'pending';
  const generationError = latestEvent?.error;

  // Overall progress calculation
  const stageIndex = GENERATION_STAGES.findIndex((s) => s.id === currentStage);
  const completedStages = Math.max(0, stageIndex);
  const overallProgress = Math.min(
    100,
    (completedStages / GENERATION_STAGES.length) * 100 + currentProgress / GENERATION_STAGES.length
  );

  // Handle generate click
  const handleGenerate = useCallback(async () => {
    if (!templateId) {
      onGenerationError?.('Please select a template first');
      return;
    }
    if (candidateMediaAssetIds.length === 0) {
      onGenerationError?.('Please select at least one candidate media asset');
      return;
    }

    try {
      await generateMutation.mutateAsync({
        storyId,
        data: {
          template_id: templateId,
          candidate_media_asset_ids: candidateMediaAssetIds,
        },
      });
    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : 'Failed to start generation';
      onGenerationError?.(errorMessage);
    }
  }, [storyId, templateId, candidateMediaAssetIds, generateMutation, onGenerationError]);

  // Handle regenerate submit
  const handleRegenerateSubmit = useCallback(async () => {
    try {
      await regenerateMutation.mutateAsync({
        storyId,
        data: {
          ...regenerateConfig,
          previous_generation_id: latestRunningGeneration?.id,
        },
      });
      setIsRegenerateOpen(false);
    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : 'Failed to regenerate';
      onGenerationError?.(errorMessage);
    }
  }, [
    storyId,
    regenerateConfig,
    regenerateMutation,
    latestRunningGeneration?.id,
    onGenerationError,
  ]);

  // Handle SSE complete event
  useEffect(() => {
    if (latestEvent?.type === 'complete' && latestEvent.generation_id) {
      onGenerationComplete?.(latestEvent.generation_id);
    }
    if (latestEvent?.type === 'error' && latestEvent.error) {
      onGenerationError?.(latestEvent.error);
      setErrorDetails(latestEvent.error);
      setShowErrorDetails(true);
    }
  }, [latestEvent, onGenerationComplete, onGenerationError]);

  // Get stage status
  const getStageStatus = (stageId: string) => {
    const idx = GENERATION_STAGES.findIndex((s) => s.id === stageId);
    if (idx < stageIndex) return 'completed';
    if (idx === stageIndex) return currentStatus === 'error' ? 'error' : 'active';
    return 'pending';
  };

  const getStageIcon = (stageId: string) => {
    const status = getStageStatus(stageId);
    if (status === 'completed') return <CheckCircle className="h-5 w-5 text-green-500" />;
    if (status === 'active') return <Loader2 className="h-5 w-5 animate-spin text-blue-500" />;
    if (status === 'error') return <XCircle className="h-5 w-5 text-red-500" />;
    return <span className="text-muted-foreground/30 h-5 w-5" />;
  };

  return (
    <Card className="w-full">
      <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
        <div className="space-y-1">
          <CardTitle className="flex items-center gap-2 text-lg">
            <Sparkles className="h-5 w-5 text-purple-600" />
            AI Story Generation
          </CardTitle>
          <CardDescription>
            Generate story structures, beats, and characters from your media candidates
          </CardDescription>
        </div>
        <Badge variant={isGenerating ? 'default' : 'secondary'} className="gap-1">
          {isGenerating && <Loader2 className="h-3 w-3 animate-spin" />}
          {isGenerating ? 'Generating...' : 'Ready'}
        </Badge>
      </CardHeader>

      <CardContent className="space-y-6">
        {/* Generation Trigger */}
        {!isGenerating ? (
          <div className="space-y-4">
            <div className="grid gap-4 sm:grid-cols-2">
              <div className="space-y-2">
                <Label htmlFor="template-select">Template</Label>
                <SelectRoot
                  value={templateId || ''}
                  onValueChange={(value) => (regenerateConfig.template_id = value)}
                  disabled={!availableTemplates.length}
                >
                  <SelectTrigger id="template-select">
                    <SelectValue placeholder="Select a story template" />
                  </SelectTrigger>
                  <SelectContent>
                    {availableTemplates.map((t) => (
                      <SelectItem key={t.id} value={t.id}>
                        {t.name}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </SelectRoot>
                {!availableTemplates.length && (
                  <p className="text-muted-foreground text-xs">No templates available</p>
                )}
              </div>
              <div className="space-y-2">
                <Label>Candidates Selected</Label>
                <div className="rounded-border bg-muted p-3 text-sm">
                  {candidateMediaAssetIds.length > 0 ? (
                    <span className="font-medium">
                      {candidateMediaAssetIds.length} media asset(s)
                    </span>
                  ) : (
                    <span className="text-muted-foreground">No candidates selected</span>
                  )}
                </div>
              </div>
            </div>

            <div className="space-y-2">
              <Label htmlFor="custom-instructions">Custom Instructions (Optional)</Label>
              <Textarea
                id="custom-instructions"
                placeholder="Add specific guidance for the AI (e.g., 'Focus on character development', 'Make it educational for teens')"
                value={regenerateConfig.custom_instructions || ''}
                onChange={(e) =>
                  setRegenerateConfig((prev) => ({ ...prev, custom_instructions: e.target.value }))
                }
                rows={3}
                className="resize-none"
              />
            </div>

            <Button
              onClick={handleGenerate}
              disabled={
                !templateId || candidateMediaAssetIds.length === 0 || generateMutation.isPending
              }
              className="w-full gap-2"
              size="lg"
            >
              <Sparkles className="h-5 w-5" />
              Generate Story
            </Button>

            {generateMutation.isError && (
              <div className="rounded-border flex items-center gap-2 border border-red-200 bg-red-50 p-3 text-sm text-red-700">
                <AlertCircle className="h-4 w-4 flex-shrink-0" />
                <span>Failed to start generation: {generateMutation.error?.message}</span>
                <Button variant="ghost" size="icon" onClick={() => generateMutation.reset()}>
                  <XCircle className="h-4 w-4" />
                </Button>
              </div>
            )}
          </div>
        ) : (
          // Generation in progress - show progress stages
          <div className="space-y-4">
            {/* Overall Progress */}
            <div className="space-y-2">
              <div className="flex items-center justify-between text-sm">
                <span className="font-medium">
                  {latestEvent?.stage
                    ? GENERATION_STAGES.find((s) => s.id === latestEvent.stage)?.label ||
                      latestEvent.stage
                    : 'Initializing...'}
                </span>
                <span className="text-muted-foreground">{Math.round(overallProgress)}%</span>
              </div>
              <Progress value={overallProgress} className="h-2" />
              <p className="text-muted-foreground text-xs">
                {isConnected ? 'Connected' : 'Connecting...'}
                {sseError && ` - ${sseError}`}
              </p>
            </div>

            {/* Stage Details */}
            <div className="space-y-3">
              {GENERATION_STAGES.map((stage) => {
                const status = getStageStatus(stage.id);
                const isActive = status === 'active';
                const isCompleted = status === 'completed';
                const isError = status === 'error';

                return (
                  <div
                    key={stage.id}
                    className={cn(
                      'flex items-start gap-3 rounded-lg p-3 transition-colors',
                      isActive && 'border border-blue-200 bg-blue-50',
                      isCompleted && 'border border-green-200 bg-green-50',
                      isError && 'border border-red-200 bg-red-50',
                      status === 'pending' && 'bg-muted/30'
                    )}
                  >
                    <div className="mt-0.5 flex-shrink-0">{getStageIcon(stage.id)}</div>
                    <div className="min-w-0 flex-1">
                      <div className="flex items-center gap-2">
                        <span className="text-sm font-medium">{stage.label}</span>
                        {isActive && (
                          <span className="rounded-full bg-blue-100 px-2 py-0.5 text-xs text-blue-700">
                            In Progress
                          </span>
                        )}
                        {isCompleted && (
                          <span className="rounded-full bg-green-100 px-2 py-0.5 text-xs text-green-700">
                            Complete
                          </span>
                        )}
                        {isError && (
                          <span className="rounded-full bg-red-100 px-2 py-0.5 text-xs text-red-700">
                            Error
                          </span>
                        )}
                      </div>
                      <p className="text-muted-foreground mt-0.5 text-xs">{stage.description}</p>
                      {isActive && <Progress value={currentProgress} className="mt-2 h-1.5" />}
                    </div>
                  </div>
                );
              })}
            </div>

            {/* Error Display */}
            {(generationError || generateMutation.isError || regenerateMutation.isError) && (
              <div className="rounded-border border border-red-200 bg-red-50 p-4">
                <div className="flex items-start gap-3">
                  <AlertCircle className="mt-0.5 h-5 w-5 flex-shrink-0 text-red-500" />
                  <div className="flex-1">
                    <p className="font-medium text-red-700">Generation Failed</p>
                    <p className="mt-1 text-sm text-red-600">
                      {generationError ||
                        generateMutation.error?.message ||
                        regenerateMutation.error?.message}
                    </p>
                    <div className="mt-3 flex items-center gap-2">
                      <Button variant="outline" size="sm" onClick={() => setShowErrorDetails(true)}>
                        <MessageSquare className="mr-1 h-4 w-4" />
                        View Details
                      </Button>
                      <Button variant="primary" size="sm" onClick={handleGenerate}>
                        <RotateCcw className="mr-1 h-4 w-4" />
                        Retry
                      </Button>
                    </div>
                  </div>
                </div>
              </div>
            )}

            {/* Cancel Button */}
            <Button
              variant="outline"
              className="w-full"
              onClick={() => {
                disconnect();
                // Note: Actual cancellation would require backend API call
              }}
            >
              <XCircle className="mr-2 h-4 w-4" />
              Cancel Generation
            </Button>
          </div>
        )}

        {/* Generation History */}
        {generations && generations.length > 0 && (
          <div className="space-y-3 border-t pt-4">
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-medium">Generation History</h3>
              <Badge variant="outline" className="text-xs">
                {generations.length} total
              </Badge>
            </div>
            <ScrollArea className="max-h-64">
              <div className="space-y-2">
                {generations.slice(0, 5).map((gen) => (
                  <div
                    key={gen.id}
                    className="bg-muted/30 flex items-center justify-between rounded-lg p-3 text-sm"
                  >
                    <div className="flex min-w-0 items-center gap-3">
                      <div
                        className={cn(
                          'h-2 w-2 flex-shrink-0 rounded-full',
                          gen.status === 'completed' && 'bg-green-500',
                          gen.status === 'running' && 'animate-pulse bg-blue-500',
                          gen.status === 'pending' && 'bg-yellow-500',
                          gen.status === 'failed' && 'bg-red-500'
                        )}
                      />
                      <div className="min-w-0">
                        <p className="truncate font-medium">
                          {gen.provider} / {gen.model}
                        </p>
                        <p className="text-muted-foreground truncate text-xs">
                          {new Date(gen.created_at).toLocaleString()}
                        </p>
                      </div>
                    </div>
                    <div className="flex items-center gap-2">
                      <Badge
                        variant={
                          gen.status === 'completed'
                            ? 'default'
                            : gen.status === 'failed'
                              ? 'destructive'
                              : 'secondary'
                        }
                      >
                        {gen.status}
                      </Badge>
                      <Button variant="ghost" size="icon" className="h-7 w-7">
                        <ExternalLink className="h-3.5 w-3.5" />
                      </Button>
                    </div>
                  </div>
                ))}
              </div>
            </ScrollArea>
          </div>
        )}

        {/* Regenerate Dialog */}
        <Dialog open={isRegenerateOpen} onOpenChange={setIsRegenerateOpen}>
          <DialogContent className="max-w-lg">
            <DialogHeader>
              <DialogTitle>Regenerate Story</DialogTitle>
              <DialogDescription>
                Adjust parameters and generate a new version of the story
              </DialogDescription>
            </DialogHeader>
            <div className="space-y-4 py-4">
              <div className="space-y-2">
                <Label htmlFor="regen-template">Template</Label>
                <SelectRoot
                  value={regenerateConfig.template_id}
                  onValueChange={(v) =>
                    setRegenerateConfig((prev) => ({ ...prev, template_id: v }))
                  }
                >
                  <SelectTrigger id="regen-template">
                    <SelectValue placeholder="Select template" />
                  </SelectTrigger>
                  <SelectContent>
                    {availableTemplates.map((t) => (
                      <SelectItem key={t.id} value={t.id}>
                        {t.name}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </SelectRoot>
              </div>
              <div className="space-y-2">
                <Label>Candidates</Label>
                <div className="rounded-border bg-muted p-3 text-sm">
                  <div className="flex items-center gap-2">
                    <input
                      type="checkbox"
                      id="use-same-candidates"
                      checked={
                        regenerateConfig.candidate_media_asset_ids.length ===
                        candidateMediaAssetIds.length
                      }
                      onChange={() =>
                        setRegenerateConfig((prev) => ({
                          ...prev,
                          candidate_media_asset_ids: candidateMediaAssetIds,
                        }))
                      }
                    />
                    <Label htmlFor="use-same-candidates" className="mb-0 cursor-pointer">
                      Use same candidates ({candidateMediaAssetIds.length})
                    </Label>
                  </div>
                </div>
              </div>
              <div className="space-y-2">
                <Label htmlFor="regen-provider">Provider</Label>
                <SelectRoot
                  value={regenerateConfig.provider || ''}
                  onValueChange={(v) =>
                    setRegenerateConfig((prev) => ({ ...prev, provider: v || undefined }))
                  }
                >
                  <SelectTrigger id="regen-provider">
                    <SelectValue placeholder="Auto-select" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="">Auto-select</SelectItem>
                    <SelectItem value="openai">OpenAI</SelectItem>
                    <SelectItem value="anthropic">Anthropic</SelectItem>
                    <SelectItem value="google">Google</SelectItem>
                  </SelectContent>
                </SelectRoot>
              </div>
              <div className="space-y-2">
                <Label htmlFor="regen-model">Model</Label>
                <SelectRoot
                  value={regenerateConfig.model || ''}
                  onValueChange={(v) =>
                    setRegenerateConfig((prev) => ({ ...prev, model: v || undefined }))
                  }
                >
                  <SelectTrigger id="regen-model">
                    <SelectValue placeholder="Default" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="">Default</SelectItem>
                    <SelectItem value="gpt-4o">GPT-4o</SelectItem>
                    <SelectItem value="gpt-4o-mini">GPT-4o Mini</SelectItem>
                    <SelectItem value="claude-3-5-sonnet">Claude 3.5 Sonnet</SelectItem>
                    <SelectItem value="claude-3-haiku">Claude 3 Haiku</SelectItem>
                    <SelectItem value="gemini-1.5-pro">Gemini 1.5 Pro</SelectItem>
                  </SelectContent>
                </SelectRoot>
              </div>
              <div className="space-y-2">
                <Label htmlFor="regen-instructions">Custom Instructions</Label>
                <Textarea
                  id="regen-instructions"
                  value={regenerateConfig.custom_instructions || ''}
                  onChange={(e) =>
                    setRegenerateConfig((prev) => ({
                      ...prev,
                      custom_instructions: e.target.value,
                    }))
                  }
                  placeholder="Additional guidance for regeneration..."
                  rows={3}
                  className="resize-none"
                />
              </div>
            </div>
            <DialogFooter>
              <Button variant="outline" onClick={() => setIsRegenerateOpen(false)}>
                Cancel
              </Button>
              <Button onClick={handleRegenerateSubmit} disabled={regenerateMutation.isPending}>
                {regenerateMutation.isPending && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
                Regenerate
              </Button>
            </DialogFooter>
          </DialogContent>
        </Dialog>

        {/* Error Details Dialog */}
        <Dialog open={showErrorDetails} onOpenChange={setShowErrorDetails}>
          <DialogContent className="max-w-2xl">
            <DialogHeader>
              <DialogTitle>Error Details</DialogTitle>
            </DialogHeader>
            <div className="bg-muted max-h-96 overflow-auto whitespace-pre-wrap rounded-lg p-4 font-mono text-sm text-red-700">
              {errorDetails ||
                generationError ||
                generateMutation.error?.message ||
                regenerateMutation.error?.message}
            </div>
            <DialogFooter>
              <Button onClick={() => setShowErrorDetails(false)}>Close</Button>
              <Button variant="outline" onClick={() => navigator.clipboard.writeText(errorDetails)}>
                <Copy className="mr-2 h-4 w-4" />
                Copy
              </Button>
            </DialogFooter>
          </DialogContent>
        </Dialog>
      </CardContent>
    </Card>
  );
}
