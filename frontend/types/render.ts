// Frontend types aligned with backend render schemas (render.py)

export interface RenderValidationCheck {
  name: string;
  passed: boolean;
  expected: string;
  actual: string;
  message: string;
}

export interface RenderVariant {
  id: string;
  render_id: string;
  variant: string;
  width: number;
  height: number;
  aspect_ratio: string;
  file_path: string | null;
  storage_key: string | null;
  file_size_bytes: number | null;
  duration_ms: number | null;
  validation_passed: boolean;
  qa_details: Record<string, unknown>;
  ffmpeg_command: string | null;
  created_at: string;
  updated_at: string;
}

export interface RenderVariantDetail {
  variant: string;
  width: number;
  height: number;
  aspect_ratio: string;
  validation_passed: boolean;
  qa_details: Record<string, unknown>;
  validation_checks: RenderValidationCheck[];
  file_path: string | null;
  file_size_bytes: number | null;
  duration_ms: number | null;
}

export interface Render {
  id: string;
  draft_id: string;
  version: number;
  status: string;
  variant: string;
  file_path: string | null;
  storage_key: string | null;
  file_size_bytes: number | null;
  duration_ms: number | null;
  validation_passed: boolean;
  qa_details: Record<string, unknown>;
  ffmpeg_command: string | null;
  error_message: string | null;
  created_at: string;
  updated_at: string;
  variants: RenderVariant[];
}

export interface RenderCreate {
  variant: string;
  output_dir?: string | null;
}

export interface RenderListResponse {
  renders: Render[];
  total: number;
}

export type RenderStatus = 'queued' | 'rendering' | 'validating' | 'ready' | 'failed' | 'cancelled';

export type RenderVariantAspect = '9:16' | '1:1' | '16:9';

export interface RenderVariantPreset {
  variant: RenderVariantAspect;
  label: string;
  width: number;
  height: number;
  description: string;
}

export const RENDER_VARIANT_PRESETS: RenderVariantPreset[] = [
  {
    variant: '9:16',
    label: 'Vertical 9:16',
    width: 1080,
    height: 1920,
    description: 'Instagram Reels, Facebook Reels, YouTube Shorts',
  },
  {
    variant: '1:1',
    label: 'Square 1:1',
    width: 1080,
    height: 1080,
    description: 'Instagram posts, Facebook posts',
  },
  {
    variant: '16:9',
    label: 'Original 16:9',
    width: 1920,
    height: 1080,
    description: 'YouTube standard, desktop viewing',
  },
];
