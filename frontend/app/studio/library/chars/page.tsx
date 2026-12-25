'use client';

import { useAuth } from '@/hooks/use-auth';
import { Plus, Sparkles } from '@/components/ui/icons';
import { Button } from '@/components/ui/button';
import { Card, CardContent } from '@/components/ui/card';
import Link from 'next/link';
import { CharacterPanel } from '@/components/studio/CharacterPanel';

export default function CharacterLibraryPage() {
  const { user } = useAuth();
  const workspaceId = user?.workspace_id;

  return (
    <div className="mx-auto max-w-7xl space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-heading-lg font-bold text-text-primary">Character Library</h1>
          <p className="text-body-md text-text-secondary">
            Manage your reusable character profiles
          </p>
        </div>
      </div>

      {/* Character Panel */}
      <Card>
        <CardContent className="p-0">
          {workspaceId ? (
            <CharacterPanel workspaceId={workspaceId} defaultTab="library" />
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
