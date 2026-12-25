'use client';

import { useState } from 'react';
import { useRouter, useSearchParams } from 'next/navigation';
import { ArrowLeft, Sparkles, BookOpen, Loader2 } from '@/components/ui/icons';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Textarea } from '@/components/ui/textarea';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import Link from 'next/link';
import { getUser } from '@/store/user-store';
import { useTemplates, StoryTemplate } from '@/hooks/useTemplates';
import { useCreateStory, CreateStoryRequest } from '@/hooks/useStory';
import { TemplatePicker } from '@/components/studio/TemplatePicker';
import { StoryShell } from '@/components/studio/StoryShell';

const contentProfileOptions = [
  { value: 'screenplay', label: 'Screenplay' },
  { value: 'novel', label: 'Novel' },
  { value: 'short_story', label: 'Short Story' },
  { value: 'series', label: 'Series' },
] as const;

export default function NewStoryPage() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const initialMode = searchParams.get('mode') || 'manual';

  const [formData, setFormData] = useState<Partial<CreateStoryRequest>>({
    title: '',
    description: '',
    content_profile: 'screenplay',
    media_asset_ids: [],
    generation_config: {},
  });
  const [selectedTemplateId, setSelectedTemplateId] = useState<string | undefined>();
  const [generationMode, setGenerationMode] = useState<'manual' | 'generate'>(
    initialMode as 'manual' | 'generate'
  );
  const [isSubmitting, setIsSubmitting] = useState(false);

  const { data: templatesData, isLoading: templatesLoading } = useTemplates();
  const templates = templatesData?.items || [];

  const createStoryMutation = useCreateStory();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();

    if (!formData.title?.trim()) return;
    if (!selectedTemplateId) {
      alert('Please select a template');
      return;
    }

    setIsSubmitting(true);
    try {
      const user = getUser();
      if (!user?.workspace_id) {
        alert('No workspace found. Please select a workspace first.');
        return;
      }

      const story = await createStoryMutation.mutateAsync({
        workspace_id: user.workspace_id,
        template_id: selectedTemplateId,
        title: formData.title!,
        description: formData.description,
        content_profile: formData.content_profile as CreateStoryRequest['content_profile'],
        media_asset_ids: formData.media_asset_ids || [],
        generation_config: formData.generation_config || {},
      });

      router.push(`/studio/stories/${story.id}`);
    } catch (error) {
      console.error('Failed to create story:', error);
      alert('Failed to create story. Please try again.');
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleTemplateSelect = (templateId: string) => {
    setSelectedTemplateId(templateId);
    // Also set content_profile based on template category
    const template = templates.find((t) => t.id === templateId);
    if (template?.category) {
      setFormData((prev) => ({
        ...prev,
        content_profile: template.category as CreateStoryRequest['content_profile'],
      }));
    }
  };

  return (
    <StoryShell
      title="New Story"
      subtitle="Create a new story from a template or start from scratch"
      showBack
      onBack={() => router.push('/studio')}
    >
      <form onSubmit={handleSubmit} className="mx-auto max-w-4xl space-y-6">
        {/* Step 1: Template Selection */}
        <Card>
          <CardHeader>
            <CardTitle className="text-body-lg">Step 1: Choose a Template</CardTitle>
            <CardDescription>
              Select a story structure framework. System templates are available to all workspaces.
            </CardDescription>
          </CardHeader>
          <CardContent>
            {templatesLoading ? (
              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
                {Array.from({ length: 6 }).map((_, i) => (
                  <Card key={i} className="h-48 animate-pulse" />
                ))}
              </div>
            ) : (
              <TemplatePicker
                templates={templates}
                selectedTemplateId={selectedTemplateId}
                onSelect={handleTemplateSelect}
                showSystemBadge
                emptyMessage="No templates available"
              />
            )}

            {selectedTemplateId && (
              <div className="mt-4 rounded-lg border border-green-200 bg-green-50 p-3 dark:border-green-800 dark:bg-green-900/20">
                <p className="text-sm text-green-800 dark:text-green-300">
                  Template selected. Click another template to change, or proceed to story details.
                </p>
              </div>
            )}
          </CardContent>
        </Card>

        {/* Step 2: Story Details */}
        <Card>
          <CardHeader>
            <CardTitle className="text-body-lg">Step 2: Story Details</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div>
              <label htmlFor="title" className="mb-1 block text-sm font-medium text-text-primary">
                Title *
              </label>
              <Input
                id="title"
                placeholder="Enter story title"
                value={formData.title || ''}
                onChange={(e) => setFormData({ ...formData, title: e.target.value })}
                required
                className="mt-1"
                disabled={isSubmitting}
              />
            </div>

            <div>
              <label
                htmlFor="description"
                className="mb-1 block text-sm font-medium text-text-primary"
              >
                Description
              </label>
              <Textarea
                id="description"
                placeholder="Brief description of your story concept"
                value={formData.description || ''}
                onChange={(e) => setFormData({ ...formData, description: e.target.value })}
                rows={3}
                className="mt-1"
                disabled={isSubmitting}
              />
            </div>

            <div>
              <label
                htmlFor="content_profile"
                className="mb-1 block text-sm font-medium text-text-primary"
              >
                Content Profile *
              </label>
              <Select
                value={formData.content_profile || 'screenplay'}
                onValueChange={(value) =>
                  setFormData({
                    ...formData,
                    content_profile: value as CreateStoryRequest['content_profile'],
                  })
                }
                disabled={isSubmitting}
              >
                <SelectTrigger id="content_profile" className="mt-1">
                  <SelectValue placeholder="Select content type" />
                </SelectTrigger>
                <SelectContent>
                  {contentProfileOptions.map((opt) => (
                    <SelectItem key={opt.value} value={opt.value}>
                      {opt.label}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>

            <div>
              <label
                htmlFor="media_assets"
                className="mb-1 block text-sm font-medium text-text-primary"
              >
                Media Assets (Optional)
              </label>
              <Input
                id="media_assets"
                placeholder="Media asset IDs (comma-separated) - will be validated for rights"
                value={formData.media_asset_ids?.join(', ') || ''}
                onChange={(e) =>
                  setFormData({
                    ...formData,
                    media_asset_ids: e.target.value
                      .split(',')
                      .map((s) => s.trim())
                      .filter(Boolean),
                  })
                }
                className="mt-1"
                disabled={isSubmitting}
              />
              <p className="text-muted-foreground mt-1 text-xs">
                Media assets must have declared rights (OWNED, AUTHORIZED, or PUBLIC_DOMAIN)
              </p>
            </div>
          </CardContent>
        </Card>

        {/* Step 3: Generation Mode */}
        <Card>
          <CardHeader>
            <CardTitle className="text-body-lg">Step 3: Creation Mode</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid gap-4 sm:grid-cols-2">
              <Button
                type="button"
                variant={generationMode === 'manual' ? 'primary' : 'outline'}
                className="h-auto p-6 text-left"
                onClick={() => setGenerationMode('manual')}
                disabled={isSubmitting}
              >
                <div className="flex items-start gap-3">
                  <div className="flex h-10 w-10 flex-shrink-0 items-center justify-center rounded-lg bg-blue-100 dark:bg-blue-900/30">
                    <BookOpen className="h-5 w-5 text-blue-600 dark:text-blue-400" />
                  </div>
                  <div>
                    <p className="text-body-md font-medium">Manual Creation</p>
                    <p className="mt-1 text-body-sm text-text-secondary">
                      Build your story structure beat by beat with full control
                    </p>
                  </div>
                </div>
              </Button>

              <Button
                type="button"
                variant={generationMode === 'generate' ? 'primary' : 'outline'}
                className="h-auto p-6 text-left"
                onClick={() => setGenerationMode('generate')}
                disabled={isSubmitting}
              >
                <div className="flex items-start gap-3">
                  <div className="flex h-10 w-10 flex-shrink-0 items-center justify-center rounded-lg bg-purple-100 dark:bg-purple-900/30">
                    <Sparkles className="h-5 w-5 text-purple-600 dark:text-purple-400" />
                  </div>
                  <div>
                    <p className="text-body-md font-medium">AI Generation</p>
                    <p className="mt-1 text-body-sm text-text-secondary">
                      Generate outline, beats, and characters with AI assistance (STORY-002)
                    </p>
                  </div>
                </div>
              </Button>
            </div>

            {generationMode === 'generate' && (
              <div className="mt-4 rounded-lg border border-yellow-200 bg-yellow-50 p-3 dark:border-yellow-800 dark:bg-yellow-900/20">
                <p className="text-sm text-yellow-800 dark:text-yellow-300">
                  <strong>Note:</strong> AI generation will be available in STORY-002. For now, this
                  creates a draft story that you can manually edit in the editor.
                </p>
              </div>
            )}
          </CardContent>
        </Card>

        {/* Actions */}
        <div className="flex items-center justify-end gap-3">
          <Button variant="ghost" asChild>
            <Link href="/studio">Cancel</Link>
          </Button>
          <Button
            type="submit"
            disabled={
              !formData.title?.trim() ||
              !selectedTemplateId ||
              isSubmitting ||
              createStoryMutation.isPending
            }
          >
            {isSubmitting || createStoryMutation.isPending ? (
              <>
                <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                Creating...
              </>
            ) : generationMode === 'generate' ? (
              'Generate Story'
            ) : (
              'Create Story'
            )}
          </Button>
        </div>
      </form>
    </StoryShell>
  );
}
