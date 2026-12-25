'use client';

import { Plus } from '@/components/ui/icons';

export function PreviewAction({
  children,
  className,
  showIcon = false,
}: {
  children: React.ReactNode;
  className: string;
  showIcon?: boolean;
}) {
  return (
    <button
      type="button"
      className={className}
      title="This workflow is not available in the preview."
      aria-describedby="preview-action-notice"
      onClick={() => {
        document.getElementById('preview-action-notice')?.removeAttribute('hidden');
      }}
    >
      {showIcon && <Plus className="h-4 w-4" aria-hidden="true" />}
      <span>{children}</span>
    </button>
  );
}
