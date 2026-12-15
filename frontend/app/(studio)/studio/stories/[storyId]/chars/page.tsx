'use client';

import { useParams } from 'next/navigation';
import { ArrowLeft, Plus, Sparkles } from '@/components/ui/icons';
import { Button } from '@/components/ui/button';
import { Card, CardContent } from '@/components/ui/card';
import Link from 'next/link';
import { useAuth } from '@/hooks/use-auth';
import { CharacterPanel } from '@/components/studio/CharacterPanel';

export default function StoryCharactersPage() {
  const params = useParams();
  const { user } = useAuth();
  const storyId = params.storyId as string;
  const workspaceId = user?.workspace_id;

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-4">
          <Button variant="ghost" size="icon" asChild>
            <Link href={`/studio/stories/${storyId}`}>
              <ArrowLeft className="h-5 w-5" />
            </Link>
          </Button>
          <div>
            <h1 className="text-heading-lg font-bold text-text-primary">Character Management</h1>
            <p className="text-body-md text-text-secondary">
              Manage story characters and your workspace library
            </p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="outline" asChild>
            <Link href={`/studio/stories/${storyId}/generate?type=characters`}>
              <Sparkles className="mr-2 h-4 w-4" />
              Generate Characters
            </Link>
          </Button>
        </div>
      </div>

      {/* Character Panel */}
      <Card>
        <CardContent className="p-0">
          {workspaceId ? (
            <CharacterPanel workspaceId={workspaceId} storyId={storyId} defaultTab="story" />
          ) : (
            <div className="p-12 text-center">
              <p className="text-text-secondary">Please select a workspace to manage characters</p>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
