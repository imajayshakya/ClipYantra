// Clip Studio Draft types - aligned with backend schemas

export interface Draft {
  id: string;
  workspace_id: string;
  source_video_id: string;
  candidate_id: string | null;
  name: string;
  description: string | null;
  aspect_ratio: '16:9' | '9:16' | '1:1' | '4:3' | '21:9';
  frame_rate: number;
  resolution: string;
  duration: number;
  status: 'editing' | 'saved' | 'conflict' | 'rendering' | 'exported';
  version: number;
  settings: DraftSettings;
  metadata: DraftMetadata;
  created_at: string;
  updated_at: string;
}

export interface DraftSettings {
  enable_ripple_edit: boolean;
  enable_snap: boolean;
  snap_threshold: number;
  background_color: string;
  audio_channels: number;
  audio_sample_rate: number;
  video_codec: string;
  audio_codec: string;
  bitrate: number;
}

export interface DraftMetadata {
  created_by: string | null;
  source_video_name: string;
  candidate_name: string | null;
  total_tracks: number;
  total_clips: number;
  last_saved_at: string | null;
  autosave_enabled: boolean;
  autosave_interval: number;
}

export interface DraftVersion {
  id: string;
  draft_id: string;
  version_number: number;
  name: string;
  description: string | null;
  timeline_snapshot: TimelineSnapshot;
  changes_summary: string | null;
  created_by: string;
  created_at: string;
  is_current: boolean;
}

export interface TimelineSnapshot {
  tracks: TimelineTrackSnapshot[];
  clips: TimelineClipSnapshot[];
  duration: number;
  settings: DraftSettings;
}

export interface TimelineTrackSnapshot {
  id: string;
  name: string;
  type: TrackType;
  track_index: number;
  height: number;
  is_locked: boolean;
  is_muted: boolean;
  is_solo: boolean;
  color: string;
}

export interface TimelineClipSnapshot {
  id: string;
  track_id: string;
  source_asset_id: string;
  name: string;
  start_time: number;
  end_time: number;
  source_start_time: number;
  source_end_time: number;
  media_type: ClipType;
  volume: number;
  opacity: number;
  transform: ClipTransform;
  effects: ClipEffect[];
  crop: ClipCrop;
}

export type TrackType = 'video' | 'audio' | 'captions' | 'broll' | 'effects';
export type ClipType = 'video' | 'audio' | 'caption' | 'broll' | 'effect';

export interface ClipTransform {
  position: { x: number; y: number };
  scale: { x: number; y: number };
  rotation: number;
  anchor_point: { x: number; y: number };
  opacity: number;
}

export interface ClipCrop {
  top: number;
  right: number;
  bottom: number;
  left: number;
}

export interface ClipEffect {
  id: string;
  type: string;
  name: string;
  category: string;
  params: Record<string, EffectParam>;
  enabled: boolean;
  order: number;
  keyframes: EffectKeyframe[];
}

export interface EffectParam {
  value: number | string | boolean;
  min?: number;
  max?: number;
  step?: number;
  unit?: string;
  options?: string[];
}

export interface EffectKeyframe {
  time: number;
  value: number | string | boolean;
  easing?: string;
}

export interface TimelineTrack {
  id: string;
  draft_id: string;
  name: string;
  type: TrackType;
  track_index: number;
  height: number;
  is_locked: boolean;
  is_muted: boolean;
  is_solo: boolean;
  color: string;
  clips?: TimelineClip[];
  created_at: string;
  updated_at: string;
}

export interface TimelineClip {
  id: string;
  track_id: string;
  source_asset_id: string;
  name: string;
  start_time: number;
  end_time: number;
  source_start_time: number;
  source_end_time: number;
  media_type: ClipType;
  volume: number;
  opacity: number;
  transform: ClipTransform;
  effects: ClipEffect[];
  crop: ClipCrop;
  locked: boolean;
  created_at: string;
  updated_at: string;
  thumbnailUrl?: string;
  waveformData?: number[];
  captionText?: string;
}

// API Request/Response types
export interface DraftCreate {
  workspace_id: string;
  source_video_id: string;
  candidate_id?: string;
  name: string;
  description?: string;
  aspect_ratio?: '16:9' | '9:16' | '1:1' | '4:3' | '21:9';
  frame_rate?: number;
  resolution?: string;
}

export interface DraftUpdate {
  name?: string;
  description?: string;
  status?: Draft['status'];
  settings?: Partial<DraftSettings>;
  metadata?: Partial<DraftMetadata>;
}

export interface DraftResponse {
  draft: Draft;
}

export interface DraftListResponse {
  drafts: Draft[];
  total: number;
  page: number;
  page_size: number;
}

export interface DraftVersionResponse {
  version: DraftVersion;
}

export interface DraftVersionListResponse {
  versions: DraftVersion[];
  total: number;
}

export interface RestoreVersionRequest {
  version_id: string;
}

export interface ReplaceTimelineRequest {
  tracks: Array<TimelineTrackCreate & {
    clips?: TimelineClipCreate[];
  }>;
  clips: TimelineClipCreate[];
  expected_version: number;
}

export interface TimelineTrackCreate {
  name: string;
  type: TrackType;
  track_index: number;
  height?: number;
  is_locked?: boolean;
  is_muted?: boolean;
  is_solo?: boolean;
  color?: string;
}

export interface TimelineClipCreate {
  track_id: string;
  source_asset_id: string;
  name: string;
  start_time: number;
  end_time: number;
  source_start_time: number;
  source_end_time: number;
  media_type: ClipType;
  volume?: number;
  opacity?: number;
  transform?: Partial<ClipTransform>;
  effects?: ClipEffect[];
  crop?: Partial<ClipCrop>;
  locked?: boolean;
}

export interface TrackReorderRequest {
  track_id: string;
  new_index: number;
}

export interface ClipMoveRequest {
  clip_id: string;
  new_track_id: string;
  new_start_time: number;
}

export interface AutosaveRequest {
  timeline_snapshot: TimelineSnapshot;
  expected_version: number;
}

export interface AutosaveResponse {
  saved: boolean;
  version: number;
  conflict?: boolean;
  server_snapshot?: TimelineSnapshot;
}

// Track and clip types for UI
export interface TrackUI extends TimelineTrack {
  clips: ClipUI[];
  expanded: boolean;
}

export interface ClipUI extends TimelineClip {
  // UI-specific
  selected: boolean;
  dragging: boolean;
  resizing?: 'start' | 'end';
}

// Preview types
export interface PreviewProps {
  src: string;
  poster?: string;
  currentTime: number;
  duration: number;
  isPlaying: boolean;
  onTimeUpdate: (time: number) => void;
  onPlay: () => void;
  onPause: () => void;
  onEnded: () => void;
  onLoadedMetadata: (duration: number) => void;
  onError: (error: Error) => void;
  showSafeZones?: boolean;
  showGuides?: boolean;
  aspectRatio?: '16:9' | '9:16' | '1:1';
}

// Editor state
export interface EditorState {
  draft: Draft | null;
  tracks: TrackUI[];
  selectedClipIds: string[];
  selectedTrackIds: string[];
  playheadPosition: number;
  zoomLevel: number;
  isPlaying: boolean;
  duration: number;
  saveStatus: 'saved' | 'saving' | 'unsaved' | 'conflict' | 'error';
  lastSavedAt: string | null;
  version: number;
  canUndo: boolean;
  canRedo: boolean;
}

// Undo/Redo
export interface EditorAction {
  id: string;
  type: string;
  description: string;
  timestamp: number;
  payload: unknown;
  inversePayload: unknown;
}

export interface UndoRedoState {
  past: EditorAction[];
  future: EditorAction[];
  maxHistory: number;
}