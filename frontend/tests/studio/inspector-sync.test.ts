import { renderHook, act } from '@testing-library/react';
import { useInspectorSync } from '@/hooks/useInspectorSync';

describe('useInspectorSync', () => {
  it('queues crop changes for live preview and apply', () => {
    const onPreviewUpdate = jest.fn();
    const onApply = jest.fn();
    const { result } = renderHook(() =>
      useInspectorSync({
        clipId: 'clip-1',
        onPreviewUpdate,
        onApply,
      }),
    );

    act(() => {
      result.current.previewCrop({ top: 5, right: 5, bottom: 5, left: 5 });
    });

    expect(onPreviewUpdate).toHaveBeenCalledWith(
      'clip-1',
      expect.objectContaining({ crop: expect.any(Object) }),
    );

    act(() => {
      result.current.apply();
    });
    expect(onApply).toHaveBeenCalledWith(
      'clip-1',
      expect.objectContaining({ crop: expect.any(Object) }),
    );
  });

  it('cancels pending preview changes', () => {
    const onPreviewUpdate = jest.fn();
    const onApply = jest.fn();
    const onCancel = jest.fn();
    const { result } = renderHook(() =>
      useInspectorSync({ clipId: 'clip-1', onPreviewUpdate, onApply, onCancel }),
    );

    act(() => {
      result.current.previewCaption({ text: 'Draft', startTime: 1, endTime: 3 });
      result.current.cancel();
    });

    expect(onPreviewUpdate).toHaveBeenCalled();
    expect(onApply).not.toHaveBeenCalled();
    expect(onCancel).toHaveBeenCalled();
  });

  it('validates LUFS targets', () => {
    const { result } = renderHook(() =>
      useInspectorSync({
        clipId: 'clip-1',
        onPreviewUpdate: jest.fn(),
        onApply: jest.fn(),
      }),
    );

    expect(result.current.validateLufs(-14)).toBe(true);
    expect(result.current.validateLufs(-16)).toBe(true);
    expect(result.current.validateLufs(-24)).toBe(true);
    expect(result.current.validateLufs(-12)).toBe(false);
  });

  it('exposes pending state after preview and clear state after apply', () => {
    const { result } = renderHook(() =>
      useInspectorSync({
        clipId: 'clip-1',
        onPreviewUpdate: jest.fn(),
        onApply: jest.fn(),
      }),
    );

    act(() => {
      result.current.previewAudio({ targetLufs: -14, volume: 100 });
    });
    expect(result.current.isPending).toBe(true);

    act(() => {
      result.current.apply();
    });
    expect(result.current.isPending).toBe(false);
  });

  it('clears pending updates when the selected clip changes', () => {
    const { result, rerender } = renderHook(
      ({ clipId }) =>
        useInspectorSync({
          clipId,
          onPreviewUpdate: jest.fn(),
          onApply: jest.fn(),
        }),
      { initialProps: { clipId: 'clip-1' } },
    );

    act(() => {
      result.current.previewCrop({ top: 5, right: 5, bottom: 5, left: 5 });
    });
    expect(result.current.isPending).toBe(true);

    rerender({ clipId: 'clip-2' });
    expect(result.current.isPending).toBe(false);
  });
});
