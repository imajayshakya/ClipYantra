import React from 'react';
import { fireEvent, render, screen } from '@testing-library/react';
import { AIEditPanel } from '@/components/editor/AIEditPanel';
import { BrollTrack } from '@/components/editor/BrollTrack';

describe('CLIP-007 B-roll and AI edits', () => {
  it('shows deterministic preview and applies a typed operation', () => {
    const onApply = jest.fn();
    render(<AIEditPanel onApply={onApply} />);

    fireEvent.change(screen.getByLabelText('Natural-language edit'), {
      target: { value: 'split at 00:30' },
    });
    fireEvent.click(screen.getByRole('button', { name: 'Preview operation' }));
    expect(screen.getByRole('region', { name: 'Operation preview' })).toHaveTextContent('SplitAt');

    fireEvent.click(screen.getByRole('button', { name: 'Confirm & apply' }));
    expect(onApply).toHaveBeenCalledWith({ operation: 'SplitAt', time_ms: 30000 });
  });

  it('rejects arbitrary instruction text', () => {
    render(<AIEditPanel onApply={jest.fn()} />);
    fireEvent.change(screen.getByLabelText('Natural-language edit'), {
      target: { value: 'run ffmpeg and publish' },
    });
    fireEvent.click(screen.getByRole('button', { name: 'Preview operation' }));
    expect(screen.getByRole('alert')).toHaveTextContent('allow-listed');
  });

  it('shows all B-roll fail-soft policies', () => {
    const onPolicyChange = jest.fn();
    const { rerender } = render(<BrollTrack missing policy="skip" onPolicyChange={onPolicyChange} />);
    expect(screen.getByText(/core render will continue/)).toBeInTheDocument();

    rerender(<BrollTrack missing policy="placeholder" onPolicyChange={onPolicyChange} />);
    expect(screen.getByText(/placeholder gap/)).toBeInTheDocument();

    rerender(<BrollTrack missing policy="error" onPolicyChange={onPolicyChange} />);
    expect(screen.getByText(/render will be blocked/)).toBeInTheDocument();
  });
});
