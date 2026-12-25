'use client';

import React from 'react';
import { RefreshCw } from 'lucide-react';
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Select } from '@/components/ui/select';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table';
import {
  useRecommendations,
  useGenerateRecommendations,
  AnalyticsRecommendation,
  AnalyticsCategory,
} from '@/hooks/useAnalytics';

const CATEGORY_OPTIONS: Array<{ value: AnalyticsCategory; label: string }> = [
  { value: 'category', label: 'Category' },
  { value: 'hook_style', label: 'Hook Style' },
  { value: 'duration_bucket', label: 'Duration Bucket' },
  { value: 'format', label: 'Format' },
  { value: 'provider', label: 'Provider' },
  { value: 'schedule_slot', label: 'Schedule Slot' },
  { value: 'platform', label: 'Platform' },
];

export function AnalyticsRecommendations() {
  const { data, isLoading, error } = useRecommendations({ page_size: 50 });
  const generateRecommendations = useGenerateRecommendations();

  const [category, setCategory] = React.useState<AnalyticsCategory>('category');
  const [openGenerate, setOpenGenerate] = React.useState(false);
  const [generateError, setGenerateError] = React.useState<string | null>(null);

  const recommendations: AnalyticsRecommendation[] = data?.items ?? [];

  const handleGenerate = async (e: React.FormEvent) => {
    e.preventDefault();
    setGenerateError(null);
    try {
      await generateRecommendations.mutateAsync({
        category,
      });
    } catch {
      setGenerateError('Failed to generate recommendations');
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-semibold text-surface-900 dark:text-surface-100">
            Historical Recommendations
          </h1>
          <p className="mt-1 text-sm text-surface-500 dark:text-surface-400">
            Data-driven recommendations based on historical analytics snapshots.
          </p>
        </div>
        <Button onClick={() => setOpenGenerate(true)} variant="primary">
          <svg className="mr-2 h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M13 10V3L4 14h7v7l9-11h-7z"
            />
          </svg>
          Generate Recommendations
        </Button>
      </div>

      {error && (
        <Card variant="outlined" className="rounded-lg border border-red-200 p-4">
          <CardHeader>
            <CardTitle>Load Failed</CardTitle>
          </CardHeader>
          <CardContent>
            {error instanceof Error ? error.message : 'Failed to load recommendations'}
          </CardContent>
        </Card>
      )}

      {/* Generate Recommendations Card */}
      {openGenerate && (
        <Card className="rounded-xl border border-surface-200 dark:border-surface-700">
          <CardHeader>
            <CardTitle>Generate Recommendations</CardTitle>
            <CardDescription>
              Generate probabilistic recommendations for a specific category.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleGenerate} className="space-y-4">
              {generateError && (
                <div className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-800">
                  {generateError}
                </div>
              )}
              <div>
                <Label htmlFor="generate-category">Category</Label>
                <Select
                  id="generate-category"
                  value={category}
                  onValueChange={(value) => setCategory(value as AnalyticsCategory)}
                  options={CATEGORY_OPTIONS}
                />
              </div>
              <p className="text-xs text-surface-500 dark:text-surface-400">
                Recommendations are generated from historical snapshot data. Confidence scores
                indicate signal strength (0–1), not outcome probability.
              </p>
              <CardFooter className="flex justify-end gap-2 border-t pt-4">
                <Button
                  type="button"
                  variant="outline"
                  onClick={() => {
                    setOpenGenerate(false);
                    setGenerateError(null);
                  }}
                  disabled={generateRecommendations.isPending}
                >
                  Cancel
                </Button>
                <Button type="submit" disabled={generateRecommendations.isPending}>
                  {generateRecommendations.isPending ? 'Generating...' : 'Generate'}
                </Button>
              </CardFooter>
            </form>
          </CardContent>
        </Card>
      )}

      {/* Recommendations List */}
      <Card className="rounded-xl border border-surface-200 dark:border-surface-700">
        <CardHeader>
          <CardTitle>Recommendations</CardTitle>
          <CardDescription>{recommendations.length} recommendation(s) available.</CardDescription>
        </CardHeader>
        <CardContent>
          {isLoading ? (
            <div className="flex h-64 items-center justify-center">
              <div className="h-8 w-32 animate-pulse rounded-lg bg-surface-200 dark:bg-surface-700" />
            </div>
          ) : recommendations.length === 0 ? (
            <div className="flex flex-col items-center justify-center py-8 text-center text-surface-500 dark:text-surface-400">
              <svg
                className="mb-2 h-6 w-6 opacity-50"
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M13 10V3L4 14h7v7l9-11h-7z"
                />
              </svg>
              <p>No recommendations generated yet.</p>
              <p className="mt-2 text-xs text-surface-400 dark:text-surface-500">
                Use "Generate Recommendations" to create probabilistic signals.
              </p>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Category</TableHead>
                    <TableHead>Hook Style</TableHead>
                    <TableHead>Duration</TableHead>
                    <TableHead>Format</TableHead>
                    <TableHead>Provider</TableHead>
                    <TableHead className="text-right">Avg Views</TableHead>
                    <TableHead className="text-right">Confidence</TableHead>
                    <TableHead className="text-right">Sample Count</TableHead>
                    <TableHead className="text-right">Generated At</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {recommendations.map((rec) => (
                    <TableRow key={rec.id}>
                      <TableCell>
                        <Badge variant="secondary">{rec.category}</Badge>
                      </TableCell>
                      <TableCell>{rec.hook_style ?? '-'}</TableCell>
                      <TableCell>{rec.duration_bucket ?? '-'}</TableCell>
                      <TableCell>{rec.format ?? '-'}</TableCell>
                      <TableCell>{rec.provider ?? '-'}</TableCell>
                      <TableCell className="text-right font-mono text-sm">
                        {rec.avg_views?.toFixed(1) ?? '-'}
                      </TableCell>
                      <TableCell className="text-right">
                        <Badge
                          variant={
                            rec.confidence_score >= 0.7
                              ? 'success'
                              : rec.confidence_score >= 0.4
                                ? 'warning'
                                : 'outline'
                          }
                        >
                          {(rec.confidence_score * 100).toFixed(0)}%
                        </Badge>
                      </TableCell>
                      <TableCell className="text-right text-sm">{rec.sample_count}</TableCell>
                      <TableCell className="text-right text-xs text-surface-500 dark:text-surface-400">
                        {new Date(rec.generated_at).toLocaleString()}
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </div>
          )}
        </CardContent>
        <CardFooter className="border-t border-surface-200 dark:border-surface-700">
          <p className="text-xs text-surface-500 dark:text-surface-400">
            <strong>Disclaimer:</strong> Recommendations are probabilistic signals derived from
            historical data, not guaranteed predictions. Always validate against current context
            before acting.
          </p>
        </CardFooter>
      </Card>
    </div>
  );
}

export default AnalyticsRecommendations;
