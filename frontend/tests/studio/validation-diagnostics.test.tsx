import React from 'react';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { ValidationDiagnostics } from '@/components/studio/ValidationDiagnostics';
import type { RenderVariantDetail, RenderValidationCheck } from '@/types/render';

// Mock icons
jest.mock('lucide-react', () => ({
  AlertTriangle: () => <svg data-testid="alert-icon" />,
  CheckCircle: () => <svg data-testid="check-icon" />,
  XCircle: () => <svg data-testid="close-icon" />,
}));

const defaultVariant: RenderVariantDetail = {
  variant: '9:16',
  width: 1080,
  height: 1920,
  aspect_ratio: '9:16',
  validation_passed: true,
  qa_details: {},
  validation_checks: [
    { name: 'Codec', passed: true, expected: 'H.264', actual: 'H.264', message: 'Codec matches' },
    {
      name: 'Resolution',
      passed: true,
      expected: '1080x1920',
      actual: '1080x1920',
      message: 'Resolution matches',
    },
    {
      name: 'Bitrate',
      passed: false,
      expected: '5 Mbps',
      actual: '3 Mbps',
      message: 'Bitrate below target',
    },
  ],
  file_path: '/renders/variant-1.mp4',
  file_size_bytes: 5242880,
  duration_ms: 30000,
};

const renderDiagnostics = (props: Partial<Parameters<typeof ValidationDiagnostics>[0]> = {}) => {
  const variant = { ...defaultVariant, ...props.variant };
  return render(
    <ValidationDiagnostics
      open={props.open ?? true}
      onOpenChange={props.onOpenChange ?? (() => {})}
      variant={variant}
    />
  );
};

describe('ValidationDiagnostics', () => {
  describe('Rendering', () => {
    it('displays variant name and resolution', () => {
      renderDiagnostics();

      expect(screen.getAllByText(/9:16/)).toHaveLength(2);
      expect(screen.getByText('1080×1920')).toBeInTheDocument();
    });

    it('shows all checks passed badge when all checks pass', () => {
      renderDiagnostics({
        variant: {
          ...defaultVariant,
          validation_passed: true,
          validation_checks: [
            { name: 'Codec', passed: true, expected: 'H.264', actual: 'H.264', message: 'OK' },
          ],
        },
      });

      expect(screen.getByText('All checks passed')).toBeInTheDocument();
    });

    it('shows checks failed badge when any check fails', () => {
      renderDiagnostics();

      expect(screen.getByText('Checks failed')).toBeInTheDocument();
    });

    it('displays each validation check', () => {
      renderDiagnostics();

      expect(screen.getByText('Codec')).toBeInTheDocument();
      expect(screen.getAllByText('Resolution')).toHaveLength(2);
      expect(screen.getByText('Bitrate')).toBeInTheDocument();
      expect(screen.getAllByText('Pass')).toHaveLength(2);
      expect(screen.getByText('Fail')).toBeInTheDocument();
    });

    it('shows warning message when not all checks passed', () => {
      renderDiagnostics();

      expect(screen.getByText(/Some validation checks failed/)).toBeInTheDocument();
    });

    it('does not show warning when all checks passed', () => {
      renderDiagnostics({
        variant: {
          ...defaultVariant,
          validation_passed: true,
          validation_checks: [
            { name: 'Codec', passed: true, expected: 'H.264', actual: 'H.264', message: 'OK' },
          ],
        },
      });

      expect(screen.queryByText(/Some validation checks failed/)).not.toBeInTheDocument();
    });

    it('shows no checks available message when empty', () => {
      renderDiagnostics({
        variant: { ...defaultVariant, validation_checks: [], validation_passed: true },
      });

      expect(screen.getByText(/No validation checks available/)).toBeInTheDocument();
    });
  });

  describe('Close behavior', () => {
    it('calls onOpenChange(false) when close button clicked', async () => {
      const onOpenChange = jest.fn();
      renderDiagnostics({ onOpenChange });

      await userEvent.click(screen.getByRole('button', { name: /Close validation diagnostics/i }));

      expect(onOpenChange).toHaveBeenCalledWith(false);
    });

    it('calls onOpenChange(false) when Close button clicked', async () => {
      const onOpenChange = jest.fn();
      renderDiagnostics({ onOpenChange });

      await userEvent.click(screen.getByRole('button', { name: 'Close' }));

      expect(onOpenChange).toHaveBeenCalledWith(false);
    });
  });
});
