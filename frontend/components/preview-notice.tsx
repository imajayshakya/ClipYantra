import { Info } from '@/components/ui/icons';

export function PreviewNotice() {
  return (
    <div
      className="border-border flex items-start gap-2 border-b bg-surface-50 px-4 py-2 text-body-xs text-text-secondary lg:px-6"
      role="status"
    >
      <Info className="mt-0.5 h-4 w-4 flex-shrink-0" aria-hidden="true" />
      <p>Preview only: sample data and simulated actions; not a connected production workspace.</p>
    </div>
  );
}
