// Explicit re-exports to resolve duplicate export ambiguity (TS2308)
// Using export type for isolatedModules compliance
export type {
  // API types
  ApiResponse,
  ApiError,
  PaginatedResponse,
  HealthCheckResponse,
  // Auth
  LoginRequest,
  LoginResponse,
  RegisterRequest,
  RegisterResponse,
  RefreshTokenRequest,
  RefreshTokenResponse,
  ForgotPasswordRequest,
  ResetPasswordRequest,
  User,
  UserPreferences,
  NotificationPreferences,
  // Project
  Project,
  ProjectSettings,
  CreateProjectRequest,
  UpdateProjectRequest,
  ProjectListParams,
  // Clip
  Clip,
  ClipEffect,
  ClipTransform,
  CreateClipRequest,
  UpdateClipRequest,
  ReorderClipsRequest,
  // Media
  Media,
  MediaMetadata,
  UploadMediaRequest,
  UploadMediaResponse,
  // Transcript
  Transcript,
  TranscriptSegment,
  TranscriptWord,
  UpdateTranscriptRequest,
  // Export
  ExportSettings,
  WatermarkSettings,
  ExportJob,
  CreateExportRequest,
  // Team
  Team,
  TeamSettings,
  CreateTeamRequest,
  UpdateTeamRequest,
  TeamMember,
  InviteTeamMemberRequest,
  UpdateTeamMemberRequest,
  // Billing
  Plan,
  PlanLimits,
  Subscription,
  PaymentMethod,
  Invoice,
  // Webhook
  WebhookEvent,
  WebhookSubscription,
  // Errors
  ERROR_CODES,
  ErrorCode,
} from './api';

export * from './editor';
