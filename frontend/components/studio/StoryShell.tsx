'use client';

import { ReactNode } from 'react';
import { cn } from '@/lib/utils';
import { Button } from '@/components/ui/button';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';

interface StoryShellProps {
  children: ReactNode;
  title: string;
  subtitle?: string;
  actions?: ReactNode;
  tabs?: Array<{ id: string; label: string; href?: string }>;
  activeTab?: string;
  onTabChange?: (tabId: string) => void;
  showBack?: boolean;
  onBack?: () => void;
}

export function StoryShell({
  children,
  title,
  subtitle,
  actions,
  tabs,
  activeTab,
  onTabChange,
  showBack = false,
  onBack,
}: StoryShellProps) {
  return (
    <div className="bg-background flex h-full min-h-0 flex-col">
      {/* Header */}
      <header className="bg-background/95 sticky top-0 z-10 flex items-center justify-between gap-4 border-b border-border px-6 py-4 backdrop-blur-sm">
        <div className="flex items-center gap-4">
          {showBack && (
            <Button
              variant="ghost"
              size="icon"
              onClick={onBack}
              className="h-9 w-9"
              aria-label="Go back"
            >
              <svg
                className="h-5 w-5"
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
                aria-hidden="true"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M15 19l-7-7 7-7"
                />
              </svg>
            </Button>
          )}
          <div>
            <h1 className="text-foreground text-2xl font-semibold">{title}</h1>
            {subtitle && <p className="text-muted-foreground text-sm">{subtitle}</p>}
          </div>
        </div>

        {actions && <div className="ml-auto flex items-center gap-2">{actions}</div>}
      </header>

      {/* Tabs */}
      {tabs && tabs.length > 0 && (
        <Tabs value={activeTab} onValueChange={onTabChange} className="border-b border-border">
          <TabsList className="bg-background/50 px-6">
            {tabs.map((tab) => (
              <TabsTrigger
                key={tab.id}
                value={tab.id}
                className="data-[state=active]:bg-background data-[state=active]:text-foreground data-[state=active]:shadow-sm"
              >
                {tab.label}
              </TabsTrigger>
            ))}
          </TabsList>
        </Tabs>
      )}

      {/* Content */}
      <main className="flex-1 overflow-auto p-6">{children}</main>
    </div>
  );
}

export function StoryShellToolbar({
  children,
  className,
}: {
  children: ReactNode;
  className?: string;
}) {
  return (
    <div
      className={cn(
        'bg-background/50 flex flex-wrap items-center justify-between gap-4 border-t border-border px-6 py-4',
        className
      )}
    >
      {children}
    </div>
  );
}
