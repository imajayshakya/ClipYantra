'use client';

import { ReactNode } from 'react';
import Link from 'next/link';
import { clsx } from 'clsx';
import { PreviewAction } from '@/components/preview-action';
import {
  Plus,
  Video,
  Film,
  Clock,
  TrendingUp,
  Users,
  ExternalLink,
  FolderKanban,
} from '@/components/ui/icons';

const stats = [
  { name: 'Total Projects', value: '24', change: '+12%', icon: FolderKanban },
  { name: 'Clips Generated', value: '156', change: '+23%', icon: Film },
  { name: 'Hours Saved', value: '48h', change: '+31%', icon: Clock },
  { name: 'Total Views', value: '1.2M', change: '+45%', icon: TrendingUp },
];

const recentProjects = [
  {
    id: '1',
    name: 'Podcast Episode #42',
    status: 'completed',
    clips: 8,
    duration: '45:32',
    updated: '2 hours ago',
  },
  {
    id: '2',
    name: 'Webinar: AI in 2024',
    status: 'processing',
    clips: 0,
    duration: '1:23:15',
    updated: '5 hours ago',
  },
  {
    id: '3',
    name: 'Product Launch Video',
    status: 'draft',
    clips: 3,
    duration: '12:45',
    updated: '1 day ago',
  },
  {
    id: '4',
    name: 'Tutorial Series',
    status: 'completed',
    clips: 15,
    duration: '2:15:30',
    updated: '3 days ago',
  },
];

const quickActions = [
  {
    name: 'New Project',
    description: 'Upload a video to start',
    icon: Plus,
    href: '/dashboard/editor/new',
    primary: true,
  },
  {
    name: 'Browse Library',
    description: 'View all your projects',
    icon: FolderKanban,
    href: '/dashboard/library',
  },
  {
    name: 'Team Settings',
    description: 'Manage team members',
    icon: Users,
    href: '/dashboard/settings/team',
  },
  {
    name: 'API Docs',
    description: 'Integration guides',
    icon: ExternalLink,
    href: '/docs/api',
    external: true,
  },
];

export default function DashboardPage() {
  return (
    <div className="space-y-6">
      {/* Page header */}
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-display-sm font-bold text-text-primary">Dashboard</h1>
          <p className="mt-1 text-body-md text-text-secondary">
            Overview of your projects and clip generation activity
          </p>
        </div>
        <Link href="/dashboard/editor/new" className="btn-primary">
          <Plus className="h-4 w-4" aria-hidden="true" />
          <span>New Project</span>
        </Link>
      </div>

      {/* Stats grid */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {stats.map((stat) => (
          <article key={stat.name} className="card animate-fade-in p-6">
            <div className="flex items-start justify-between">
              <div>
                <p className="text-body-sm font-medium text-text-secondary">{stat.name}</p>
                <p className="mt-2 text-display-md font-bold text-text-primary">{stat.value}</p>
                <p className="mt-1 flex items-center gap-1 text-body-sm font-medium text-success">
                  <span className="h-1.5 w-1.5 rounded-full bg-success" aria-hidden="true" />
                  {stat.change} vs last month
                </p>
              </div>
              <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-brand-100 text-brand-600 dark:bg-brand-900 dark:text-brand-400">
                <stat.icon className="h-6 w-6" aria-hidden="true" />
              </div>
            </div>
          </article>
        ))}
      </div>

      {/* Quick actions */}
      <section aria-labelledby="quick-actions-heading">
        <h2 id="quick-actions-heading" className="sr-only">
          Quick actions
        </h2>
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {quickActions.map((action) => (
            <Link
              key={action.name}
              href={action.href}
              target={action.external ? '_blank' : undefined}
              rel={action.external ? 'noopener noreferrer' : undefined}
              className="card group p-6 transition-shadow duration-fast hover:shadow-lg"
            >
              <div
                className={clsx(
                  'mb-4 inline-flex h-12 w-12 items-center justify-center rounded-xl transition-transform duration-fast group-hover:scale-110',
                  action.primary
                    ? 'bg-brand-100 text-brand-600 dark:bg-brand-900 dark:text-brand-400'
                    : 'bg-surface-100 text-text-secondary dark:bg-surface-800'
                )}
              >
                <action.icon className="h-6 w-6" aria-hidden="true" />
              </div>
              <h3 className="mb-1 text-heading-sm font-semibold text-text-primary">
                {action.name}
              </h3>
              <p className="text-body-sm text-text-secondary">{action.description}</p>
              {action.external && (
                <ExternalLink
                  className="mt-2 inline-flex h-4 w-4 text-text-muted transition-colors group-hover:text-text-primary"
                  aria-hidden="true"
                />
              )}
            </Link>
          ))}
        </div>
      </section>

      {/* Recent projects */}
      <section aria-labelledby="recent-projects-heading">
        <div className="mb-4 flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <h2
            id="recent-projects-heading"
            className="text-heading-lg font-semibold text-text-primary"
          >
            Recent Projects
          </h2>
          <Link href="/dashboard/library" className="btn-ghost btn-sm">
            View all
          </Link>
        </div>

        <div className="card overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full" role="table">
              <thead>
                <tr className="border-border border-b bg-surface-50/50">
                  <th className="px-6 py-4 text-left text-body-sm font-medium text-text-secondary">
                    Project
                  </th>
                  <th className="px-6 py-4 text-left text-body-sm font-medium text-text-secondary">
                    Status
                  </th>
                  <th className="px-6 py-4 text-left text-body-sm font-medium text-text-secondary">
                    Clips
                  </th>
                  <th className="px-6 py-4 text-left text-body-sm font-medium text-text-secondary">
                    Duration
                  </th>
                  <th className="px-6 py-4 text-left text-body-sm font-medium text-text-secondary">
                    Updated
                  </th>
                  <th className="px-6 py-4 text-right text-body-sm font-medium text-text-secondary">
                    Actions
                  </th>
                </tr>
              </thead>
              <tbody className="divide-border-default divide-y">
                {recentProjects.map((project) => (
                  <tr key={project.id} className="transition-colors hover:bg-surface-50/50">
                    <td className="px-6 py-4">
                      <div>
                        <p className="text-body-md font-medium text-text-primary">{project.name}</p>
                        <p className="text-body-sm text-text-muted">Project ID: {project.id}</p>
                      </div>
                    </td>
                    <td className="px-6 py-4">
                      <span
                        className={clsx(
                          'badge',
                          project.status === 'completed' && 'badge-success',
                          project.status === 'processing' && 'badge-warning',
                          project.status === 'draft' && 'badge-neutral'
                        )}
                      >
                        {project.status.charAt(0).toUpperCase() + project.status.slice(1)}
                      </span>
                    </td>
                    <td className="px-6 py-4 text-body-md text-text-primary">{project.clips}</td>
                    <td className="px-6 py-4 text-body-md text-text-secondary">
                      {project.duration}
                    </td>
                    <td className="px-6 py-4 text-body-sm text-text-muted">{project.updated}</td>
                    <td className="px-6 py-4">
                      <div className="flex items-center justify-end gap-2">
                        <Link
                          href={`/dashboard/editor/${project.id}`}
                          className="btn-ghost btn-sm btn-icon"
                          aria-label={`Edit ${project.name}`}
                        >
                          <Video className="h-4 w-4" aria-hidden="true" />
                        </Link>
                        <Link
                          href={`/dashboard/library/${project.id}`}
                          className="btn-ghost btn-sm btn-icon"
                          aria-label={`View details for ${project.name}`}
                        >
                          <ExternalLink className="h-4 w-4" aria-hidden="true" />
                        </Link>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </section>
    </div>
  );
}
