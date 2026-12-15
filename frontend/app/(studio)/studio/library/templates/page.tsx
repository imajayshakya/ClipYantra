'use client';

import { useState } from 'react';
import { Plus, Search, Sparkles, Loader2 } from '@/components/ui/icons';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { Badge } from '@/components/ui/badge';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { useTemplates, StoryTemplate, TemplateListParams } from '@/hooks/useTemplates';
import { TemplatePicker } from '@/components/studio/TemplatePicker';
import { StoryShell } from '@/components/studio/StoryShell';

const categoryOptions = [
  { value: 'screenplay', label: 'Screenplay' },
  { value: 'novel', label: 'Novel' },
  { value: 'short_story', label: 'Short Story' },
  { value: 'series', label: 'Series' },
  { value: 'documentary', label: 'Documentary' },
  { value: 'marketing', label: 'Marketing' },
  { value: 'educational', label: 'Educational' },
  { value: 'custom', label: 'Custom' },
] as const;

export default function TemplateLibraryPage() {
  const [params, setParams] = useState<TemplateListParams>({
    page: 1,
    page_size: 12,
    is_system: undefined,
  });
  const [searchQuery, setSearchQuery] = useState('');
  const [activeTab, setActiveTab] = useState<'system' | 'workspace' | 'public'>('system');

  const { data: templatesData, isLoading, error, refetch } = useTemplates(params);

  const handleTabChange = (tab: 'system' | 'workspace' | 'public') => {
    setActiveTab(tab);
    setParams((prev) => ({
      ...prev,
      page: 1,
      is_system: tab === 'system' ? true : undefined,
      is_public: tab === 'public' ? true : undefined,
    }));
  };

  const handleSearchChange = (value: string) => {
    setSearchQuery(value);
    // Note: backend doesn't have search yet, would need to add
  };

  const handleCategoryChange = (category: string | undefined) => {
    setParams((prev) => ({ ...prev, page: 1, category }));
  };

  return (
    <StoryShell
      title="Template Library"
      subtitle="Browse and select story structure templates"
      actions={
        <Button variant="outline" disabled>
          <Plus className="mr-2 h-4 w-4" />
          Create Template
        </Button>
      }
    >
      {/* Tabs */}
      <Tabs
        value={activeTab}
        onValueChange={(value) => handleTabChange(value as 'system' | 'workspace' | 'public')}
        className="mb-6 w-full"
      >
        <TabsList className="grid w-full grid-cols-3">
          <TabsTrigger value="system">
            <Sparkles className="mr-2 h-4 w-4" />
            System Templates
          </TabsTrigger>
          <TabsTrigger value="public">
            <span className="flex items-center gap-2">
              <span className="h-4 w-4 rounded-full bg-green-500" />
              Public Templates
            </span>
          </TabsTrigger>
          <TabsTrigger value="workspace">
            <span className="flex items-center gap-2">
              <span className="h-4 w-4 rounded-full bg-blue-500" />
              Workspace Templates
            </span>
          </TabsTrigger>
        </TabsList>
      </Tabs>

      {/* Search & Filter */}
      <Card className="mb-6">
        <CardContent className="p-4">
          <div className="flex flex-col gap-4 sm:flex-row">
            <div className="relative flex-1">
              <Search className="text-muted-foreground absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2" />
              <Input
                placeholder="Search templates..."
                value={searchQuery}
                onChange={(e) => handleSearchChange(e.target.value)}
                className="pl-10"
                disabled={!templatesData?.items.length}
              />
            </div>
            <Select
              value={params.category || ''}
              onValueChange={handleCategoryChange}
              disabled={!templatesData?.items.length}
            >
              <SelectTrigger className="w-full sm:w-48">
                <SelectValue placeholder="All Categories" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="">All Categories</SelectItem>
                {categoryOptions.map((opt) => (
                  <SelectItem key={opt.value} value={opt.value}>
                    {opt.label}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
        </CardContent>
      </Card>

      {/* Templates Grid */}
      <Card>
        <CardContent className="p-0">
          {isLoading ? (
            <div className="grid grid-cols-1 gap-4 p-4 sm:grid-cols-2 lg:grid-cols-3">
              {Array.from({ length: 6 }).map((_, i) => (
                <Card key={i} className="h-64 animate-pulse" />
              ))}
            </div>
          ) : error ? (
            <div className="py-12 text-center text-red-500">
              <p>Failed to load templates. Please try again.</p>
              <Button variant="outline" className="mt-4" onClick={() => refetch()}>
                Retry
              </Button>
            </div>
          ) : !templatesData?.items.length ? (
            <div className="py-12 text-center">
              <Sparkles className="text-muted-foreground mx-auto h-12 w-12" />
              <h3 className="text-foreground mt-4 text-lg font-medium">No templates found</h3>
              <p className="text-muted-foreground mt-1 text-sm">
                {searchQuery || params.category
                  ? 'Try adjusting your search or filter'
                  : 'No templates available in this category'}
              </p>
            </div>
          ) : (
            <TemplatePicker
              templates={templatesData!.items}
              showSystemBadge={activeTab === 'system'}
              emptyMessage="No templates available"
              onSelect={() => {}}
            />
          )}

          {/* Pagination */}
          {templatesData && templatesData.total_pages > 1 && (
            <div className="flex items-center justify-center gap-2 border-t border-border p-4">
              <Button
                variant="outline"
                size="sm"
                onClick={() => setParams((prev) => ({ ...prev, page: (prev.page || 1) - 1 }))}
                disabled={!templatesData.has_prev}
              >
                Previous
              </Button>
              <span className="text-muted-foreground text-sm">
                Page {params.page || 1} of {templatesData.total_pages}
              </span>
              <Button
                variant="outline"
                size="sm"
                onClick={() => setParams((prev) => ({ ...prev, page: (prev.page || 1) + 1 }))}
                disabled={!templatesData.has_next}
              >
                Next
              </Button>
            </div>
          )}
        </CardContent>
      </Card>
    </StoryShell>
  );
}
