'use client';

import Link from 'next/link';
import { useState } from 'react';
import {
  Plus,
  BookOpen,
  FolderKanban,
  LayoutDashboard,
  Sparkles,
  Filter,
  Loader2,
} from '@/components/ui/icons';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { Input } from '@/components/ui/input';
import { Badge } from '@/components/ui/badge';
import { useStories, Story, StoryListParams } from '@/hooks/useStory';
import { StoryShell } from '@/components/studio/StoryShell';

const statusOptions = [
  { value: 'draft', label: 'Draft' },
  { value: 'generating', label: 'Generating' },
  { value: 'review', label: 'Review' },
  { value: 'approved', label: 'Approved' },
  { value: 'archived', label: 'Archived' },
] as const;

const contentProfileOptions = [
  { value: 'screenplay', label: 'Screenplay' },
  { value: 'novel', label: 'Novel' },
  { value: 'short_story', label: 'Short Story' },
  { value: 'series', label: 'Series' },
] as const;

function StatusBadge({ status }: { status: string }) {
  const colors: Record<string, string> = {
    draft: 'bg-gray-100 text-gray-800 dark:bg-gray-800 dark:text-gray-200',
    generating: 'bg-blue-100 text-blue-800 dark:bg-blue-900/30 dark:text-blue-400',
    review: 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900/30 dark:text-yellow-400',
    approved: 'bg-green-100 text-green-800 dark:bg-green-900/30 dark:text-green-400',
    archived: 'bg-gray-100 text-gray-600 dark:bg-gray-800 dark:text-gray-400',
  };
  return (
    <Badge variant="secondary" className={colors[status]}>
      {status}
    </Badge>
  );
}

function ContentProfileBadge({ profile }: { profile: string }) {
  const colors: Record<string, string> = {
    screenplay: 'bg-blue-100 text-blue-800 dark:bg-blue-900/30 dark:text-blue-400',
    novel: 'bg-purple-100 text-purple-800 dark:bg-purple-900/30 dark:text-purple-400',
    short_story: 'bg-green-100 text-green-800 dark:bg-green-900/30 dark:text-green-400',
    series: 'bg-orange-100 text-orange-800 dark:bg-orange-900/30 dark:text-orange-400',
  };
  return (
    <Badge variant="secondary" className={colors[profile]}>
      {profile}
    </Badge>
  );
}

export default function StudioPage() {
  const [params, setParams] = useState<StoryListParams>({
    page: 1,
    page_size: 10,
  });
  const [isFilterOpen, setIsFilterOpen] = useState(false);

  const { data, isLoading, error, refetch } = useStories(params);

  const handleFilterChange = (key: keyof StoryListParams, value: string | undefined) => {
    setParams((prev) => ({ ...prev, [key]: value, page: 1 }));
  };

  const handlePageChange = (page: number) => {
    setParams((prev) => ({ ...prev, page }));
  };

  return (
    <StoryShell
      title="AI Story Studio"
      subtitle="Create, structure, and refine stories with AI assistance"
      actions={
        <Button asChild>
          <Link href="/studio/stories/new">
            <Plus className="mr-2 h-4 w-4" />
            New Story
          </Link>
        </Button>
      }
    >
      {/* Quick Actions */}
      <div className="mb-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Card className="cursor-pointer transition-shadow hover:shadow-md">
          <CardHeader>
            <div className="flex h-12 w-12 items-center justify-center rounded-lg bg-brand-100">
              <Sparkles className="h-6 w-6 text-brand-600" />
            </div>
            <CardTitle className="text-body-lg">Generate Story</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-body-sm text-text-secondary">
              Start with AI-generated outline, beats, and characters
            </p>
            <Button variant="outline" className="mt-3 w-full" asChild>
              <Link href="/studio/stories/new?mode=generate">Start Generation</Link>
            </Button>
          </CardContent>
        </Card>

        <Card className="cursor-pointer transition-shadow hover:shadow-md">
          <CardHeader>
            <div className="flex h-12 w-12 items-center justify-center rounded-lg bg-green-100">
              <BookOpen className="h-6 w-6 text-green-600" />
            </div>
            <CardTitle className="text-body-lg">Browse Templates</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-body-sm text-text-secondary">
              Choose from pre-built story structures and frameworks
            </p>
            <Button variant="outline" className="mt-3 w-full" asChild>
              <Link href="/studio/library/templates">View Templates</Link>
            </Button>
          </CardContent>
        </Card>

        <Card className="cursor-pointer transition-shadow hover:shadow-md">
          <CardHeader>
            <div className="flex h-12 w-12 items-center justify-center rounded-lg bg-purple-100">
              <FolderKanban className="h-6 w-6 text-purple-600" />
            </div>
            <CardTitle className="text-body-lg">Character Library</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-body-sm text-text-secondary">
              Manage reusable characters across your stories
            </p>
            <Button variant="outline" className="mt-3 w-full" asChild>
              <Link href="/studio/library/chars">Browse Characters</Link>
            </Button>
          </CardContent>
        </Card>

        <Card className="cursor-pointer transition-shadow hover:shadow-md">
          <CardHeader>
            <div className="flex h-12 w-12 items-center justify-center rounded-lg bg-orange-100">
              <LayoutDashboard className="h-6 w-6 text-orange-600" />
            </div>
            <CardTitle className="text-body-lg">My Stories</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-body-sm text-text-secondary">
              View and continue working on your existing stories
            </p>
            <Button variant="outline" className="mt-3 w-full" asChild>
              <Link href="/studio/stories">View All Stories</Link>
            </Button>
          </CardContent>
        </Card>
      </div>

      {/* Stories List */}
      <div className="space-y-4">
        {/* Filters */}
        <div className="flex flex-wrap items-center justify-between gap-4">
          <h2 className="text-heading-md font-semibold text-text-primary">
            Stories
            {data && (
              <span className="text-muted-foreground ml-2 text-sm font-normal">
                ({data.total} total)
              </span>
            )}
          </h2>

          <div className="flex flex-wrap items-center gap-3">
            {/* Filters */}
            <Select
              value={params.status || ''}
              onValueChange={(value) => handleFilterChange('status', value || undefined)}
            >
              <SelectTrigger className="w-[160px]">
                <SelectValue placeholder="All Statuses" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="">All Statuses</SelectItem>
                {statusOptions.map((opt) => (
                  <SelectItem key={opt.value} value={opt.value}>
                    {opt.label}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>

            <Select
              value={params.content_profile || ''}
              onValueChange={(value) => handleFilterChange('content_profile', value || undefined)}
            >
              <SelectTrigger className="w-[160px]">
                <SelectValue placeholder="All Types" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="">All Types</SelectItem>
                {contentProfileOptions.map((opt) => (
                  <SelectItem key={opt.value} value={opt.value}>
                    {opt.label}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
        </div>

        {/* Stories Grid */}
        {isLoading ? (
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {Array.from({ length: 6 }).map((_, i) => (
              <Card key={i} className="animate-pulse">
                <CardContent className="h-40 space-y-4">
                  <div className="bg-muted h-4 w-3/4 rounded" />
                  <div className="bg-muted h-4 w-1/2 rounded" />
                  <div className="bg-muted h-4 w-1/4 rounded" />
                </CardContent>
              </Card>
            ))}
          </div>
        ) : error ? (
          <Card>
            <CardContent className="py-12 text-center text-red-500">
              <p>Failed to load stories. Please try again.</p>
              <Button variant="outline" className="mt-4" onClick={() => refetch()}>
                Retry
              </Button>
            </CardContent>
          </Card>
        ) : !data?.items.length ? (
          <Card>
            <CardContent className="py-12 text-center">
              <p className="text-body-md text-text-secondary">No stories found</p>
              <p className="mt-1 text-body-sm text-text-muted">
                {params.status || params.content_profile
                  ? 'Try adjusting your filters'
                  : 'Create your first story to get started'}
              </p>
              {!params.status && !params.content_profile && (
                <Button className="mt-4" asChild>
                  <Link href="/studio/stories/new">Create Story</Link>
                </Button>
              )}
            </CardContent>
          </Card>
        ) : (
          <>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
              {data.items.map((story: Story) => (
                <Card key={story.id} className="transition-shadow hover:shadow-md">
                  <CardContent className="space-y-4">
                    <div className="flex items-start justify-between">
                      <div className="min-w-0 flex-1">
                        <Link href={`/studio/stories/${story.id}`} className="block">
                          <h3 className="truncate text-lg font-semibold text-text-primary">
                            {story.title}
                          </h3>
                        </Link>
                        {story.logline && (
                          <p className="mt-1 line-clamp-2 text-sm text-text-secondary">
                            {story.logline}
                          </p>
                        )}
                      </div>
                      <StatusBadge status={story.status} />
                    </div>

                    <div className="flex flex-wrap items-center gap-2">
                      <ContentProfileBadge profile={story.content_profile} />
                      <Badge variant="outline" className="text-xs">
                        v{story.version}
                      </Badge>
                      {story.media_asset_ids.length > 0 && (
                        <Badge variant="outline" className="text-xs">
                          {story.media_asset_ids.length} asset
                          {story.media_asset_ids.length !== 1 ? 's' : ''}
                        </Badge>
                      )}
                    </div>

                    <div className="flex items-center justify-between text-xs text-text-muted">
                      <time dateTime={story.updated_at}>
                        {new Date(story.updated_at).toLocaleDateString()}
                      </time>
                      <Link
                        href={`/studio/stories/${story.id}`}
                        className="text-brand-600 hover:underline"
                      >
                        Open
                      </Link>
                    </div>
                  </CardContent>
                </Card>
              ))}
            </div>

            {/* Pagination */}
            {data && data.total_pages > 1 && (
              <div className="flex items-center justify-center gap-2">
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => handlePageChange((params.page || 1) - 1)}
                  disabled={!data.has_prev}
                >
                  Previous
                </Button>
                <span className="text-sm text-text-secondary">
                  Page {params.page || 1} of {data.total_pages}
                </span>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => handlePageChange((params.page || 1) + 1)}
                  disabled={!data.has_next}
                >
                  Next
                </Button>
              </div>
            )}
          </>
        )}
      </div>
    </StoryShell>
  );
}
