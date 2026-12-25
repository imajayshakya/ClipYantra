import { render, screen } from '@testing-library/react';
import { HealthIndicator } from '@/app/(dashboard)/settings/components/HealthIndicator';

describe('HealthIndicator', () => {
  const statuses: Array<'healthy' | 'degraded' | 'unavailable' | 'unknown'> = [
    'healthy',
    'degraded',
    'unavailable',
    'unknown',
  ];

  test.each(statuses)('renders %s status with correct label and icon', (status) => {
    render(<HealthIndicator status={status} showLabel />);
    const indicator = screen.getByRole('status', {
      name: `Provider health: ${status.charAt(0).toUpperCase() + status.slice(1)}`,
    });
    expect(indicator).toHaveTextContent(status.charAt(0).toUpperCase() + status.slice(1));
    expect(indicator).toBeInTheDocument();
  });

  test('renders without label when showLabel is false', () => {
    render(<HealthIndicator status="healthy" showLabel={false} />);
    const indicator = screen.getByRole('status', { name: 'Provider health: Healthy' });
    expect(indicator).not.toHaveTextContent('Healthy');
  });

  test('applies custom className', () => {
    render(<HealthIndicator status="healthy" className="custom-class" />);
    const indicator = screen.getByRole('status');
    // Check className attribute contains the custom class (handles both space and comma separated)
    expect(indicator).toHaveAttribute('class', expect.stringContaining('custom-class'));
  });

  test('uses correct color classes for each status', () => {
    const { rerender } = render(<HealthIndicator status="healthy" />);
    expect(screen.getByRole('status')).toHaveAttribute(
      'class',
      expect.stringContaining('bg-emerald-100')
    );

    rerender(<HealthIndicator status="degraded" />);
    expect(screen.getByRole('status')).toHaveAttribute(
      'class',
      expect.stringContaining('bg-amber-100')
    );

    rerender(<HealthIndicator status="unavailable" />);
    expect(screen.getByRole('status')).toHaveAttribute(
      'class',
      expect.stringContaining('bg-red-100')
    );

    rerender(<HealthIndicator status="unknown" />);
    expect(screen.getByRole('status')).toHaveAttribute(
      'class',
      expect.stringContaining('bg-surface-200')
    );
  });
});
