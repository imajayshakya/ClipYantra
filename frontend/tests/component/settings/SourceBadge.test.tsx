import { render, screen } from '@testing-library/react';
import { SourceBadge } from '@/app/(dashboard)/settings/components/SourceBadge';
import { SOURCE_LABELS, SOURCE_BADGE_STYLES } from '@/types/providers';

describe('SourceBadge', () => {
  const sources = ['google_ai_studio', 'openai_direct', 'azure', 'vertex_ai', 'unknown'] as const;

  test.each(sources)('renders %s badge with correct label', (source) => {
    render(<SourceBadge source={source} />);
    const badge = screen.getByText(SOURCE_LABELS[source]);
    expect(badge).toBeInTheDocument();
  });

  test('applies correct color classes for each source', () => {
    const { rerender } = render(<SourceBadge source="google_ai_studio" />);
    expect(screen.getByText(SOURCE_LABELS.google_ai_studio)).toHaveAttribute(
      'class',
      expect.stringContaining('bg-brand-100')
    );

    rerender(<SourceBadge source="openai_direct" />);
    expect(screen.getByText(SOURCE_LABELS.openai_direct)).toHaveAttribute(
      'class',
      expect.stringContaining('bg-green-100')
    );

    rerender(<SourceBadge source="azure" />);
    expect(screen.getByText(SOURCE_LABELS.azure)).toHaveAttribute(
      'class',
      expect.stringContaining('bg-blue-100')
    );

    rerender(<SourceBadge source="vertex_ai" />);
    expect(screen.getByText(SOURCE_LABELS.vertex_ai)).toHaveAttribute(
      'class',
      expect.stringContaining('bg-amber-100')
    );

    rerender(<SourceBadge source="unknown" />);
    expect(screen.getByText(SOURCE_LABELS.unknown)).toHaveAttribute(
      'class',
      expect.stringContaining('bg-surface-200')
    );
  });

  test('applies custom className', () => {
    render(<SourceBadge source="google_ai_studio" className="custom-class" />);
    const badge = screen.getByText(SOURCE_LABELS.google_ai_studio);
    expect(badge).toHaveAttribute('class', expect.stringContaining('custom-class'));
  });
});
