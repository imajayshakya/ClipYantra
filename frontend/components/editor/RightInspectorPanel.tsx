// RightInspectorPanel - Crop, Caption, Audio, Brand, Effects tabs

'use client';

import React, { useCallback, useEffect, useState } from 'react';
import { useDraftContext } from './DraftProvider';
import { mergeAdjacentClips, splitClip, trimClip } from '@/hooks/useEditOperations';
import { useInspectorSync } from '@/hooks/useInspectorSync';
import { useKeyboardShortcuts } from '@/hooks/useKeyboardShortcuts';
import { AIEditPanel } from './AIEditPanel';
import { BrollTrack, type BrollPolicy } from './BrollTrack';
import type { TimelineClip } from '@/types/draft';
import { 
  CropIcon, 
  TypeIcon, 
  Volume2Icon, 
  PaletteIcon, 
  SparklesIcon,
  SliderHorizontalIcon,
  RotateCcwIcon,
  FlipHorizontalIcon,
  FlipVerticalIcon,
  AlignLeftIcon,
  AlignCenterIcon,
  AlignRightIcon,
  BoldIcon,
  ItalicIcon,
  UnderlineIcon,
  ColorPickerIcon,
  Trash2Icon
} from 'lucide-react';

type InspectorTab = 'crop' | 'caption' | 'audio' | 'brand' | 'effects' | 'ai-edit';

interface CropSettings {
  x: number;
  y: number;
  width: number;
  height: number;
  rotation: number;
  flipHorizontal: boolean;
  flipVertical: boolean;
  aspectRatio: string | null; // '9:16', '1:1', '16:9', etc.
  faceAware: boolean;
}

interface CaptionSettings {
  text: string;
  startTime: number;
  endTime: number;
  platformPreset: '9:16' | '1:1' | '16:9';
  fontSize: number;
  fontFamily: string;
  fontWeight: 'normal' | 'bold';
  fontStyle: 'normal' | 'italic';
  textDecoration: 'none' | 'underline';
  color: string;
  backgroundColor: string;
  alignment: 'left' | 'center' | 'right';
  position: { x: number; y: number };
  animation: 'none' | 'fade' | 'slide' | 'typewriter';
}

interface AudioSettings {
  volume: number;
  targetLufs: -14 | -16 | -24;
  fadeIn: number;
  fadeOut: number;
  speed: number;
  noiseReduction: boolean;
  normalize: boolean;
}

interface BrandSettings {
  logoUrl: string;
  logoPosition: 'top-left' | 'top-right' | 'bottom-left' | 'bottom-right';
  logoSize: number;
  logoOpacity: number;
  watermarkText: string;
  watermarkPosition: 'top-left' | 'top-right' | 'bottom-left' | 'bottom-right';
  colorPalette: string[];
  fontFamily: string;
}

interface EffectSettings {
  type: 'blur' | 'grayscale' | 'sepia' | 'vignette' | 'glow' | 'shake' | 'zoom' | 'custom';
  intensity: number;
  duration: number;
  startTime: number;
  parameters: Record<string, unknown>;
}

function readBoundedNumber(value: string, min: number, max: number, fallback: number): number {
  const parsed = Number(value);
  if (!Number.isFinite(parsed)) return fallback;
  return Math.min(max, Math.max(min, parsed));
}

const defaultCropSettings: CropSettings = {
  x: 0,
  y: 0,
  width: 100,
  height: 100,
  rotation: 0,
  flipHorizontal: false,
  flipVertical: false,
  aspectRatio: '9:16',
  faceAware: false,
};

const defaultCaptionSettings: CaptionSettings = {
  text: '',
  startTime: 0,
  endTime: 0,
  platformPreset: '9:16',
  fontSize: 24,
  fontFamily: 'Inter',
  fontWeight: 'normal',
  fontStyle: 'normal',
  textDecoration: 'none',
  color: '#FFFFFF',
  backgroundColor: 'rgba(0,0,0,0.5)',
  alignment: 'center',
  position: { x: 50, y: 80 },
  animation: 'none',
};

const defaultAudioSettings: AudioSettings = {
  volume: 100,
  targetLufs: -14,
  fadeIn: 0,
  fadeOut: 0,
  speed: 1,
  noiseReduction: false,
  normalize: false,
};

const defaultBrandSettings: BrandSettings = {
  logoUrl: '',
  logoPosition: 'bottom-right',
  logoSize: 15,
  logoOpacity: 80,
  watermarkText: '',
  watermarkPosition: 'bottom-right',
  colorPalette: ['#3B82F6', '#EF4444', '#10B981', '#F59E0B', '#8B5CF6'],
  fontFamily: 'Inter',
};

const defaultEffectSettings: EffectSettings = {
  type: 'blur',
  intensity: 50,
  duration: 1,
  startTime: 0,
  parameters: {},
};

export function RightInspectorPanel() {
  const { editorState, tracks, clips, updateClip, removeClip, addClip, undo, redo, updateDraft, draft } = useDraftContext();
  const selectedClipId = editorState.selectedClipId ?? null;
  const [activeTab, setActiveTab] = useState<InspectorTab>('crop');
  
  // Get selected clip
  let selectedClip: (TimelineClip & { trackId: string }) | null = null;
  if (selectedClipId) {
    for (const [trackId, trackClips] of Object.entries(clips)) {
      const clip = trackClips.find(c => c.id === selectedClipId);
      if (clip) {
        selectedClip = { ...clip, trackId };
        break;
      }
    }
  }

  // Local state for each inspector
  const [cropSettings, setCropSettings] = useState<CropSettings>(defaultCropSettings);
  const [captionSettings, setCaptionSettings] = useState<CaptionSettings>(defaultCaptionSettings);
  const [audioSettings, setAudioSettings] = useState<AudioSettings>(defaultAudioSettings);
  const [brandSettings, setBrandSettings] = useState<BrandSettings>(defaultBrandSettings);
  const [effectSettings, setEffectSettings] = useState<EffectSettings>(defaultEffectSettings);
  const [effectsList, setEffectsList] = useState<EffectSettings[]>([]);
  const [brollPolicy, setBrollPolicy] = useState<BrollPolicy>('skip');

  const handleInspectorPreview = useCallback(
    (clipId: string, updates: Record<string, unknown>) => {
      window.dispatchEvent(
        new CustomEvent('clipyantra:inspector-preview', {
          detail: { clipId, updates },
        }),
      );
    },
    [],
  );

  const handleInspectorCancel = useCallback(() => {
    setCropSettings(defaultCropSettings);
    setCaptionSettings(defaultCaptionSettings);
    setAudioSettings(defaultAudioSettings);
    setBrandSettings(defaultBrandSettings);
    setEffectsList([]);
    if (selectedClip) {
      const clipRecord = selectedClip as TimelineClip & Record<string, unknown>;
      if (typeof clipRecord.caption === 'object' && clipRecord.caption !== null) {
        setCaptionSettings(prev => ({ ...prev, ...(clipRecord.caption as Partial<CaptionSettings>) }));
      }
      if (typeof clipRecord.audio === 'object' && clipRecord.audio !== null) {
        setAudioSettings(prev => ({ ...prev, ...(clipRecord.audio as Partial<AudioSettings>) }));
      }
      if (typeof clipRecord.brand === 'object' && clipRecord.brand !== null) {
        setBrandSettings(prev => ({ ...prev, ...(clipRecord.brand as Partial<BrandSettings>) }));
      }
      if (selectedClip.crop) {
        setCropSettings(prev => ({
          ...prev,
          width: Math.max(1, 100 - selectedClip.crop.left - selectedClip.crop.right),
          height: Math.max(1, 100 - selectedClip.crop.top - selectedClip.crop.bottom),
        }));
      }
      setEffectsList(selectedClip.effects.map(effect => ({
        type: effect.type as EffectSettings['type'],
        intensity: typeof effect.params.intensity?.value === 'number'
          ? effect.params.intensity.value
          : 50,
        duration: typeof effect.params.duration?.value === 'number'
          ? effect.params.duration.value
          : 1,
        startTime: 0,
        parameters: Object.fromEntries(
          Object.entries(effect.params).map(([key, param]) => [key, param.value]),
        ),
      })));
    }
    window.dispatchEvent(
      new CustomEvent('clipyantra:inspector-preview-cancel', {
        detail: { clipId: selectedClip?.id ?? null },
      }),
    );
  }, [selectedClip]);

  const handleInspectorApply = useCallback(
    (clipId: string, updates: Record<string, unknown>) => {
      updateClip(clipId, updates as Partial<TimelineClip>);
    },
    [updateClip],
  );

  const inspectorSync = useInspectorSync({
    clipId: selectedClip?.id ?? null,
    onPreviewUpdate: handleInspectorPreview,
    onApply: handleInspectorApply,
    onCancel: handleInspectorCancel,
  });

  useEffect(() => {
    setCropSettings(defaultCropSettings);
    setCaptionSettings(defaultCaptionSettings);
    setAudioSettings(defaultAudioSettings);
    setBrandSettings(defaultBrandSettings);
    setEffectsList([]);

    if (!selectedClip) return;
    const clipRecord = selectedClip as TimelineClip & Record<string, unknown>;
    if (typeof clipRecord.caption === 'object' && clipRecord.caption !== null) {
      setCaptionSettings(prev => ({ ...prev, ...(clipRecord.caption as Partial<CaptionSettings>) }));
    }
    if (typeof clipRecord.audio === 'object' && clipRecord.audio !== null) {
      setAudioSettings(prev => ({ ...prev, ...(clipRecord.audio as Partial<AudioSettings>) }));
    }
    if (typeof clipRecord.brand === 'object' && clipRecord.brand !== null) {
      setBrandSettings(prev => ({ ...prev, ...(clipRecord.brand as Partial<BrandSettings>) }));
    }
    if (Array.isArray(clipRecord.effects) && clipRecord.effects.length > 0) {
      setEffectsList([]);
    }
  }, [selectedClipId]);

  // Update clip helper
  const updateSelectedClip = (updates: Partial<{ crop: CropSettings; caption: CaptionSettings; audio: AudioSettings; brand: BrandSettings; effects: EffectSettings[] }>) => {
    if (selectedClip) {
      updateClip(selectedClip.id, updates as any);
    }
  };

  const updateBrand = (updates: Partial<BrandSettings>) => {
    const newSettings = { ...brandSettings, ...updates };
    setBrandSettings(newSettings);
    inspectorSync.previewBrand(newSettings);
  };

  const handleTrim = (startTime: number, endTime: number) => {
    if (!selectedClip) return;
    try {
      const trimmed = trimClip(selectedClip, startTime, endTime);
      updateClip(selectedClip.id, {
        start_time: trimmed.start_time,
        end_time: trimmed.end_time,
        source_start_time: trimmed.source_start_time,
        source_end_time: trimmed.source_end_time,
      });
    } catch {
      // Keep the current timeline when numeric bounds are invalid.
    }
  };

  const handleSplit = () => {
    if (!selectedClip) return;
    try {
      const [left, right] = splitClip(selectedClip, editorState.playheadPosition);
      updateClip(selectedClip.id, {
        start_time: left.start_time,
        end_time: left.end_time,
        source_start_time: left.source_start_time,
        source_end_time: left.source_end_time,
      });
      addClip(selectedClip.trackId, {
        source_asset_id: right.source_asset_id,
        name: right.name,
        start_time: right.start_time,
        end_time: right.end_time,
        source_start_time: right.source_start_time,
        source_end_time: right.source_end_time,
        media_type: right.media_type,
        volume: right.volume,
        opacity: right.opacity,
        transform: right.transform,
        effects: right.effects,
        crop: right.crop,
        locked: right.locked,
      });
    } catch {
      // Split only applies when the playhead is inside the selected clip.
    }
  };

  const handleMerge = () => {
    if (!selectedClip) return;
    const trackClips = clips[selectedClip.trackId] ?? [];
    const adjacent = trackClips.find(
      clip => clip.source_asset_id === selectedClip?.source_asset_id
        && clip.start_time === selectedClip?.end_time,
    );
    if (!adjacent) return;
    try {
      const merged = mergeAdjacentClips(selectedClip, adjacent);
      updateClip(selectedClip.id, { end_time: merged.end_time, source_end_time: merged.source_end_time });
      removeClip(adjacent.id);
    } catch {
      // Merge only applies to adjacent clips from the same source.
    }
  };

  useKeyboardShortcuts({
    enabled: Boolean(selectedClip),
    shortcuts: [
      {
        key: 't',
        description: 'Focus trim start input',
        action: () => document.getElementById('trim-start')?.focus(),
      },
      { key: 's', description: 'Split clip at playhead', action: handleSplit },
      { key: 'm', description: 'Merge adjacent clip', action: handleMerge },
      { key: 'z', ctrlKey: true, description: 'Undo', action: undo },
      { key: 'y', ctrlKey: true, description: 'Redo', action: redo },
    ],
  });

  // Crop tab handlers
  const handleCropChange = (key: keyof CropSettings, value: any) => {
    const newSettings = { ...cropSettings, [key]: value };
    setCropSettings(newSettings);
    inspectorSync.previewUpdate({ crop: newSettings });
  };

  // Caption tab handlers
  const handleCaptionChange = (key: keyof CaptionSettings, value: any) => {
    const newSettings = { ...captionSettings, [key]: value };
    setCaptionSettings(newSettings);
    inspectorSync.previewUpdate({ caption: newSettings });
  };

  // Audio tab handlers
  const handleAudioChange = (key: keyof AudioSettings, value: any) => {
    const newSettings = { ...audioSettings, [key]: value };
    setAudioSettings(newSettings);
    inspectorSync.previewUpdate({ audio: newSettings });
  };

  // Effects handlers
  const addEffect = () => {
    const newEffect = { ...defaultEffectSettings, startTime: editorState.playheadPosition };
    setEffectsList(prev => [...prev, newEffect]);
    inspectorSync.previewUpdate({ effects: [...effectsList, newEffect] });
  };

  const removeEffect = (index: number) => {
    setEffectsList(prev => prev.filter((_, i) => i !== index));
    const newList = effectsList.filter((_, i) => i !== index);
    inspectorSync.previewUpdate({ effects: newList });
  };

  const updateEffect = (index: number, updates: Partial<EffectSettings>) => {
    setEffectsList(prev => prev.map((e, i) => i === index ? { ...e, ...updates } : e));
    const newList = effectsList.map((e, i) => i === index ? { ...e, ...updates } : e);
    inspectorSync.previewUpdate({ effects: newList });
  };

  if (!selectedClip) {
    return (
      <div className="right-inspector-panel empty" role="region" aria-label="Inspector panel">
        <div className="inspector-empty">
          <SparklesIcon size={48} />
          <h3>No Clip Selected</h3>
          <p>Select a clip on the timeline to adjust its properties</p>
        </div>
      </div>
    );
  }

  return (
    <div
      className="right-inspector-panel"
      role="region"
      aria-label="Inspector panel"
      tabIndex={-1}
      onKeyDown={(event) => {
        if (event.key === 'Escape') {
          event.preventDefault();
          inspectorSync.cancel();
        } else if (
          event.key === 'Enter'
          && event.target instanceof HTMLElement
          && !['TEXTAREA', 'SELECT', 'BUTTON'].includes(event.target.tagName)
        ) {
          event.preventDefault();
          inspectorSync.apply();
        }
      }}
    >
      {/* Tab Bar */}
      <div
        className="inspector-tabs"
        role="tablist"
        aria-label="Inspector panels"
        onKeyDown={(event) => {
          if (!['ArrowLeft', 'ArrowRight', 'Home', 'End'].includes(event.key)) return;
          event.preventDefault();
          const tabs: InspectorTab[] = ['crop', 'caption', 'audio', 'brand', 'effects', 'ai-edit'];
          const currentIndex = tabs.indexOf(activeTab);
          const nextIndex = event.key === 'Home'
            ? 0
            : event.key === 'End'
              ? tabs.length - 1
              : event.key === 'ArrowRight'
                ? (currentIndex + 1) % tabs.length
                : (currentIndex - 1 + tabs.length) % tabs.length;
          setActiveTab(tabs[nextIndex]);
          document.getElementById(`${tabs[nextIndex]}-tab`)?.focus();
        }}
      >
        <button
          role="tab"
          tabIndex={activeTab === 'crop' ? 0 : -1}
          aria-selected={activeTab === 'crop'}
          aria-controls="crop-panel"
          id="crop-tab"
          className={`inspector-tab ${activeTab === 'crop' ? 'active' : ''}`}
          onClick={() => setActiveTab('crop')}
        >
          <CropIcon size={16} aria-hidden="true" />
          <span>Crop</span>
        </button>
        <button
          role="tab"
          tabIndex={activeTab === 'caption' ? 0 : -1}
          aria-selected={activeTab === 'caption'}
          aria-controls="caption-panel"
          id="caption-tab"
          className={`inspector-tab ${activeTab === 'caption' ? 'active' : ''}`}
          onClick={() => setActiveTab('caption')}
        >
          <TypeIcon size={16} aria-hidden="true" />
          <span>Caption</span>
        </button>
        <button
          role="tab"
          tabIndex={activeTab === 'audio' ? 0 : -1}
          aria-selected={activeTab === 'audio'}
          aria-controls="audio-panel"
          id="audio-tab"
          className={`inspector-tab ${activeTab === 'audio' ? 'active' : ''}`}
          onClick={() => setActiveTab('audio')}
        >
          <Volume2Icon size={16} aria-hidden="true" />
          <span>Audio</span>
        </button>
        <button
          role="tab"
          tabIndex={activeTab === 'brand' ? 0 : -1}
          aria-selected={activeTab === 'brand'}
          aria-controls="brand-panel"
          id="brand-tab"
          className={`inspector-tab ${activeTab === 'brand' ? 'active' : ''}`}
          onClick={() => setActiveTab('brand')}
        >
          <PaletteIcon size={16} aria-hidden="true" />
          <span>Brand</span>
        </button>
        <button
          role="tab"
          tabIndex={activeTab === 'effects' ? 0 : -1}
          aria-selected={activeTab === 'effects'}
          aria-controls="effects-panel"
          id="effects-tab"
          className={`inspector-tab ${activeTab === 'effects' ? 'active' : ''}`}
          onClick={() => setActiveTab('effects')}
        >
          <SparklesIcon size={16} aria-hidden="true" />
          <span>Effects</span>
          <span className="tab-badge">{effectsList.length}</span>
        </button>
        <button
          role="tab"
          tabIndex={activeTab === 'ai-edit' ? 0 : -1}
          aria-selected={activeTab === 'ai-edit'}
          aria-controls="ai-edit-panel"
          id="ai-edit-tab"
          className={`inspector-tab ${activeTab === 'ai-edit' ? 'active' : ''}`}
          onClick={() => setActiveTab('ai-edit')}
        >
          <SparklesIcon size={16} aria-hidden="true" />
          <span>AI Edit</span>
        </button>
      </div>

      {/* Panel Content */}
      <div className="inspector-content" role="tabpanel">
        {/* Crop Tab */}
        {activeTab === 'crop' && (
          <div id="crop-panel" role="tabpanel" aria-labelledby="crop-tab" className="inspector-panel">
            <section className="inspector-section">
              <h4>Edit Operations</h4>
              <div className="control-row">
                <label htmlFor="trim-start">Trim start</label>
                <input
                  id="trim-start"
                  type="number"
                  defaultValue={selectedClip?.start_time ?? 0}
                  min={0}
                  step={0.1}
                  className="control-input"
                  onBlur={(e) => handleTrim(readBoundedNumber(e.target.value, 0, selectedClip?.end_time ?? 0, selectedClip?.start_time ?? 0), selectedClip?.end_time ?? 0)}
                />
                <span className="control-unit">s</span>
              </div>
              <div className="control-row">
                <label htmlFor="trim-end">Trim end</label>
                <input
                  id="trim-end"
                  type="number"
                  defaultValue={selectedClip?.end_time ?? 0}
                  min={0}
                  step={0.1}
                  className="control-input"
                  onBlur={(e) => handleTrim(selectedClip?.start_time ?? 0, readBoundedNumber(e.target.value, selectedClip?.start_time ?? 0, 86400, selectedClip?.end_time ?? 0))}
                />
                <span className="control-unit">s</span>
              </div>
              <div className="button-group">
                <button type="button" className="control-button" onClick={handleSplit}>Split at playhead</button>
                <button type="button" className="control-button" onClick={handleMerge}>Merge adjacent</button>
              </div>
            </section>
            <section className="inspector-section">
              <h4>Platform Preset</h4>
              <div className="control-row">
                <label htmlFor="crop-platform-preset">Aspect ratio</label>
                <select
                  id="crop-platform-preset"
                  value={cropSettings.aspectRatio ?? '9:16'}
                  onChange={(e) => handleCropChange('aspectRatio', e.target.value)}
                  className="control-select"
                >
                  <option value="9:16">9:16 Reels / Shorts</option>
                  <option value="1:1">1:1 Square</option>
                  <option value="16:9">16:9 Landscape</option>
                </select>
              </div>
            </section>
            <section className="inspector-section">
              <h4>Transform</h4>
              <div className="control-row">
                <label htmlFor="crop-x">X Position</label>
                <input
                  id="crop-x"
                  type="number"
                  value={cropSettings.x}
                  onChange={(e) => handleCropChange('x', readBoundedNumber(e.target.value, -100, 100, cropSettings.x))}
                  step={0.1}
                  min={-100}
                  max={100}
                  className="control-input"
                />
                <span className="control-unit">%</span>
              </div>
              <div className="control-row">
                <label htmlFor="crop-y">Y Position</label>
                <input
                  id="crop-y"
                  type="number"
                  value={cropSettings.y}
                  onChange={(e) => handleCropChange('y', readBoundedNumber(e.target.value, -100, 100, cropSettings.y))}
                  step={0.1}
                  min={-100}
                  max={100}
                  className="control-input"
                />
                <span className="control-unit">%</span>
              </div>
              <div className="control-row">
                <label htmlFor="crop-width">Width</label>
                <input
                  id="crop-width"
                  type="number"
                  value={cropSettings.width}
                  onChange={(e) => handleCropChange('width', readBoundedNumber(e.target.value, 1, 100, cropSettings.width))}
                  step={0.1}
                  min={1}
                  max={100}
                  className="control-input"
                />
                <span className="control-unit">%</span>
              </div>
              <div className="control-row">
                <label htmlFor="crop-height">Height</label>
                <input
                  id="crop-height"
                  type="number"
                  value={cropSettings.height}
                  onChange={(e) => handleCropChange('height', readBoundedNumber(e.target.value, 1, 100, cropSettings.height))}
                  step={0.1}
                  min={1}
                  max={100}
                  className="control-input"
                />
                <span className="control-unit">%</span>
              </div>
            </section>

            <section className="inspector-section">
              <h4>Rotation & Flip</h4>
              <div className="control-row">
                <label htmlFor="crop-rotation">Rotation</label>
                <input
                  id="crop-rotation"
                  type="range"
                  value={cropSettings.rotation}
                  onChange={(e) => handleCropChange('rotation', readBoundedNumber(e.target.value, -180, 180, cropSettings.rotation))}
                  min={-180}
                  max={180}
                  step={1}
                  className="control-slider"
                />
                <span className="control-value">{cropSettings.rotation}°</span>
              </div>
              <div className="control-row checkbox-row">
                <label>
                  <input
                    type="checkbox"
                    checked={cropSettings.flipHorizontal}
                    onChange={(e) => handleCropChange('flipHorizontal', e.target.checked)}
                    className="control-checkbox"
                  />
                  <FlipHorizontalIcon size={16} />
                  <span>Flip Horizontal</span>
                </label>
                <label>
                  <input
                    type="checkbox"
                    checked={cropSettings.flipVertical}
                    onChange={(e) => handleCropChange('flipVertical', e.target.checked)}
                    className="control-checkbox"
                  />
                  <FlipVerticalIcon size={16} />
                  <span>Flip Vertical</span>
                </label>
              </div>
              <div className="button-group">
                <button onClick={() => handleCropChange('rotation', 0)} className="secondary-button">
                  <RotateCcwIcon size={16} />
                  Reset Rotation
                </button>
              </div>
            </section>

            <section className="inspector-section">
              <h4>Aspect Ratio</h4>
              <div className="aspect-ratio-options">
                {['9:16', '1:1', '16:9', '4:5', '4:3', null].map(ratio => (
                  <button
                    key={ratio || 'free'}
                    className={`aspect-ratio-button ${cropSettings.aspectRatio === ratio ? 'active' : ''}`}
                    onClick={() => handleCropChange('aspectRatio', ratio)}
                  >
                    {ratio || 'Free'}
                  </button>
                ))}
              </div>
              <div className="control-row checkbox-row">
                <label>
                  <input
                    type="checkbox"
                    checked={cropSettings.faceAware}
                    onChange={(e) => handleCropChange('faceAware', e.target.checked)}
                    className="control-checkbox"
                  />
                  <span>Face-aware crop</span>
                </label>
              </div>
            </section>
          </div>
        )}

        {/* Caption Tab */}
        {activeTab === 'caption' && (
          <div id="caption-panel" role="tabpanel" aria-labelledby="caption-tab" className="inspector-panel">
            <section className="inspector-section">
              <h4>Text Content</h4>
              <textarea
                id="caption-text"
                value={captionSettings.text}
                onChange={(e) => handleCaptionChange('text', e.target.value)}
                placeholder="Enter caption text..."
                className="caption-textarea"
                rows={4}
              />
            </section>

            <section className="inspector-section">
              <h4>Timing & Platform</h4>
              <div className="control-row">
                <label htmlFor="caption-start-time">Start time</label>
                <input
                  id="caption-start-time"
                  type="number"
                  value={captionSettings.startTime}
                  onChange={(e) => handleCaptionChange('startTime', readBoundedNumber(e.target.value, 0, 86400, captionSettings.startTime))}
                  min={0}
                  step={0.1}
                  className="control-input"
                />
                <span className="control-unit">s</span>
              </div>
              <div className="control-row">
                <label htmlFor="caption-end-time">End time</label>
                <input
                  id="caption-end-time"
                  type="number"
                  value={captionSettings.endTime}
                  onChange={(e) => handleCaptionChange('endTime', readBoundedNumber(e.target.value, 0, 86400, captionSettings.endTime))}
                  min={0}
                  step={0.1}
                  className="control-input"
                />
                <span className="control-unit">s</span>
              </div>
              <div className="control-row">
                <label htmlFor="caption-platform-preset">Platform preset</label>
                <select
                  id="caption-platform-preset"
                  value={captionSettings.platformPreset}
                  onChange={(e) => handleCaptionChange('platformPreset', e.target.value)}
                  className="control-select"
                >
                  <option value="9:16">9:16 Reels / Shorts</option>
                  <option value="1:1">1:1 Square</option>
                  <option value="16:9">16:9 Landscape</option>
                </select>
              </div>
            </section>

            <section className="inspector-section">
              <h4>Typography</h4>
              <div className="control-row">
                <label htmlFor="caption-font-size">Font Size</label>
                <input
                  id="caption-font-size"
                  type="range"
                  value={captionSettings.fontSize}
                  onChange={(e) => handleCaptionChange('fontSize', readBoundedNumber(e.target.value, 8, 120, captionSettings.fontSize))}
                  min={8}
                  max={120}
                  className="control-slider"
                />
                <span className="control-value">{captionSettings.fontSize}px</span>
              </div>
              <div className="control-row">
                <label htmlFor="caption-font-family">Font Family</label>
                <select
                  id="caption-font-family"
                  value={captionSettings.fontFamily}
                  onChange={(e) => handleCaptionChange('fontFamily', e.target.value)}
                  className="control-select"
                >
                  {['Inter', 'Roboto', 'Open Sans', 'Montserrat', 'Poppins', 'Nunito', 'Lato', 'Oswald'].map(font => (
                    <option key={font} value={font}>{font}</option>
                  ))}
                </select>
              </div>
              <div className="control-row">
                <label htmlFor="caption-color">Text Color</label>
                <input
                  id="caption-color"
                  type="color"
                  value={captionSettings.color}
                  onChange={(e) => handleCaptionChange('color', e.target.value)}
                  className="control-color"
                />
                <span className="control-value">{captionSettings.color}</span>
              </div>
              <div className="control-row">
                <label htmlFor="caption-bg-color">Background</label>
                <input
                  id="caption-bg-color"
                  type="color"
                  value={captionSettings.backgroundColor}
                  onChange={(e) => handleCaptionChange('backgroundColor', e.target.value)}
                  className="control-color"
                />
              </div>
            </section>

            <section className="inspector-section">
              <h4>Style</h4>
              <div className="button-group icon-buttons">
                <button
                  className={`icon-button ${captionSettings.fontWeight === 'bold' ? 'active' : ''}`}
                  onClick={() => handleCaptionChange('fontWeight', captionSettings.fontWeight === 'bold' ? 'normal' : 'bold')}
                  aria-label="Bold"
                  aria-pressed={captionSettings.fontWeight === 'bold'}
                >
                  <BoldIcon size={16} />
                </button>
                <button
                  className={`icon-button ${captionSettings.fontStyle === 'italic' ? 'active' : ''}`}
                  onClick={() => handleCaptionChange('fontStyle', captionSettings.fontStyle === 'italic' ? 'normal' : 'italic')}
                  aria-label="Italic"
                  aria-pressed={captionSettings.fontStyle === 'italic'}
                >
                  <ItalicIcon size={16} />
                </button>
                <button
                  className={`icon-button ${captionSettings.textDecoration === 'underline' ? 'active' : ''}`}
                  onClick={() => handleCaptionChange('textDecoration', captionSettings.textDecoration === 'underline' ? 'none' : 'underline')}
                  aria-label="Underline"
                  aria-pressed={captionSettings.textDecoration === 'underline'}
                >
                  <UnderlineIcon size={16} />
                </button>
              </div>
              <div className="button-group icon-buttons">
                <button
                  className={`icon-button ${captionSettings.alignment === 'left' ? 'active' : ''}`}
                  onClick={() => handleCaptionChange('alignment', 'left')}
                  aria-label="Align Left"
                  aria-pressed={captionSettings.alignment === 'left'}
                >
                  <AlignLeftIcon size={16} />
                </button>
                <button
                  className={`icon-button ${captionSettings.alignment === 'center' ? 'active' : ''}`}
                  onClick={() => handleCaptionChange('alignment', 'center')}
                  aria-label="Align Center"
                  aria-pressed={captionSettings.alignment === 'center'}
                >
                  <AlignCenterIcon size={16} />
                </button>
                <button
                  className={`icon-button ${captionSettings.alignment === 'right' ? 'active' : ''}`}
                  onClick={() => handleCaptionChange('alignment', 'right')}
                  aria-label="Align Right"
                  aria-pressed={captionSettings.alignment === 'right'}
                >
                  <AlignRightIcon size={16} />
                </button>
              </div>
            </section>

            <section className="inspector-section">
              <h4>Animation</h4>
              <div className="control-row">
                <label htmlFor="caption-animation">Entrance Animation</label>
                <select
                  id="caption-animation"
                  value={captionSettings.animation}
                  onChange={(e) => handleCaptionChange('animation', e.target.value as CaptionSettings['animation'])}
                  className="control-select"
                >
                  <option value="none">None</option>
                  <option value="fade">Fade In</option>
                  <option value="slide">Slide Up</option>
                  <option value="typewriter">Typewriter</option>
                </select>
              </div>
            </section>

            <section className="inspector-section">
              <h4>Position</h4>
              <div className="control-row">
                <label htmlFor="caption-pos-x">X</label>
                <input
                  id="caption-pos-x"
                  type="range"
                  value={captionSettings.position.x}
                  onChange={(e) => handleCaptionChange('position', { ...captionSettings.position, x: readBoundedNumber(e.target.value, 0, 100, captionSettings.position.x) })}
                  min={0}
                  max={100}
                  className="control-slider"
                />
                <span className="control-value">{captionSettings.position.x}%</span>
              </div>
              <div className="control-row">
                <label htmlFor="caption-pos-y">Y</label>
                <input
                  id="caption-pos-y"
                  type="range"
                  value={captionSettings.position.y}
                  onChange={(e) => handleCaptionChange('position', { ...captionSettings.position, y: readBoundedNumber(e.target.value, 0, 100, captionSettings.position.y) })}
                  min={0}
                  max={100}
                  className="control-slider"
                />
                <span className="control-value">{captionSettings.position.y}%</span>
              </div>
            </section>
          </div>
        )}

        {/* Audio Tab */}
        {activeTab === 'audio' && (
          <div id="audio-panel" role="tabpanel" aria-labelledby="audio-tab" className="inspector-panel">
            <section className="inspector-section">
              <h4>LUFS Target</h4>
              <div
                className="button-group"
                role="radiogroup"
                aria-label="LUFS target"
                onKeyDown={(event) => {
                  if (!['ArrowLeft', 'ArrowRight'].includes(event.key)) return;
                  event.preventDefault();
                  const targets = [-14, -16, -24] as const;
                  const currentIndex = targets.indexOf(audioSettings.targetLufs);
                  const nextIndex = event.key === 'ArrowRight'
                    ? (currentIndex + 1) % targets.length
                    : (currentIndex - 1 + targets.length) % targets.length;
                  handleAudioChange('targetLufs', targets[nextIndex]);
                }}
              >
                {([-14, -16, -24] as const).map(target => (
                  <button
                    key={target}
                    type="button"
                    role="radio"
                    aria-checked={audioSettings.targetLufs === target}
                    className={`secondary-button ${audioSettings.targetLufs === target ? 'active' : ''}`}
                    onClick={() => handleAudioChange('targetLufs', target)}
                  >
                    {target} LUFS
                  </button>
                ))}
              </div>
              <button
                type="button"
                className="primary-button"
                onClick={() => handleAudioChange('normalize', true)}
              >
                Normalize to {audioSettings.targetLufs} LUFS
              </button>
            </section>
            <section className="inspector-section">
              <h4>Volume & Level</h4>
              <div className="control-row">
                <label htmlFor="audio-volume">Volume</label>
                <input
                  id="audio-volume"
                  type="range"
                  value={audioSettings.volume}
                  onChange={(e) => handleAudioChange('volume', readBoundedNumber(e.target.value, 0, 200, audioSettings.volume))}
                  min={0}
                  max={200}
                  step={1}
                  className="control-slider"
                />
                <span className="control-value">{audioSettings.volume}%</span>
              </div>
              <div
                className="audio-level-meter"
                role="meter"
                aria-label="Estimated audio level"
                aria-valuemin={0}
                aria-valuemax={100}
                aria-valuenow={audioSettings.volume}
              >
                <div className="audio-level-fill" style={{ width: `${audioSettings.volume}%` }} />
              </div>
              <div className="control-row">
                <label htmlFor="audio-speed">Speed</label>
                <input
                  id="audio-speed"
                  type="range"
                  value={audioSettings.speed}
                  onChange={(e) => handleAudioChange('speed', readBoundedNumber(e.target.value, 0.25, 4, audioSettings.speed))}
                  min={0.25}
                  max={4}
                  step={0.05}
                  className="control-slider"
                />
                <span className="control-value">{audioSettings.speed.toFixed(2)}x</span>
              </div>
            </section>

            <section className="inspector-section">
              <h4>Fade</h4>
              <div className="control-row">
                <label htmlFor="audio-fade-in">Fade In</label>
                <input
                  id="audio-fade-in"
                  type="range"
                  value={audioSettings.fadeIn}
                  onChange={(e) => handleAudioChange('fadeIn', readBoundedNumber(e.target.value, 0, 10, audioSettings.fadeIn))}
                  min={0}
                  max={10}
                  step={0.1}
                  className="control-slider"
                />
                <span className="control-value">{audioSettings.fadeIn.toFixed(1)}s</span>
              </div>
              <div className="control-row">
                <label htmlFor="audio-fade-out">Fade Out</label>
                <input
                  id="audio-fade-out"
                  type="range"
                  value={audioSettings.fadeOut}
                  onChange={(e) => handleAudioChange('fadeOut', readBoundedNumber(e.target.value, 0, 10, audioSettings.fadeOut))}
                  min={0}
                  max={10}
                  step={0.1}
                  className="control-slider"
                />
                <span className="control-value">{audioSettings.fadeOut.toFixed(1)}s</span>
              </div>
            </section>

            <section className="inspector-section">
              <h4>Enhancement</h4>
              <div className="control-row checkbox-row">
                <label>
                  <input
                    type="checkbox"
                    checked={audioSettings.noiseReduction}
                    onChange={(e) => handleAudioChange('noiseReduction', e.target.checked)}
                    className="control-checkbox"
                  />
                  <span>Noise Reduction</span>
                </label>
              </div>
              <div className="control-row checkbox-row">
                <label>
                  <input
                    type="checkbox"
                    checked={audioSettings.normalize}
                    onChange={(e) => handleAudioChange('normalize', e.target.checked)}
                    className="control-checkbox"
                  />
                  <span>Normalize Audio</span>
                </label>
              </div>
            </section>
          </div>
        )}

        {/* Brand Tab */}
        {activeTab === 'brand' && (
          <div id="brand-panel" role="tabpanel" aria-labelledby="brand-tab" className="inspector-panel">
            <section className="inspector-section">
              <h4>Logo</h4>
              <div className="control-row">
                <label htmlFor="brand-logo-url">Logo URL</label>
                <input
                  id="brand-logo-url"
                  type="url"
                  value={brandSettings.logoUrl}
                  onChange={(e) => updateBrand({ logoUrl: e.target.value })}
                  placeholder="https://example.com/logo.png"
                  className="control-input"
                />
              </div>
              <div className="control-row">
                <label htmlFor="brand-logo-position">Position</label>
                <select
                  id="brand-logo-position"
                  value={brandSettings.logoPosition}
                  onChange={(e) => updateBrand({ logoPosition: e.target.value as BrandSettings['logoPosition'] })}
                  className="control-select"
                >
                  <option value="top-left">Top Left</option>
                  <option value="top-right">Top Right</option>
                  <option value="bottom-left">Bottom Left</option>
                  <option value="bottom-right">Bottom Right</option>
                </select>
              </div>
              <div className="control-row">
                <label htmlFor="brand-logo-size">Size</label>
                <input
                  id="brand-logo-size"
                  type="range"
                  value={brandSettings.logoSize}
                  onChange={(e) => updateBrand({ logoSize: readBoundedNumber(e.target.value, 5, 50, brandSettings.logoSize) })}
                  min={5}
                  max={50}
                  className="control-slider"
                />
                <span className="control-value">{brandSettings.logoSize}%</span>
              </div>
              <div className="control-row">
                <label htmlFor="brand-logo-opacity">Opacity</label>
                <input
                  id="brand-logo-opacity"
                  type="range"
                  value={brandSettings.logoOpacity}
                  onChange={(e) => updateBrand({ logoOpacity: readBoundedNumber(e.target.value, 0, 100, brandSettings.logoOpacity) })}
                  min={0}
                  max={100}
                  className="control-slider"
                />
                <span className="control-value">{brandSettings.logoOpacity}%</span>
              </div>
            </section>

            <section className="inspector-section">
              <h4>Watermark</h4>
              <div className="control-row">
                <label htmlFor="brand-watermark">Text</label>
                <input
                  id="brand-watermark"
                  type="text"
                  value={brandSettings.watermarkText}
                  onChange={(e) => updateBrand({ watermarkText: e.target.value })}
                  placeholder="Your Brand"
                  className="control-input"
                />
              </div>
              <div className="control-row">
                <label htmlFor="brand-watermark-position">Position</label>
                <select
                  id="brand-watermark-position"
                  value={brandSettings.watermarkPosition}
                  onChange={(e) => updateBrand({ watermarkPosition: e.target.value as BrandSettings['watermarkPosition'] })}
                  className="control-select"
                >
                  <option value="top-left">Top Left</option>
                  <option value="top-right">Top Right</option>
                  <option value="bottom-left">Bottom Left</option>
                  <option value="bottom-right">Bottom Right</option>
                </select>
              </div>
            </section>

            <section className="inspector-section">
              <h4>Color Palette</h4>
              <div className="color-palette">
                {brandSettings.colorPalette.map((color, index) => (
                  <div key={index} className="color-swatch">
                    <input
                      type="color"
                      value={color}
                      onChange={(e) => {
                        const newPalette = [...brandSettings.colorPalette];
                        newPalette[index] = e.target.value;
                        updateBrand({ colorPalette: newPalette });
                      }}
                      className="color-input"
                    />
                    <button
                      className="remove-color"
                      onClick={() => {
                        const newPalette = brandSettings.colorPalette.filter((_, i) => i !== index);
                        updateBrand({ colorPalette: newPalette });
                      }}
                      aria-label="Remove color"
                    >
                      <Trash2Icon size={12} />
                    </button>
                  </div>
                ))}
                <button className="add-color" onClick={() => updateBrand({ colorPalette: [...brandSettings.colorPalette, '#3B82F6'] })}>
                  <span>+</span>
                  Add Color
                </button>
              </div>
            </section>

            <section className="inspector-section">
              <h4>Typography</h4>
              <div className="control-row">
                <label htmlFor="brand-font">Font Family</label>
                <select
                  id="brand-font"
                  value={brandSettings.fontFamily}
                  onChange={(e) => updateBrand({ fontFamily: e.target.value })}
                  className="control-select"
                >
                  {['Inter', 'Roboto', 'Open Sans', 'Montserrat', 'Poppins', 'Nunito', 'Lato', 'Oswald'].map(font => (
                    <option key={font} value={font}>{font}</option>
                  ))}
                </select>
              </div>
            </section>
          </div>
        )}

        {/* Effects Tab */}
        {activeTab === 'effects' && (
          <div id="effects-panel" role="tabpanel" aria-labelledby="effects-tab" className="inspector-panel">
            <div className="panel-header">
              <h4>Effects</h4>
              <button className="primary-button" onClick={addEffect}>
                <SparklesIcon size={16} />
                Add Effect
              </button>
            </div>

            {effectsList.length === 0 ? (
              <div className="empty-state">
                <SparklesIcon size={32} />
                <p>No effects applied</p>
                <p className="empty-hint">Click "Add Effect" to apply visual effects to this clip</p>
              </div>
            ) : (
              <div className="effects-list" role="list">
                {effectsList.map((effect, index) => (
                  <div key={index} className="effect-item" role="listitem">
                    <div className="effect-header">
                      <select
                        value={effect.type}
                        onChange={(e) => updateEffect(index, { type: e.target.value as EffectSettings['type'] })}
                        className="effect-type-select"
                      >
                        <option value="blur">Blur</option>
                        <option value="grayscale">Grayscale</option>
                        <option value="sepia">Sepia</option>
                        <option value="vignette">Vignette</option>
                        <option value="glow">Glow</option>
                        <option value="shake">Shake</option>
                        <option value="zoom">Zoom</option>
                        <option value="custom">Custom</option>
                      </select>
                      <button
                        className="icon-button danger"
                        onClick={() => removeEffect(index)}
                        aria-label="Remove effect"
                      >
                        <Trash2Icon size={14} />
                      </button>
                    </div>
                    <div className="effect-controls">
                      <div className="control-row">
                        <label>Intensity</label>
                        <input
                          type="range"
                          value={effect.intensity}
                          onChange={(e) => updateEffect(index, { intensity: readBoundedNumber(e.target.value, 0, 100, effect.intensity) })}
                          min={0}
                          max={100}
                          className="control-slider"
                        />
                        <span className="control-value">{effect.intensity}%</span>
                      </div>
                      <div className="control-row">
                        <label>Duration</label>
                        <input
                          type="number"
                          value={effect.duration}
                          onChange={(e) => updateEffect(index, { duration: readBoundedNumber(e.target.value, 0.1, 30, effect.duration) })}
                          min={0.1}
                          max={30}
                          step={0.1}
                          className="control-input small"
                        />
                        <span className="control-unit">s</span>
                      </div>
                      <div className="control-row">
                        <label>Start Time</label>
                        <input
                          type="number"
                          value={effect.startTime}
                          onChange={(e) => updateEffect(index, { startTime: readBoundedNumber(e.target.value, 0, 86400, effect.startTime) })}
                          min={0}
                          step={0.1}
                          className="control-input small"
                        />
                        <span className="control-unit">s</span>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            )}
            {activeTab === 'ai-edit' && (
              <div id="ai-edit-panel" role="tabpanel" aria-labelledby="ai-edit-tab" className="inspector-panel">
                <AIEditPanel
                  liveProviderEnabled={false}
                  onApply={operation => {
                    const typedOperation = operation as {
                      operation: string;
                      start_ms?: number | null;
                      end_ms?: number | null;
                      time_ms?: number;
                      aspect_ratio?: '9:16' | '1:1' | '16:9';
                      gain_db?: number;
                    };
                    if (selectedClip && typedOperation.operation === 'TrimRange') {
                      const durationDelta = typedOperation.start_ms ?? typedOperation.end_ms ?? 0;
                      const startTime = typedOperation.start_ms !== null && typedOperation.start_ms !== undefined
                        ? selectedClip.start_time + durationDelta / 1000
                        : selectedClip.start_time;
                      const endTime = typedOperation.end_ms !== null && typedOperation.end_ms !== undefined
                        ? Math.max(startTime + 1, selectedClip.end_time - durationDelta / 1000)
                        : selectedClip.end_time;
                      try {
                        const trimmed = trimClip(selectedClip, startTime, endTime);
                        // Push reversible action for trim
                        pushAction({
                          type: 'trim_clip',
                          description: `Trim clip ${selectedClip.name}`,
                          payload: {
                            clipId: selectedClip.id,
                            start_time: trimmed.start_time,
                            end_time: trimmed.end_time,
                            source_start_time: trimmed.source_start_time,
                            source_end_time: trimmed.source_end_time,
                          },
                          inversePayload: {
                            clipId: selectedClip.id,
                            start_time: selectedClip.start_time,
                            end_time: selectedClip.end_time,
                            source_start_time: selectedClip.source_start_time,
                            source_end_time: selectedClip.source_end_time,
                          },
                        });
                        updateClip(selectedClip.id, {
                          start_time: trimmed.start_time,
                          end_time: trimmed.end_time,
                          source_start_time: trimmed.source_start_time,
                          source_end_time: trimmed.source_end_time,
                        });
                      } catch {
                        // Invalid AI trim bounds are rejected.
                      }
                    } else if (selectedClip && typedOperation.operation === 'SplitAt' && typedOperation.time_ms !== undefined) {
                      const splitTime = typedOperation.time_ms / 1000;
                      try {
                        const [left, right] = splitClip(selectedClip, splitTime);
                        // Push reversible action for split
                        pushAction({
                          type: 'split_clip',
                          description: `Split clip ${selectedClip.name}`,
                          payload: {
                            originalClipId: selectedClip.id,
                            leftClip: left,
                            rightClip: right,
                            trackId: selectedClip.trackId,
                          },
                          inversePayload: {
                            clipId: selectedClip.id,
                            trackId: selectedClip.trackId,
                          },
                        });
                        updateClip(selectedClip.id, {
                          start_time: left.start_time,
                          end_time: left.end_time,
                          source_start_time: left.source_start_time,
                          source_end_time: left.source_end_time,
                        });
                        addClip(selectedClip.trackId, {
                          source_asset_id: right.source_asset_id,
                          name: right.name,
                          start_time: right.start_time,
                          end_time: right.end_time,
                          source_start_time: right.source_start_time,
                          source_end_time: right.source_end_time,
                          media_type: right.media_type,
                          volume: right.volume,
                          opacity: right.opacity,
                          transform: right.transform,
                          effects: right.effects,
                          crop: right.crop,
                          locked: right.locked,
                        });
                      } catch {
                        // Split invalids are rejected before mutation.
                      }
                    } else if (typedOperation.operation === 'SetAspectRatio' && draft) {
                      void updateDraft({
                        metadata: {
                          ...draft.metadata,
                          aspectRatio: typedOperation.aspect_ratio ?? draft.aspect_ratio,
                        },
                      });
                    } else if (selectedClip && typedOperation.operation === 'AdjustAudioGain') {
                      const oldVolume = selectedClip.volume;
                      const newVolume = Math.max(0, Math.min(2, selectedClip.volume * Math.pow(10, (typedOperation.gain_db ?? 0) / 20)));
                      pushAction({
                        type: 'adjust_audio_gain',
                        description: `Adjust audio gain for ${selectedClip.name}`,
                        payload: { clipId: selectedClip.id, volume: newVolume },
                        inversePayload: { clipId: selectedClip.id, volume: oldVolume },
                      });
                      updateClip(selectedClip.id, { volume: newVolume });
                    } else if (selectedClip && typedOperation.operation === 'AddBrollCue') {
                      const brollTrack = tracks.find(track => track.type === 'broll');
                      if (!brollTrack) {
                        // No B-roll track exists - reject the operation
                        console.warn('No B-roll track available for AI B-roll cue');
                        return;
                      }
                      if (typedOperation.time_ms !== undefined) {
                        const cueTime = typedOperation.time_ms / 1000;
                        const draftDuration = draft?.duration ?? 60;
                        
                        // Validate cue time is within timeline bounds
                        if (cueTime < 0 || cueTime >= draftDuration) {
                          console.warn('B-roll cue time outside timeline bounds');
                          return;
                        }
                        
                        const cueDuration = 5; // default 5 seconds
                        const cueEndTime = cueTime + 5;
                        
                        // Validate cue fits within timeline
                        if (cueEndTime > draftDuration) {
                          console.warn('B-roll cue would exceed timeline duration');
                          return;
                        }
                        
                        // Use a proper B-roll asset reference (would come from asset gallery in real implementation)
                        const brollAssetId = selectedClip.source_asset_id; // placeholder - real implementation would use asset gallery selection
                        
                        const newClip = {
                          source_asset_id: brollAssetId,
                          name: 'AI B-roll cue',
                          start_time: cueTime,
                          end_time: Math.min(cueTime + 5, draftDuration),
                          source_start_time: 0,
                          source_end_time: 5,
                          media_type: 'broll' as const,
                          volume: 1,
                          opacity: 1,
                          transform: selectedClip.transform,
                          effects: [],
                          crop: selectedClip.crop,
                          locked: false,
                          // Rights metadata for B-roll
                          metadata: {
                            broll_cue: true,
                            source_clip_id: selectedClip.id,
                            rights_verified: false,
                            attribution_required: true,
                          },
                        };
                        
                        pushAction({
                          type: 'add_broll_cue',
                          description: 'Add AI B-roll cue',
                          payload: { trackId: brollTrack.id, clip: newClip },
                          inversePayload: { clipId: newClip.id },
                        });
                        addClip(brollTrack.id, newClip);
                      }
                    }
                  }}
                />
                <BrollTrack
                  missing={tracks.some(t => t.type === 'broll' && t.clips?.some(c => c.metadata?.broll_cue))}
                  policy={brollPolicy}
                  onPolicyChange={policy => {
                    setBrollPolicy(policy);
                    if (draft) {
                      void updateDraft({
                        metadata: { ...draft.metadata, brollPolicy: policy },
                      });
                    }
                  }}
                />
              </div>
            )}
          </div>
        )}
        <div className="inspector-actions" aria-label="Inspector actions">
          <button
            type="button"
            className="secondary-button"
            onClick={() => inspectorSync.cancel()}
          >
            Cancel
          </button>
          <button
            type="button"
            className="primary-button"
            onClick={() => inspectorSync.apply()}
            disabled={!inspectorSync.isPending}
          >
            Apply
          </button>
        </div>
      </div>
    </div>
  );
}