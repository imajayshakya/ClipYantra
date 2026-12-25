'use client';

import { useParams } from 'next/navigation';
import { useState } from 'react';
import {
  ArrowLeft,
  BookOpen,
  Users,
  Zap,
  Settings,
  Download,
  Sparkles,
  Plus,
} from '@/components/ui/icons';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import Link from 'next/link';
import { GenerationPanel } from '@/components/studio/GenerationPanel';
import { StoryShell } from '@/components/studio/StoryShell';
import { ExportDialog } from '@/components/studio/ExportDialog';
import {
  useStoryDetail,
  useExportStory,
  useStoryBeats,
  useStoryCharacters,
} from '@/hooks/useStory';
import { useAuth } from '@/hooks/use-auth';
import { useTemplates } from '@/hooks/useTemplates';

export default function StoryDetailPage() {
  const params = useParams();
  const storyId = params.storyId as string;
  const [activeTab, setActiveTab] = useState('beats');
  const [exportDialogOpen, setExportDialogOpen] = useState(false);

  const { data: story } = useStoryDetail(storyId);
  const { data: beats } = useStoryBeats(storyId);
  const { data: characters } = useStoryCharacters(storyId);
  const exportStoryMutation = useExportStory();
  const { user } = useAuth();
  const workspaceId = user?.workspace_id;
  const { data: templates } = useTemplates({ workspace_id: workspaceId });

  const tabs = [
    { id: 'beats', label: 'Beats', href: `/studio/stories/${storyId}/beats` },
    { id: 'characters', label: 'Characters', href: `/studio/stories/${storyId}/chars` },
    { id: 'generate', label: 'Generate', href: `/studio/stories/${storyId}/generate` },
    { id: 'settings', label: 'Settings', href: `/studio/stories/${storyId}/settings` },
    { id: 'export', label: 'Export', href: `#` },
  ];

  const handleExport = async (
    format: string,
    includeCaptions: boolean,
    includeBroll: boolean,
    includeEffects: boolean
  ) => {
    try {
      const result = await exportStoryMutation.mutateAsync({ id: storyId, format });
      return result as any;
    } catch (error) {
      console.error('Export failed:', error);
      throw error;
    }
  };

  const totalDurationMinutes =
    beats?.reduce((sum, beat) => sum + (beat.estimated_duration_seconds || 0), 0) || 0;
  const candidatesCount = beats?.filter((b) => (b as any).candidate_id).length || 0;

  return (
    <StoryShell
      title={story?.title || 'Story Title'}
      subtitle={story?.logline || `Story ID: ${storyId}`}
      tabs={tabs}
      activeTab={activeTab}
      onTabChange={setActiveTab}
      showBack
      onBack={() => window.history.back()}
    >
      <Tabs defaultValue={activeTab} onValueChange={setActiveTab} className="w-full">
        <TabsList className="hidden">
          <span />
        </TabsList>

        <TabsContent value="beats" className="mt-4">
          <Card>
            <CardContent className="py-12 text-center">
              <BookOpen className="text-muted-foreground mx-auto h-12 w-12" />
              <h3 className="text-foreground mt-4 text-body-lg font-medium">No beats yet</h3>
              <p className="text-muted-foreground mt-1 text-body-sm">
                Add beats to structure your story
              </p>
              <Button className="mt-4" asChild>
                <Link href={`/studio/stories/${storyId}/beats?new=true`}>
                  <Plus className="mr-2 h-4 w-4" />
                  Add First Beat
                </Link>
              </Button>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="characters" className="mt-4">
          <Card>
            <CardContent className="py-12 text-center">
              <Users className="text-muted-foreground mx-auto h-12 w-12" />
              <h3 className="text-foreground mt-4 text-body-lg font-medium">No characters yet</h3>
              <p className="text-muted-foreground mt-1 text-body-sm">
                Create characters to populate your story
              </p>
              <Button className="mt-4" asChild>
                <Link href={`/studio/stories/${storyId}/chars?new=true`}>
                  <Plus className="mr-2 h-4 w-4" />
                  Add Character
                </Link>
              </Button>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="generate" className="mt-4">
          <GenerationPanel
            storyId={storyId}
            templateId={story?.template_id}
            candidateMediaAssetIds={story?.media_asset_ids || []}
            availableTemplates={
              templates?.items
                ?.filter((t) => t.is_system || t.is_public || t.workspace_id === workspaceId)
                .map((t) => ({ id: t.id, name: t.name })) || []
            }
            availableMediaAssets={[]}
            onGenerationComplete={(generationId) => {
              console.log('Generation complete:', generationId);
            }}
            onGenerationError={(error) => {
              console.error('Generation error:', error);
            }}
          />
        </TabsContent>

        <TabsContent value="settings" className="mt-4">
          <Card>
            <CardHeader>
              <CardTitle className="text-body-lg">Story Settings</CardTitle>
            </CardHeader>
            <CardContent>
              <p className="text-muted-foreground text-body-sm">Story settings coming soon</p>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="export" className="mt-4">
          <Card>
            <CardHeader>
              <CardTitle className="text-body-lg">Export Story</CardTitle>
              <CardDescription>
                Export your story as a Clip Studio specification for further editing
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                <dl className="grid grid-cols-2 gap-4 text-sm">
                  <dt className="text-muted-foreground">Story</dt>
                  <dd className="font-medium">{story?.title}</dd>
                  <dt className="text-muted-foreground">Beats</dt>
                  <dd className="font-medium">{beats?.length || 0}</dd>
                  <dt className="text-muted-foreground">Characters</dt>
                  <dd className="font-medium">{characters?.length || 0}</dd>
                  <dt className="text-muted-foreground">Candidates</dt>
                  <dd className="font-medium">{candidatesCount}</dd>
                  <dt className="text-muted-foreground">Est. Duration</dt>
                  <dd className="font-medium">
                    {Math.floor(totalDurationMinutes / 60)}h {totalDurationMinutes % 60}m
                  </dd>
                </dl>
                <Button
                  onClick={() => setExportDialogOpen(true)}
                  disabled={exportStoryMutation.isPending}
                  className="w-full"
                >
                  <Download className="mr-2 h-4 w-4" />
                  Open Export Dialog
                </Button>
              </div>
            </CardContent>
          </Card>

          <ExportDialog
            open={exportDialogOpen}
            onOpenChange={setExportDialogOpen}
            storyId={storyId}
            storyTitle={story?.title || 'Untitled Story'}
            beatsCount={beats?.length || 0}
            charactersCount={characters?.length || 0}
            candidatesCount={candidatesCount}
            totalDurationMinutes={Math.floor(totalDurationMinutes / 60)}
            onExport={handleExport}
          />
        </TabsContent>
      </Tabs>
    </StoryShell>
  );
}
