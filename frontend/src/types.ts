export interface VideoMeta {
  file: string;
  fps: number;
}

export interface Point2D {
  x: number;
  y: number;
}

export interface QAStatus {
  reviewed: boolean;
  flag: "identity_uncertain" | null;
}

export interface FootballEvent {
  event_id: string;
  frame: number;
  video_time_s: number;
  team: string;
  player_jersey: number | null;
  player_role: "goalkeeper" | "outfield";
  event_group: string;
  sub_event: string;
  outcome: string;
  start: Point2D;
  related_event_ids: string[];
  qa: QAStatus;
}

export interface MatchTelemetryDocument {
  schema_version: "tm-football-1.1";
  match_id: string;
  video: VideoMeta;
  coordinate_system: {
    name: string;
    origin: string;
    x_range: [number, number];
    y_range: [number, number];
  };
  events: FootballEvent[];
}

export interface MatchMetrics {
  device?: string;
  fp16_enabled?: boolean;
  frame_stride?: number;
  frames_total?: number;
  frames_detector_ran?: number;
  duration_s?: number;
  elapsed_s?: number;
  effective_fps?: number;
  peak_vram_mib?: number | null;
  events_count?: number;
  persons_tracked?: number;
  ball_detected_frames?: number;
}

export interface MatchListItem {
  match_id: string;
  schema_version: string;
  video_file: string;
  video_fps: number;
  ingested_at: string;
  events_count: number;
  uncertain_count: number;
  metrics: MatchMetrics;
  original_video_url: string | null;
  annotated_video_url: string | null;
}

export interface MatchDetail {
  match_id: string;
  telemetry: MatchTelemetryDocument;
  summary: {
    totals: {
      events: number;
      passes_complete: number;
      passes_incomplete: number;
      shots: number;
      goals: number;
      uncertain_events: number;
    };
    teams: Record<
      string,
      {
        touches: number;
        identified_players: Record<string, number>;
        uncertain_touches: number;
        timestamps: number[];
      }
    >;
    uncertain: Array<{
      event_id: string;
      video_time_s: number;
      team: string;
      player_role: string;
      qa_flag: string | null;
    }>;
  };
  metrics: MatchMetrics;
  report: string;
  report_user_friendly?: string;
  original_video_url: string | null;
  annotated_video_url: string | null;
  training?: TrainingSummary;
}

export interface TrainingSummary {
  total_entries: number;
  added_touches: number;
  deleted_false_positives: number;
  confirmed_identities: number;
  verified_matches_count: number;
  recommended_min_touch_frames: number;
  recent_notes: Array<{
    match_id?: string | null;
    video_time_s?: number | null;
    note: string;
  }>;
}

export interface PlayerStatRow {
  team: string;
  player_jersey: number | null;
  total_touches: number;
}
