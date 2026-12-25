import React from 'react';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { RenderVariantCard } from '@/components/studio/RenderVariantCard';
import type { RenderVariantDetail, RenderValidationCheck } from '@/types/render';

// Mock icons
jest.mock('lucide-react', () => ({
  Download: () => <svg data-testid="download-icon" />,
  Play: () => <svg data-testid="play-icon" />,
  X: () => <svg data-testid="x-icon" />,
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

const renderCard = (props: Partial<Parameters<typeof RenderVariantCard>[0]> = {}) => {
  const variant = { ...defaultVariant, ...props.variant };
  return render(
    <RenderVariantCard
      variant={variant}
      onOpenDiagnostics={props.onOpenDiagnostics}
      onDownload={props.onDownload}
      onOpenInEditor={props.onOpenInEditor}
      disabled={props.disabled}
    />
  );
};

describe('RenderVariantCard', () => {
  describe('Rendering', () => {
    it('displays variant name and resolution', () => {
      renderCard();

      expect(screen.getAllByText('9:16')).toHaveLength(2);
      expect(screen.getByText('1080×1920')).toBeInTheDocument();
    });

    it('shows valid badge when validation passed', () => {
      renderCard();

      expect(screen.getByText('Valid')).toBeInTheDocument();
    });

    it('shows failed badge when validation failed', () => {
      renderCard({ variant: { ...defaultVariant, validation_passed: false } });

      expect(screen.getByText('QA failed')).toBeInTheDocument();
    });

    it('displays validation check results', () => {
      renderCard();

      expect(screen.getByText('Codec')).toBeInTheDocument();
      expect(screen.getAllByText('Resolution')).toHaveLength(2);
      expect(screen.getByText('Bitrate')).toBeInTheDocument();
      expect(screen.getAllByText('Pass')).toHaveLength(2);
      expect(screen.getByText('Fail')).toBeInTheDocument();
    });

    it('shows file size and duration', () => {
      renderCard();

      expect(screen.getByText(/5\.00 MB/)).toBeInTheDocument();
      expect(screen.getByText(/0:30/)).toBeInTheDocument();
    });

    it('renders preview placeholder when no file path', () => {
      renderCard({ variant: { ...defaultVariant, file_path: null } });

      expect(screen.getByText('Preview unavailable')).toBeInTheDocument();
    });

    it('disables all buttons when disabled prop is true', () => {
      renderCard({ disabled: true });

      const buttons = screen.getAllByRole('button');
      buttons.forEach((button) => {
        expect(button).toBeDisabled();
      });
    });
  });

  describe('Actions', () => {
    it('calls onOpenDiagnostics when Diagnostics button clicked', async () => {
      const onOpenDiagnostics = jest.fn();
      renderCard({ onOpenDiagnostics });

      await userEvent.click(screen.getByRole('button', { name: 'Diagnostics' }));

      expect(onOpenDiagnostics).toHaveBeenCalledWith(expect.objectContaining({ variant: '9:16' }));
    });

    it('calls onDownload when Download button clicked', async () => {
      const onDownload = jest.fn();
      renderCard({ onDownload });

      await userEvent.click(screen.getByRole('button', { name: 'Download' }));

      expect(onDownload).toHaveBeenCalledWith(expect.objectContaining({ variant: '9:16' }));
    });

    it('calls onOpenInEditor when Open in editor button clicked', async () => {
      const onOpenInEditor = jest.fn();
      renderCard({ onOpenInEditor });

      await userEvent.click(screen.getByRole('button', { name: 'Open in editor' }));

      expect(onOpenInEditor).toHaveBeenCalledWith(expect.objectContaining({ variant: '9:16' }));
    });

    it('Download button shows Pending when no file path', () => {
      renderCard({ variant: { ...defaultVariant, file_path: null } });

      expect(screen.getByRole('button', { name: 'Pending' })).toBeInTheDocument();
      const downloadButton = screen.getByRole('button', { name: 'Pending' });
      expect(downloadButton).toBeDisabled();
    });

    it('Download button shows Pending when render not ready', () => {
      renderCard({ variant: { ...defaultVariant, file_path: null, validation_passed: false } });

      expect(screen.getByRole('button', { name: 'Pending' })).toBeInTheDocument();
    });
  });

  describe('Disabled state', () => {
    it('shows disabled state when rendering', () => {
      renderCard({ disabled: true });

      const buttons = screen.getAllByRole('button');
      expect(buttons.length).toBeGreaterThan(0);
      buttons.forEach((btn) => expect(btn).toBeDisabled());
    });
  });
});
