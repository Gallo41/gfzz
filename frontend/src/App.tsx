import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  AlertTriangle,
  Brain,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  Cpu,
  Crosshair,
  Database,
  Download,
  FileText,
  Gauge,
  Globe,
  ListChecks,
  Loader2,
  Pause,
  Play,
  Plus,
  RefreshCw,
  Trash2,
  Upload,
  X,
  Youtube,
} from "lucide-react";
import { PitchMap } from "./components/PitchMap";
import { TacticalReportView } from "./components/TacticalReportView";
import { Badge } from "./components/ui/badge";
import { Button } from "./components/ui/button";
import { Input } from "./components/ui/input";
import { Skeleton } from "./components/ui/skeleton";
import { VideoDropzone } from "./components/ui/video-dropzone";
import { cn, formatSeconds, teamColorHex, teamLabel } from "./lib/utils";
import type {
  FootballEvent,
  MatchDetail,
  MatchListItem,
  PlayerStatRow,
} from "./types";

type RightTab = "events" | "report" | "report-uf" | "stats";
type EventFilter = "all" | "uncertain" | "Team_A" | "Team_B";
type IngestMode = "demo" | "upload" | "youtube";

export function App() {
  const videoRef = useRef<HTMLVideoElement>(null);

  const [matches, setMatches] = useState<MatchListItem[]>([]);
  const [selectedMatchId, setSelectedMatchId] = useState<string>("");
  const [detail, setDetail] = useState<MatchDetail | null>(null);
  const [stats, setStats] = useState<PlayerStatRow[]>([]);

  const [loadingMatches, setLoadingMatches] = useState(true);
  const [loadingDetail, setLoadingDetail] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [noticeMsg, setNoticeMsg] = useState<string | null>(null);

  const [videoMode, setVideoMode] = useState<"annotated" | "original">("annotated");
  const [isPlaying, setIsPlaying] = useState(false);
  const [currentTime, setCurrentTime] = useState(0);
  const [duration, setDuration] = useState(0);
  const [playbackRate, setPlaybackRate] = useState<0.5 | 1>(1);

  const [rightTab, setRightTab] = useState<RightTab>("events");
  const [eventFilter, setEventFilter] = useState<EventFilter>("all");
  const [selectedEventId, setSelectedEventId] = useState<string | null>(null);

  // Inline QA editor state keyed by event_id
  const [jerseyDrafts, setJerseyDrafts] = useState<Record<string, string>>({});
  const [teamDrafts, setTeamDrafts] = useState<Record<string, string>>({});
  const [savingEventId, setSavingEventId] = useState<string | null>(null);
  const [deletingEventId, setDeletingEventId] = useState<string | null>(null);
  const [regeneratingReport, setRegeneratingReport] = useState(false);

  // Human-in-the-loop "Ensinar o Sistema" manual touch capture
  const [showMarkTouch, setShowMarkTouch] = useState(false);
  const [markTeam, setMarkTeam] = useState("Team_A");
  const [markJersey, setMarkJersey] = useState("");
  const [markNote, setMarkNote] = useState("");
  const [markPos, setMarkPos] = useState<{ x: number; y: number }>({ x: 0.5, y: 0.5 });
  const [savingManualTouch, setSavingManualTouch] = useState(false);

  // Inline "Analisar Vídeo" panel
  const [showIngest, setShowIngest] = useState(false);
  const [ingestMode, setIngestMode] = useState<IngestMode>("demo");
  const [ingestStride, setIngestStride] = useState<1 | 2 | 3>(2);
  const [ingestMinTouch, setIngestMinTouch] = useState(3);
  const [uploadFile, setUploadFile] = useState<File | null>(null);
  const [uploadMatchId, setUploadMatchId] = useState("meu_clipe_01");
  const [ytUrl, setYtUrl] = useState("");
  const [ytStart, setYtStart] = useState("0");
  const [ytDuration, setYtDuration] = useState("15");
  const [processingJob, setProcessingJob] = useState(false);

  const loadStats = useCallback(async () => {
    const res = await fetch("/api/stats/players");
    if (res.ok) {
      const data = await res.json();
      setStats(data.players ?? []);
    }
  }, []);

  const loadDetail = useCallback(async (matchId: string) => {
    setLoadingDetail(true);
    setErrorMsg(null);
    try {
      const res = await fetch(`/api/matches/${encodeURIComponent(matchId)}`);
      if (!res.ok) throw new Error(`Falha ao carregar partida (${res.status})`);
      const data: MatchDetail = await res.json();
      setDetail(data);
      setVideoMode(data.annotated_video_url ? "annotated" : "original");
      setCurrentTime(0);
      setDuration(data.metrics.duration_s ?? 0);
      const jDrafts: Record<string, string> = {};
      const tDrafts: Record<string, string> = {};
      for (const evt of data.telemetry.events) {
        jDrafts[evt.event_id] = evt.player_jersey !== null ? String(evt.player_jersey) : "";
        tDrafts[evt.event_id] = evt.team;
      }
      setJerseyDrafts(jDrafts);
      setTeamDrafts(tDrafts);
      setSelectedEventId(data.telemetry.events[0]?.event_id ?? null);
      if (data.training?.recommended_min_touch_frames) {
        setIngestMinTouch(data.training.recommended_min_touch_frames);
      }
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Erro ao carregar análise.");
    } finally {
      setLoadingDetail(false);
    }
  }, []);

  const loadMatches = useCallback(
    async (preferMatchId?: string) => {
      setLoadingMatches(true);
      setErrorMsg(null);
      try {
        const res = await fetch("/api/matches");
        if (!res.ok) throw new Error("API local indisponível. Verifique o servidor FastAPI.");
        const list: MatchListItem[] = await res.json();
        setMatches(list);
        const target =
          preferMatchId && list.some((m) => m.match_id === preferMatchId)
            ? preferMatchId
            : list.find((m) => m.annotated_video_url)?.match_id ?? list[0]?.match_id ?? "";
        setSelectedMatchId(target);
        if (target) {
          await Promise.all([loadDetail(target), loadStats()]);
        }
      } catch (err) {
        setErrorMsg(err instanceof Error ? err.message : "Erro ao conectar ao servidor.");
      } finally {
        setLoadingMatches(false);
      }
    },
    [loadDetail, loadStats]
  );

  useEffect(() => {
    void loadMatches();
  }, [loadMatches]);

  // Sync playback rate
  useEffect(() => {
    if (videoRef.current) {
      videoRef.current.playbackRate = playbackRate;
    }
  }, [playbackRate, detail, videoMode]);

  const activeVideoUrl = useMemo(() => {
    if (!detail) return null;
    if (videoMode === "annotated" && detail.annotated_video_url) {
      return detail.annotated_video_url;
    }
    return detail.original_video_url ?? detail.annotated_video_url;
  }, [detail, videoMode]);

  const seekTo = useCallback((seconds: number) => {
    const v = videoRef.current;
    if (!v) return;
    const target = Math.max(0, Math.min(v.duration || seconds, seconds));
    v.currentTime = target;
    setCurrentTime(target);
  }, []);

  const stepFrame = useCallback(
    (delta: number) => {
      const v = videoRef.current;
      if (!v) return;
      const fps = detail?.telemetry.video.fps || 25;
      v.pause();
      seekTo(v.currentTime + delta / fps);
    },
    [detail, seekTo]
  );

  const togglePlay = useCallback(() => {
    const v = videoRef.current;
    if (!v) return;
    if (v.paused) {
      void v.play();
    } else {
      v.pause();
    }
  }, []);

  const openMarkTouchAtCurrentTime = useCallback(() => {
    const v = videoRef.current;
    if (v && !v.paused) {
      v.pause();
    }
    if (v) {
      setCurrentTime(v.currentTime);
    }
    setShowMarkTouch(true);
    setErrorMsg(null);
  }, []);

  // Keyboard shortcuts (zero animation on key presses)
  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      const tag = (e.target as HTMLElement | null)?.tagName;
      if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return;
      if (e.key === " ") {
        e.preventDefault();
        togglePlay();
      } else if (e.key === "[") {
        e.preventDefault();
        stepFrame(-1);
      } else if (e.key === "]") {
        e.preventDefault();
        stepFrame(1);
      } else if ((e.key === "t" || e.key === "T") && detail) {
        e.preventDefault();
        openMarkTouchAtCurrentTime();
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [detail, openMarkTouchAtCurrentTime, stepFrame, togglePlay]);

  const handleSelectEvent = (evt: FootballEvent) => {
    setSelectedEventId(evt.event_id);
    seekTo(evt.video_time_s);
  };

  const handleConfirmQA = async (evt: FootballEvent) => {
    if (!detail) return;
    const rawJersey = (jerseyDrafts[evt.event_id] ?? "").trim();
    const parsedJersey = rawJersey === "" ? null : Number(rawJersey);
    if (parsedJersey !== null && (!Number.isInteger(parsedJersey) || parsedJersey < 1 || parsedJersey > 99)) {
      setErrorMsg("Informe um número de camisa válido entre 1 e 99 (ou deixe em branco para manter incerto).");
      return;
    }

    setSavingEventId(evt.event_id);
    setErrorMsg(null);
    setNoticeMsg(null);
    try {
      const res = await fetch(
        `/api/matches/${encodeURIComponent(detail.match_id)}/events/${encodeURIComponent(evt.event_id)}`,
        {
          method: "PATCH",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            player_jersey: parsedJersey,
            team: teamDrafts[evt.event_id] ?? evt.team,
            reviewed: true,
          }),
        }
      );
      if (!res.ok) throw new Error("Não foi possível salvar revisão QA.");
      const data = await res.json();
      setDetail((prev) => {
        if (!prev) return prev;
        return {
          ...prev,
          telemetry: {
            ...prev.telemetry,
            events: prev.telemetry.events.map((item) =>
              item.event_id === evt.event_id ? data.event : item
            ),
          },
          summary: data.summary,
          report: data.report,
          report_user_friendly: data.report_user_friendly ?? prev.report_user_friendly,
          training: data.training ?? prev.training,
        };
      });
      if (data.training?.recommended_min_touch_frames) {
        setIngestMinTouch(data.training.recommended_min_touch_frames);
      }
      await loadStats();
      setNoticeMsg(
        parsedJersey !== null
          ? `Evento ${evt.event_id} confirmado como camisa #${parsedJersey} no JSON e SQLite.`
          : `Evento ${evt.event_id} marcado como revisado (identidade incerta).`
      );
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Erro ao salvar QA.");
    } finally {
      setSavingEventId(null);
    }
  };

  const handleSaveManualTouch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!detail) return;
    const rawJersey = markJersey.trim();
    const parsedJersey = rawJersey === "" ? null : Number(rawJersey);
    if (
      parsedJersey !== null &&
      (!Number.isInteger(parsedJersey) || parsedJersey < 1 || parsedJersey > 99)
    ) {
      setErrorMsg("Informe um número de camisa válido entre 1 e 99 (ou deixe em branco).");
      return;
    }
    setSavingManualTouch(true);
    setErrorMsg(null);
    setNoticeMsg(null);
    try {
      const role = markTeam === "Goalkeeper" ? "goalkeeper" : "outfield";
      const res = await fetch(`/api/matches/${encodeURIComponent(detail.match_id)}/events`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          video_time_s: Number(currentTime.toFixed(3)),
          team: markTeam,
          player_jersey: parsedJersey,
          player_role: role,
          x: Number(markPos.x.toFixed(4)),
          y: Number(markPos.y.toFixed(4)),
          note: markNote.trim() || null,
        }),
      });
      if (!res.ok) {
        const errBody = await res.json().catch(() => ({}));
        throw new Error(errBody.detail || "Não foi possível salvar toque manual.");
      }
      const data = await res.json();
      setDetail((prev) =>
        prev
          ? {
              ...prev,
              telemetry: data.telemetry,
              summary: data.summary,
              report: data.report,
              report_user_friendly: data.report_user_friendly ?? prev.report_user_friendly,
              training: data.training ?? prev.training,
            }
          : prev
      );
      const jDrafts: Record<string, string> = {};
      const tDrafts: Record<string, string> = {};
      for (const item of (data.telemetry?.events ?? []) as FootballEvent[]) {
        jDrafts[item.event_id] = item.player_jersey !== null ? String(item.player_jersey) : "";
        tDrafts[item.event_id] = item.team;
      }
      setJerseyDrafts(jDrafts);
      setTeamDrafts(tDrafts);
      setSelectedEventId(data.event?.event_id ?? null);
      if (data.training?.recommended_min_touch_frames) {
        setIngestMinTouch(data.training.recommended_min_touch_frames);
      }
      setMarkJersey("");
      setMarkNote("");
      setShowMarkTouch(false);
      await loadStats();
      setNoticeMsg(
        `Toque manual em ${formatSeconds(data.event.video_time_s)} salvo e registrado na memória de treino.`
      );
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Erro ao salvar toque manual.");
    } finally {
      setSavingManualTouch(false);
    }
  };

  const handleDeleteEvent = async (evt: FootballEvent) => {
    if (!detail) return;
    setDeletingEventId(evt.event_id);
    setErrorMsg(null);
    setNoticeMsg(null);
    try {
      const res = await fetch(
        `/api/matches/${encodeURIComponent(detail.match_id)}/events/${encodeURIComponent(evt.event_id)}`,
        { method: "DELETE" }
      );
      if (!res.ok) throw new Error("Não foi possível remover o evento.");
      const data = await res.json();
      setDetail((prev) =>
        prev
          ? {
              ...prev,
              telemetry: data.telemetry,
              summary: data.summary,
              report: data.report,
              report_user_friendly: data.report_user_friendly ?? prev.report_user_friendly,
              training: data.training ?? prev.training,
            }
          : prev
      );
      if (selectedEventId === evt.event_id) {
        setSelectedEventId(data.telemetry?.events?.[0]?.event_id ?? null);
      }
      if (data.training?.recommended_min_touch_frames) {
        setIngestMinTouch(data.training.recommended_min_touch_frames);
      }
      await loadStats();
      setNoticeMsg("Falso positivo removido e registrado na memória de treino.");
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Erro ao remover evento.");
    } finally {
      setDeletingEventId(null);
    }
  };

  const handleRegenerateReport = async (useLlm: boolean) => {
    if (!detail) return;
    setRegeneratingReport(true);
    setErrorMsg(null);
    setNoticeMsg(null);
    try {
      const res = await fetch(`/api/matches/${encodeURIComponent(detail.match_id)}/report`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ use_llm: useLlm }),
      });
      if (!res.ok) throw new Error("Falha ao regerar relatório UEFA Pro.");
      const data = await res.json();
      setDetail((prev) => (prev ? { ...prev, report: data.report, summary: data.summary } : prev));
      setNoticeMsg(
        useLlm
          ? "Relatório regerado via OmniRoute (com fallback determinístico se offline ou fora do JSON)."
          : "Relatório determinístico UEFA Pro atualizado."
      );
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Erro ao regerar relatório.");
    } finally {
      setRegeneratingReport(false);
    }
  };

  const handleRegenerateReportUF = async (useLlm: boolean) => {
    if (!detail) return;
    setRegeneratingReport(true);
    setErrorMsg(null);
    setNoticeMsg(null);
    try {
      const res = await fetch(`/api/matches/${encodeURIComponent(detail.match_id)}/report/user-friendly`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ use_llm: useLlm }),
      });
      if (!res.ok) throw new Error("Falha ao gerar relatório para usuário.");
      const data = await res.json();
      setDetail((prev) => (prev ? { ...prev, report_user_friendly: data.report } : prev));
      setNoticeMsg(
        "Resumo para usuário gerado e atualizado na visualização."
      );
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Erro ao gerar relatório para usuário.");
    } finally {
      setRegeneratingReport(false);
    }
  };

  const handleRunIngest = async (e: React.FormEvent) => {
    e.preventDefault();
    setProcessingJob(true);
    setErrorMsg(null);
    setNoticeMsg(null);
    try {
      let res: Response;
      if (ingestMode === "demo") {
        res = await fetch("/api/analyze/demo", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            match_id: "real_broadcast_sample",
            frame_stride: ingestStride,
            min_touch_frames: ingestMinTouch,
          }),
        });
      } else if (ingestMode === "upload") {
        if (!uploadFile) {
          throw new Error("Selecione um arquivo .mp4 antes de analisar.");
        }
        const form = new FormData();
        form.append("file", uploadFile);
        form.append("match_id", uploadMatchId.trim() || "meu_clipe");
        form.append("frame_stride", String(ingestStride));
        form.append("min_touch_frames", String(ingestMinTouch));
        res = await fetch("/api/analyze/upload", { method: "POST", body: form });
      } else {
        if (!ytUrl.trim()) throw new Error("Cole um link válido do YouTube.");
        res = await fetch("/api/analyze/youtube", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            url: ytUrl.trim(),
            match_id: uploadMatchId.trim() || "youtube_clip",
            start_s: Number(ytStart) || 0,
            duration_s: Math.min(15, Math.max(2, Number(ytDuration) || 8)),
            frame_stride: ingestStride,
            min_touch_frames: ingestMinTouch,
          }),
        });
      }

      if (!res.ok) {
        const errBody = await res.json().catch(() => ({}));
        throw new Error(errBody.detail || `Erro ao processar vídeo (${res.status}).`);
      }
      const result: MatchDetail = await res.json();
      setShowIngest(false);
      await loadMatches(result.match_id);
      setNoticeMsg(
        `Análise concluída (${result.metrics.effective_fps ?? 0} FPS · ${result.metrics.events_count ?? 0} toque(s) · ${result.metrics.duration_s ?? 0}s de vídeo).`
      );
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Erro ao processar vídeo.");
    } finally {
      setProcessingJob(false);
    }
  };

  const filteredEvents = useMemo(() => {
    const all = detail?.telemetry.events ?? [];
    return all.filter((evt) => {
      if (eventFilter === "uncertain") {
        return evt.player_jersey === null || evt.qa.flag === "identity_uncertain";
      }
      if (eventFilter === "Team_A") return evt.team === "Team_A";
      if (eventFilter === "Team_B") return evt.team === "Team_B";
      return true;
    });
  }, [detail, eventFilter]);

  const uncertainCount = detail?.summary.totals.uncertain_events ?? 0;

  return (
    <div className="min-h-screen bg-[#0B0E11] text-[#E6ECF2] flex flex-col">
      {/* Operational header */}
      <header className="sticky top-0 z-20 bg-[#0D1116] border-b border-[#1F2630] px-4 lg:px-6 h-14 flex items-center justify-between gap-4">
        <div className="flex items-center gap-3 min-w-0">
          <div className="h-8 w-8 rounded-lg bg-[#0F2A1A] border border-[#1E5634] flex items-center justify-center shrink-0">
            <svg viewBox="0 0 24 24" className="h-4.5 w-4.5 text-[#22C55E]" aria-hidden="true">
              <rect x="2.5" y="4.5" width="19" height="15" rx="2" fill="none" stroke="currentColor" strokeWidth="1.75" />
              <line x1="12" y1="4.5" x2="12" y2="19.5" stroke="currentColor" strokeWidth="1.5" />
              <circle cx="12" cy="12" r="3" fill="none" stroke="currentColor" strokeWidth="1.5" />
            </svg>
          </div>
          <h1 className="text-[15px] font-semibold tracking-[-0.02em] text-[#F1F5F9] whitespace-nowrap">
            GFZ Scout Studio
          </h1>

          {matches.length > 0 && (
            <select
              aria-label="Selecionar partida ou clipe analisado"
              value={selectedMatchId}
              onChange={(e) => {
                const next = e.target.value;
                setSelectedMatchId(next);
                void loadDetail(next);
              }}
              className="ml-2 h-8 max-w-[240px] rounded-md bg-[#12161B] border border-[#2A3442] px-2.5 text-xs font-medium text-[#E6ECF2] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#22C55E]/70"
            >
              {matches.map((m) => (
                <option key={m.match_id} value={m.match_id}>
                  {m.match_id} ({m.events_count} ev.)
                </option>
              ))}
            </select>
          )}
        </div>

        <div className="flex items-center gap-3 shrink-0">
          {detail?.metrics && (
            <div className="hidden xl:flex items-center gap-3 text-xs text-[#9AA7B8] tabular-nums pr-2 border-r border-[#1F2630]">
              <span className="inline-flex items-center gap-1.5">
                <Cpu className="h-3.5 w-3.5 text-[#22C55E]" strokeWidth={1.75} aria-hidden="true" />
                {(detail.metrics.device ?? "gpu").toUpperCase()}
                {detail.metrics.fp16_enabled ? " FP16" : ""}
              </span>
              <span className="inline-flex items-center gap-1.5">
                <Gauge className="h-3.5 w-3.5 text-[#38BDF8]" strokeWidth={1.75} aria-hidden="true" />
                {detail.metrics.effective_fps ?? 0}&nbsp;FPS
              </span>
              {detail.metrics.peak_vram_mib != null && (
                <span>{detail.metrics.peak_vram_mib}&nbsp;MiB</span>
              )}
              <span>stride&nbsp;{detail.metrics.frame_stride ?? 1}×</span>
            </div>
          )}

          <Button
            variant={showIngest ? "outline" : "default"}
            size="sm"
            className={showIngest ? "text-[#F1F5F9] border-[#334155] hover:bg-[#171C23]" : undefined}
            onClick={() => setShowIngest((v) => !v)}
          >
            {showIngest ? (
              <>
                <X className="h-3.5 w-3.5" aria-hidden="true" />
                Fechar
              </>
            ) : (
              <>
                <Upload className="h-3.5 w-3.5" aria-hidden="true" />
                Analisar Vídeo
              </>
            )}
          </Button>
        </div>
      </header>

      <main className="flex-1 w-full max-w-[1600px] mx-auto p-4 lg:p-5 space-y-4">
        {/* Inline feedback messages */}
        {errorMsg && (
          <div
            role="alert"
            className="rounded-lg bg-[#2A1416] border border-[#6E262A] px-3.5 py-2.5 text-sm text-[#FCA5A5] flex items-center justify-between gap-3"
          >
            <span className="inline-flex items-center gap-2 min-w-0">
              <AlertTriangle className="h-4 w-4 shrink-0" aria-hidden="true" />
              <span className="truncate">{errorMsg}</span>
            </span>
            <button
              type="button"
              aria-label="Dispensar erro"
              onClick={() => setErrorMsg(null)}
              className="text-[#FCA5A5] hover:text-white cursor-pointer"
            >
              <X className="h-4 w-4" />
            </button>
          </div>
        )}
        {noticeMsg && (
          <div
            role="status"
            aria-live="polite"
            className="rounded-lg bg-[#0F261A] border border-[#1E5634] px-3.5 py-2.5 text-sm text-[#86EFAC] flex items-center justify-between gap-3"
          >
            <span className="inline-flex items-center gap-2 min-w-0">
              <CheckCircle2 className="h-4 w-4 shrink-0" aria-hidden="true" />
              <span className="truncate">{noticeMsg}</span>
            </span>
            <button
              type="button"
              aria-label="Dispensar aviso"
              onClick={() => setNoticeMsg(null)}
              className="text-[#86EFAC] hover:text-white cursor-pointer"
            >
              <X className="h-4 w-4" />
            </button>
          </div>
        )}

        {/* Inline analyze drawer */}
        {showIngest && (
          <section
            aria-label="Analisar novo clipe de vídeo"
            className="rounded-xl bg-[#12161B] border border-[#252F3D] p-4"
          >
            <form onSubmit={handleRunIngest} className="space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <h2 className="text-sm font-semibold text-[#F1F5F9]">
                  Nova Análise Local (RF-DETR-nano + ByteTrack)
                </h2>
                <div className="inline-flex rounded-lg bg-[#0B0E11] border border-[#1F2630] p-0.5">
                  {(
                    [
                      ["demo", "Reprocessar Demo Real"],
                      ["upload", "Enviar .mp4"],
                      ["youtube", "Link YouTube"],
                    ] as const
                  ).map(([mode, label]) => (
                    <button
                      key={mode}
                      type="button"
                      onClick={() => setIngestMode(mode)}
                      className={cn(
                        "px-3 py-1.5 text-xs font-medium rounded-md cursor-pointer transition-[background-color,color] duration-150",
                        ingestMode === mode
                          ? "bg-[#1C2430] text-[#F1F5F9]"
                          : "text-[#9AA7B8] hover:text-[#E6ECF2]"
                      )}
                    >
                      {mode === "youtube" && (
                        <Youtube className="inline h-3.5 w-3.5 mr-1 -mt-0.5" aria-hidden="true" />
                      )}
                      {label}
                    </button>
                  ))}
                </div>
              </div>

              {ingestMode === "upload" && (
                <div className="grid grid-cols-1 md:grid-cols-3 gap-3 items-center">
                  <div className="md:col-span-2">
                    <VideoDropzone
                      file={uploadFile}
                      onFileSelect={setUploadFile}
                      disabled={processingJob}
                    />
                  </div>
                  <div className="space-y-1">
                    <label htmlFor="match-id-input" className="text-xs text-[#9AA7B8]">
                      Nome / ID do clipe
                    </label>
                    <Input
                      id="match-id-input"
                      value={uploadMatchId}
                      onChange={(e) => setUploadMatchId(e.target.value)}
                      placeholder="ex: palmeiras_sub20…"
                      spellCheck={false}
                      autoComplete="off"
                    />
                  </div>
                </div>
              )}

                  {ingestMode === "youtube" && (
                <div className="grid grid-cols-1 md:grid-cols-4 gap-3">
                  <div className="md:col-span-2 space-y-1">
                    <label htmlFor="yt-url" className="text-xs text-[#9AA7B8]">
                      URL do vídeo no YouTube
                    </label>
                    <Input
                      id="yt-url"
                      type="url"
                      value={ytUrl}
                      onChange={(e) => setYtUrl(e.target.value)}
                      placeholder="https://www.youtube.com/watch?v=…"
                      spellCheck={false}
                    />
                  </div>
                  <div className="space-y-1">
                    <label htmlFor="yt-start" className="text-xs text-[#9AA7B8]">
                      Início (s)
                    </label>
                    <Input
                      id="yt-start"
                      type="number"
                      min="0"
                      value={ytStart}
                      onChange={(e) => setYtStart(e.target.value)}
                    />
                  </div>
                  <div className="space-y-1">
                    <label htmlFor="yt-duration" className="text-xs text-[#9AA7B8]">
                      Duração (máx. 15s, sistema processa até 15s)
                    </label>
                    <Input
                      id="yt-duration"
                      type="number"
                      min="2"
                      max="15"
                      value={ytDuration}
                      onChange={(e) => setYtDuration(e.target.value)}
                    />
                    <p className="text-xs text-[#6F7C8D] ml-2">Limite: 15s para processamento</p>
                  </div>
                </div>
              )}

              <div className="flex flex-wrap items-end justify-between gap-4 pt-1 border-t border-[#1F2630]">
                <div className="flex flex-wrap items-center gap-4">
                  <div className="space-y-1">
                    <span className="block text-xs text-[#9AA7B8]">
                      Economia GPU (<code className="font-mono text-[#CBD5E1]">frame_stride</code>)
                    </span>
                    <div className="inline-flex rounded-md bg-[#0B0E11] border border-[#1F2630] p-0.5">
                      {([1, 2, 3] as const).map((s) => (
                        <button
                          key={s}
                          type="button"
                          onClick={() => setIngestStride(s)}
                          className={cn(
                            "px-2.5 py-1 text-xs rounded tabular-nums cursor-pointer",
                            ingestStride === s
                              ? "bg-[#1A2D22] text-[#4ADE80] font-medium"
                              : "text-[#9AA7B8] hover:text-[#E6ECF2]"
                          )}
                        >
                          {s}×
                        </button>
                      ))}
                    </div>
                  </div>
                  <div className="space-y-1 w-36">
                    <label htmlFor="min-touch" className="block text-xs text-[#9AA7B8]">
                      Frames p/ toque
                    </label>
                    <Input
                      id="min-touch"
                      type="number"
                      min={1}
                      max={10}
                      value={ingestMinTouch}
                      onChange={(e) => setIngestMinTouch(Number(e.target.value) || 3)}
                    />
                  </div>
                </div>

                <Button type="submit" variant="default" disabled={processingJob}>
                  {processingJob ? (
                    <>
                      <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
                      Processando na GPU…
                    </>
                  ) : (
                    <>
                      <Play className="h-4 w-4" aria-hidden="true" />
                      Executar Pipeline
                    </>
                  )}
                </Button>
              </div>
            </form>
          </section>
        )}

        {/* Loading skeleton */}
        {(loadingMatches || loadingDetail) && !detail && (
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
            <div className="lg:col-span-7 xl:col-span-8 space-y-3">
              <Skeleton className="aspect-video w-full rounded-xl" />
              <Skeleton className="h-14 w-full rounded-xl" />
              <Skeleton className="h-48 w-full rounded-xl" />
            </div>
            <div className="lg:col-span-5 xl:col-span-4 space-y-3">
              <Skeleton className="h-[520px] w-full rounded-xl" />
            </div>
          </div>
        )}

        {/* Empty state */}
        {!loadingMatches && matches.length === 0 && (
          <div className="rounded-xl bg-[#12161B] border border-[#1F2630] p-10 text-center space-y-3">
            <h2 className="text-base font-semibold text-[#F1F5F9]">
              Nenhum clipe analisado ainda
            </h2>
            <p className="text-sm text-[#9AA7B8] max-w-md mx-auto">
              Clique em “Analisar Vídeo” acima para enviar um <code className="font-mono text-[#CBD5E1]">.mp4</code> curto ou processar o clipe real de demonstração.
            </p>
            <Button variant="default" onClick={() => setShowIngest(true)}>
              <Upload className="h-4 w-4" aria-hidden="true" />
              Analisar Primeiro Clipe
            </Button>
          </div>
        )}

        {/* Main workspace */}
        {detail && (
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-4 items-start">
            {/* Left column: Monitor + Timeline + 2D Pitch */}
            <section className="lg:col-span-7 xl:col-span-8 space-y-3 min-w-0">
              <div className="rounded-xl bg-[#12161B] border border-[#1F2630] overflow-hidden">
                {/* Monitor toolbar */}
                <div className="px-3.5 py-2.5 border-b border-[#1F2630] flex flex-wrap items-center justify-between gap-2">
                  <div className="inline-flex rounded-md bg-[#0B0E11] border border-[#1F2630] p-0.5">
                    <button
                      type="button"
                      onClick={() => setVideoMode("annotated")}
                      disabled={!detail.annotated_video_url}
                      className={cn(
                        "px-2.5 py-1 text-xs font-medium rounded cursor-pointer transition-[background-color,color] duration-150 disabled:opacity-40",
                        videoMode === "annotated"
                          ? "bg-[#1A2D22] text-[#4ADE80]"
                          : "text-[#9AA7B8] hover:text-[#E6ECF2]"
                      )}
                    >
                      Visão IA (Boxes &amp; Times)
                    </button>
                    <button
                      type="button"
                      onClick={() => setVideoMode("original")}
                      disabled={!detail.original_video_url}
                      className={cn(
                        "px-2.5 py-1 text-xs font-medium rounded cursor-pointer transition-[background-color,color] duration-150 disabled:opacity-40",
                        videoMode === "original"
                          ? "bg-[#1D2531] text-[#F1F5F9]"
                          : "text-[#9AA7B8] hover:text-[#E6ECF2]"
                      )}
                    >
                      Vídeo Original
                    </button>
                  </div>

                  <div className="flex items-center gap-2 text-xs text-[#9AA7B8] tabular-nums">
                    <Badge variant="neutral">
                      {detail.metrics.persons_tracked ?? 0} rastreados
                    </Badge>
                    <Badge variant="neutral">
                      bola em {detail.metrics.ball_detected_frames ?? 0}/{detail.metrics.frames_total ?? 0} fr.
                    </Badge>
                  </div>
                </div>

                {/* Video viewport */}
                <div className="relative bg-[#07090B] aspect-video flex items-center justify-center">
                  {activeVideoUrl ? (
                    <>
                      <video
                        key={activeVideoUrl}
                        ref={videoRef}
                        src={activeVideoUrl}
                        className={cn(
                          "w-full h-full object-contain",
                          showMarkTouch && "cursor-crosshair"
                        )}
                        playsInline
                        preload="metadata"
                        onLoadedMetadata={(e) => {
                          const v = e.currentTarget;
                          if (Number.isFinite(v.duration) && v.duration > 0) setDuration(v.duration);
                        }}
                        onTimeUpdate={(e) => setCurrentTime(e.currentTarget.currentTime)}
                        onPlay={() => setIsPlaying(true)}
                        onPause={() => setIsPlaying(false)}
                        onClick={(e) => {
                          if (showMarkTouch) {
                            const rect = e.currentTarget.getBoundingClientRect();
                            if (rect.width > 0 && rect.height > 0) {
                              const nx = Math.max(0, Math.min(1, (e.clientX - rect.left) / rect.width));
                              const ny = Math.max(0, Math.min(1, (e.clientY - rect.top) / rect.height));
                              setMarkPos({ x: nx, y: ny });
                            }
                            return;
                          }
                          togglePlay();
                        }}
                      />
                      {showMarkTouch && (
                        <>
                          <div className="pointer-events-none absolute top-2.5 left-2.5 px-2 py-1 rounded-md bg-[#0B0E11]/85 border border-[#22C55E]/50 text-[11px] font-medium text-[#4ADE80] inline-flex items-center gap-1.5">
                            <Crosshair className="h-3.5 w-3.5" aria-hidden="true" />
                            Clique no vídeo para marcar a posição
                          </div>
                          <div
                            className="pointer-events-none absolute -translate-x-1/2 -translate-y-1/2 h-5 w-5 rounded-full border-2 border-[#4ADE80] bg-[#22C55E]/20"
                            style={{ left: `${markPos.x * 100}%`, top: `${markPos.y * 100}%` }}
                            aria-hidden="true"
                          >
                            <span className="absolute left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2 h-1.5 w-1.5 rounded-full bg-[#4ADE80]" />
                          </div>
                        </>
                      )}
                    </>
                  ) : (
                    <div className="text-center space-y-2 p-6">
                      <p className="text-sm font-medium text-[#CBD5E1]">
                        Vídeo não disponível para esta entrada de exemplo
                      </p>
                      <p className="text-xs text-[#9AA7B8]">
                        Selecione <code className="font-mono text-[#CBD5E1]">real_broadcast_sample</code> no menu superior para assistir à detecção em vídeo real.
                      </p>
                    </div>
                  )}
                </div>

                {/* Transport controls + timeline */}
                <div className="px-3.5 py-3 border-t border-[#1F2630] space-y-2.5">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-1.5">
                      <Button
                        variant="secondary"
                        size="icon"
                        onClick={togglePlay}
                        aria-label={isPlaying ? "Pausar vídeo" : "Reproduzir vídeo"}
                        disabled={!activeVideoUrl}
                      >
                        {isPlaying ? (
                          <Pause className="h-4 w-4" aria-hidden="true" />
                        ) : (
                          <Play className="h-4 w-4" aria-hidden="true" />
                        )}
                      </Button>
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => stepFrame(-1)}
                        disabled={!activeVideoUrl}
                        aria-label="Voltar um frame"
                      >
                        <ChevronLeft className="h-3.5 w-3.5" aria-hidden="true" />
                        -1f
                      </Button>
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => stepFrame(1)}
                        disabled={!activeVideoUrl}
                        aria-label="Avançar um frame"
                      >
                        +1f
                        <ChevronRight className="h-3.5 w-3.5" aria-hidden="true" />
                      </Button>
                      <span className="ml-2 font-mono text-xs text-[#E6ECF2] tabular-nums">
                        {formatSeconds(currentTime)}{" "}
                        <span className="text-[#6F7C8D]">/ {formatSeconds(duration)}</span>
                      </span>
                    </div>

                    <div className="flex items-center gap-1.5 text-xs">
                      <Button
                        type="button"
                        size="sm"
                        variant={showMarkTouch ? "default" : "outline"}
                        disabled={!activeVideoUrl}
                        onClick={() =>
                          showMarkTouch ? setShowMarkTouch(false) : openMarkTouchAtCurrentTime()
                        }
                        className="mr-1"
                      >
                        <Plus className="h-3.5 w-3.5" aria-hidden="true" />
                        Marcar Toque Aqui (T)
                      </Button>
                      <span className="text-[#6F7C8D] hidden sm:inline mr-1">
                        Espaço play · [ ] frame · T toque
                      </span>
                      {([0.5, 1] as const).map((rate) => (
                        <button
                          key={rate}
                          type="button"
                          onClick={() => setPlaybackRate(rate)}
                          className={cn(
                            "px-2 py-1 rounded border text-[11px] font-medium tabular-nums cursor-pointer",
                            playbackRate === rate
                              ? "bg-[#1C2430] border-[#334155] text-[#F1F5F9]"
                              : "bg-transparent border-[#1F2630] text-[#9AA7B8] hover:text-[#E6ECF2]"
                          )}
                        >
                          {rate}×
                        </button>
                      ))}
                    </div>
                  </div>

                  {/* Inline Human-in-the-Loop manual touch capture strip */}
                  {showMarkTouch && (
                    <form
                      onSubmit={handleSaveManualTouch}
                      className="rounded-lg bg-[#0E1216] border border-[#22C55E]/40 p-2.5 flex flex-wrap items-center gap-2"
                    >
                      <div className="flex items-center gap-1.5 text-[11px] text-[#9AA7B8] font-mono tabular-nums mr-1">
                        <span className="text-[#4ADE80] font-semibold">
                          {formatSeconds(currentTime)}
                        </span>
                        <span>
                          ({markPos.x.toFixed(2)}, {markPos.y.toFixed(2)})
                        </span>
                      </div>
                      <select
                        aria-label="Time do toque manual"
                        value={markTeam}
                        onChange={(e) => setMarkTeam(e.target.value)}
                        className="h-8 rounded-md bg-[#12161B] border border-[#2A3442] px-2 text-xs text-[#E6ECF2]"
                      >
                        <option value="Team_A">Time A</option>
                        <option value="Team_B">Time B</option>
                        <option value="Goalkeeper">Goleiro</option>
                      </select>
                      <Input
                        type="number"
                        min={1}
                        max={99}
                        aria-label="Camisa do toque manual"
                        placeholder="Nº camisa…"
                        value={markJersey}
                        onChange={(e) => setMarkJersey(e.target.value)}
                        className="w-24"
                      />
                      <Input
                        type="text"
                        maxLength={280}
                        aria-label="Observação tática para a IA"
                        placeholder="Observação tática p/ IA (ex.: passe vertical)…"
                        value={markNote}
                        onChange={(e) => setMarkNote(e.target.value)}
                        className="flex-1 min-w-[180px]"
                      />
                      <Button type="submit" size="sm" variant="default" disabled={savingManualTouch}>
                        {savingManualTouch ? (
                          <Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden="true" />
                        ) : (
                          "Salvar Toque"
                        )}
                      </Button>
                      <Button
                        type="button"
                        size="icon"
                        variant="ghost"
                        aria-label="Cancelar marcação manual"
                        onClick={() => setShowMarkTouch(false)}
                      >
                        <X className="h-3.5 w-3.5" aria-hidden="true" />
                      </Button>
                    </form>
                  )}

                  {/* Interactive event timeline */}
                  <div className="relative pt-2 pb-1">
                    <div
                      role="slider"
                      tabIndex={0}
                      aria-label="Linha do tempo do vídeo"
                      aria-valuemin={0}
                      aria-valuemax={duration || 1}
                      aria-valuenow={currentTime}
                      onClick={(e) => {
                        if (!duration) return;
                        const rect = e.currentTarget.getBoundingClientRect();
                        const ratio = (e.clientX - rect.left) / rect.width;
                        seekTo(ratio * duration);
                      }}
                      className="relative h-2.5 rounded-full bg-[#1B222C] cursor-pointer overflow-visible"
                    >
                      <div
                        className="absolute inset-y-0 left-0 rounded-full bg-[#22C55E]/70"
                        style={{
                          width: duration > 0 ? `${Math.min(100, (currentTime / duration) * 100)}%` : "0%",
                        }}
                      />
                      {duration > 0 &&
                        detail.telemetry.events.map((evt) => {
                          const leftPct = Math.max(0, Math.min(100, (evt.video_time_s / duration) * 100));
                          const isSelected = evt.event_id === selectedEventId;
                          const isUncertain =
                            evt.player_jersey === null || evt.qa.flag === "identity_uncertain";
                          return (
                            <button
                              key={evt.event_id}
                              type="button"
                              title={`${formatSeconds(evt.video_time_s)} · ${teamLabel(evt.team)} · ${
                                evt.player_jersey !== null ? `#${evt.player_jersey}` : "?"
                              }`}
                              onClick={(e) => {
                                e.stopPropagation();
                                handleSelectEvent(evt);
                              }}
                              style={{ left: `${leftPct}%`, backgroundColor: teamColorHex(evt.team, evt.player_role) }}
                              className={cn(
                                "absolute top-1/2 -translate-y-1/2 -translate-x-1/2 h-3.5 w-3.5 rounded-full cursor-pointer",
                                "border-2 transition-transform duration-150",
                                isSelected
                                  ? "scale-125 border-white"
                                  : isUncertain
                                    ? "border-[#F59E0B]"
                                    : "border-[#0B0E11]"
                              )}
                              aria-label={`Ir para evento em ${formatSeconds(evt.video_time_s)}`}
                            />
                          );
                        })}
                    </div>
                  </div>
                </div>
              </div>

              {/* 2D spatial pitch map */}
              <PitchMap
                events={detail.telemetry.events}
                selectedEventId={selectedEventId}
                onSelectEvent={handleSelectEvent}
              />
            </section>

            {/* Right column: Analyst Panel */}
            <aside className="lg:col-span-5 xl:col-span-4 rounded-xl bg-[#12161B] border border-[#1F2630] flex flex-col lg:max-h-[calc(100vh-5.5rem)] lg:sticky lg:top-[4.5rem]">
              {/* Tabs header */}
              <div className="p-2 border-b border-[#1F2630] grid grid-cols-2 sm:grid-cols-4 gap-1">
                {(
                  [
                    { id: "events", label: "Eventos & QA", icon: ListChecks, badge: uncertainCount },
                    { id: "report", label: "UEFA Pro", icon: FileText, badge: 0 },
                    { id: "report-uf", label: "Resumo", icon: Globe, badge: 0 },
                    { id: "stats", label: "SQLite", icon: Database, badge: 0 },
                  ] as const
                ).map((tab) => {
                  const Icon = tab.icon;
                  const active = rightTab === tab.id;
                  return (
                    <button
                      key={tab.id}
                      type="button"
                      onClick={() => setRightTab(tab.id)}
                      className={cn(
                        "h-8 px-2 rounded-md text-xs font-medium inline-flex items-center justify-center gap-1.5 cursor-pointer",
                        "transition-[background-color,color] duration-150",
                        "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#22C55E]/70",
                        active
                          ? "bg-[#1D2531] text-[#F1F5F9]"
                          : "text-[#9AA7B8] hover:bg-[#171C23] hover:text-[#E6ECF2]"
                      )}
                    >
                      <Icon className="h-3.5 w-3.5 shrink-0" strokeWidth={1.75} aria-hidden="true" />
                      <span className="truncate">{tab.label}</span>
                      {tab.badge > 0 && (
                        <span className="px-1.5 py-0.2 rounded-full bg-[#3A280C] text-[#FBBF24] text-[10px] tabular-nums">
                          {tab.badge}
                        </span>
                      )}
                    </button>
                  );
                })}
              </div>

              {/* Tab body */}
              <div className="flex-1 overflow-y-auto p-3.5 space-y-3">
                {rightTab === "events" && (
                  <>
                    {/* Compact summary line */}
                    <div className="grid grid-cols-3 gap-2 text-center">
                      <div className="rounded-lg bg-[#0E1216] border border-[#1F2630] py-2">
                        <p className="text-lg font-semibold text-[#F1F5F9] tabular-nums leading-none">
                          {detail.summary.totals.events}
                        </p>
                        <p className="text-[11px] text-[#9AA7B8] mt-1">Toques</p>
                      </div>
                      <div className="rounded-lg bg-[#0E1216] border border-[#1F2630] py-2">
                        <p className="text-lg font-semibold text-[#4ADE80] tabular-nums leading-none">
                          {detail.summary.totals.passes_complete}
                        </p>
                        <p className="text-[11px] text-[#9AA7B8] mt-1">Passes certos</p>
                      </div>
                      <div className="rounded-lg bg-[#0E1216] border border-[#1F2630] py-2">
                        <p className="text-lg font-semibold text-[#FBBF24] tabular-nums leading-none">
                          {uncertainCount}
                        </p>
                        <p className="text-[11px] text-[#9AA7B8] mt-1">P/ revisar</p>
                      </div>
                    </div>

                    {/* Compact training memory strip (Human-in-the-Loop) */}
                    {detail.training && (
                      <div className="rounded-lg bg-[#0E1216] border border-[#1F2630] px-3 py-2 flex flex-wrap items-center justify-between gap-2">
                        <div className="flex items-center gap-2 min-w-0">
                          <Brain className="h-3.5 w-3.5 text-[#4ADE80] shrink-0" aria-hidden="true" />
                          <div className="text-[11px] text-[#9AA7B8] tabular-nums leading-snug">
                            <span className="text-[#E6ECF2] font-medium">Memória de Treino:</span>{" "}
                            <span className="text-[#4ADE80]">+{detail.training.added_touches}</span> toques ·{" "}
                            <span className="text-[#F87171]">-{detail.training.deleted_false_positives}</span> falsos ·{" "}
                            <span className="text-[#FBBF24]">{detail.training.confirmed_identities}</span> camisas ·{" "}
                            Calibração: <span className="text-[#E6ECF2]">{detail.training.recommended_min_touch_frames} fr/toque</span>
                          </div>
                        </div>
                        <a
                          href="/api/training/export"
                          download
                          className="inline-flex items-center gap-1 h-7 px-2 rounded-md text-[11px] font-medium bg-[#12161B] border border-[#2A3442] text-[#CBD5E1] hover:bg-[#171C23] hover:text-white shrink-0"
                        >
                          <Download className="h-3 w-3" aria-hidden="true" />
                          .jsonl
                        </a>
                      </div>
                    )}

                    {/* Filters */}
                    <div className="flex flex-wrap gap-1.5">
                      {(
                        [
                          ["all", "Todos"],
                          ["uncertain", "Identidade Incerta"],
                          ["Team_A", "Time A"],
                          ["Team_B", "Time B"],
                        ] as const
                      ).map(([fKey, fLabel]) => (
                        <button
                          key={fKey}
                          type="button"
                          onClick={() => setEventFilter(fKey)}
                          className={cn(
                            "px-2.5 py-1 rounded-full text-[11px] font-medium border cursor-pointer transition-[background-color,color,border-color] duration-150",
                            eventFilter === fKey
                              ? "bg-[#1A2D22] border-[#22C55E]/50 text-[#4ADE80]"
                              : "bg-[#0E1216] border-[#1F2630] text-[#9AA7B8] hover:text-[#E6ECF2]"
                          )}
                        >
                          {fLabel}
                        </button>
                      ))}
                    </div>

                    {/* Events list */}
                    {filteredEvents.length === 0 ? (
                      <div className="rounded-lg bg-[#0E1216] border border-[#1F2630] p-6 text-center space-y-1.5">
                        <p className="text-sm font-medium text-[#CBD5E1]">
                          Nenhum evento neste filtro
                        </p>
                        <p className="text-xs text-[#9AA7B8]">
                          Se o clipe teve poucos toques, clique em “Analisar Vídeo” e reduza “Frames p/ toque” para 2.
                        </p>
                      </div>
                    ) : (
                      <div className="space-y-2">
                        {filteredEvents.map((evt) => {
                          const isSelected = evt.event_id === selectedEventId;
                          const isUncertain =
                            evt.player_jersey === null || evt.qa.flag === "identity_uncertain";
                          return (
                            <div
                              key={evt.event_id}
                              className={cn(
                                "rounded-lg border p-3 space-y-2.5 transition-[border-color,background-color] duration-150",
                                isSelected
                                  ? "bg-[#161C24] border-[#3B4B61]"
                                  : "bg-[#0E1216] border-[#1F2630] hover:border-[#2C3646]"
                              )}
                            >
                              <div className="flex items-start justify-between gap-2">
                                <button
                                  type="button"
                                  onClick={() => handleSelectEvent(evt)}
                                  className="flex items-center gap-2 text-left cursor-pointer min-w-0 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#22C55E]/60 rounded"
                                >
                                  <span className="font-mono text-xs font-semibold text-[#4ADE80] tabular-nums shrink-0">
                                    {formatSeconds(evt.video_time_s)}
                                  </span>
                                  <Badge
                                    variant={
                                      evt.player_role === "goalkeeper"
                                        ? "goalkeeper"
                                        : evt.team === "Team_A"
                                          ? "teamA"
                                          : "teamB"
                                    }
                                  >
                                    {teamLabel(evt.team)}
                                  </Badge>
                                  <span className="text-xs text-[#9AA7B8] truncate">
                                    {evt.sub_event} ({evt.outcome})
                                  </span>
                                </button>
                                {isUncertain ? (
                                  <Badge variant="warning">Incerto</Badge>
                                ) : (
                                  <Badge variant="success">#{evt.player_jersey}</Badge>
                                )}
                              </div>

                              {/* Inline human QA editor */}
                              <div className="flex items-center gap-2">
                                <select
                                  aria-label={`Time do evento ${evt.event_id}`}
                                  value={teamDrafts[evt.event_id] ?? evt.team}
                                  onChange={(e) =>
                                    setTeamDrafts((p) => ({ ...p, [evt.event_id]: e.target.value }))
                                  }
                                  className="h-8 rounded-md bg-[#12161B] border border-[#2A3442] px-2 text-xs text-[#E6ECF2]"
                                >
                                  <option value="Team_A">Time A</option>
                                  <option value="Team_B">Time B</option>
                                  <option value="Goalkeeper">Goleiro</option>
                                </select>
                                <Input
                                  type="number"
                                  min={1}
                                  max={99}
                                  aria-label={`Camisa do evento ${evt.event_id}`}
                                  placeholder="Nº…"
                                  value={jerseyDrafts[evt.event_id] ?? ""}
                                  onChange={(e) =>
                                    setJerseyDrafts((p) => ({
                                      ...p,
                                      [evt.event_id]: e.target.value,
                                    }))
                                  }
                                  className="w-20"
                                />
                                <div className="ml-auto flex items-center gap-1">
                                  <Button
                                    size="sm"
                                    variant={isUncertain ? "default" : "secondary"}
                                    disabled={savingEventId === evt.event_id}
                                    onClick={() => void handleConfirmQA(evt)}
                                  >
                                    {savingEventId === evt.event_id ? (
                                      <Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden="true" />
                                    ) : (
                                      "Confirmar"
                                    )}
                                  </Button>
                                  <Button
                                    size="icon"
                                    variant="ghost"
                                    aria-label={`Remover falso positivo ${evt.event_id}`}
                                    title="Remover falso positivo"
                                    disabled={deletingEventId === evt.event_id}
                                    onClick={() => void handleDeleteEvent(evt)}
                                    className="text-[#9AA7B8] hover:text-[#F87171] hover:bg-[#2A1618]"
                                  >
                                    {deletingEventId === evt.event_id ? (
                                      <Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden="true" />
                                    ) : (
                                      <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
                                    )}
                                  </Button>
                                </div>
                              </div>
                            </div>
                          );
                        })}
                      </div>
                    )}
                  </>
                )}

                {rightTab === "report" && (
                  <div className="space-y-3">
                    <div className="flex flex-wrap items-center gap-2">
                      <Button
                        size="sm"
                        variant="secondary"
                        disabled={regeneratingReport}
                        onClick={() => void handleRegenerateReport(false)}
                      >
                        <RefreshCw
                          className={cn("h-3.5 w-3.5", regeneratingReport && "animate-spin")}
                          aria-hidden="true"
                        />
                        Atualizar Determinístico
                      </Button>
                      <Button
                        size="sm"
                        variant="outline"
                        disabled={regeneratingReport}
                        onClick={() => void handleRegenerateReport(true)}
                      >
                        Via OmniRoute IA
                      </Button>
                      <a
                        href={`/api/matches/${encodeURIComponent(detail.match_id)}/json`}
                        download
                        className="ml-auto inline-flex items-center gap-1.5 h-8 px-2.5 rounded-md text-xs font-medium bg-[#12161B] border border-[#2A3442] text-[#CBD5E1] hover:bg-[#171C23] hover:text-white"
                      >
                        <Download className="h-3.5 w-3.5" aria-hidden="true" />
                        JSON
                      </a>
                    </div>
                    <div className="rounded-lg bg-[#0E1216] border border-[#1F2630] p-3.5">
                      <TacticalReportView
                        markdown={detail.report}
                        onSeekTimestamp={seekTo}
                      />
                    </div>
                  </div>
                )}

                {rightTab === "report-uf" && (
                  <div className="space-y-3">
                    <div className="flex flex-wrap items-center gap-2">
                      <Button
                        size="sm"
                        variant="secondary"
                        disabled={regeneratingReport}
                        onClick={() => void handleRegenerateReportUF(false)}
                      >
                        <RefreshCw
                          className={cn("h-3.5 w-3.5", regeneratingReport && "animate-spin")}
                          aria-hidden="true"
                        />
                        Atualizar Determinístico
                      </Button>
                      <Button
                        size="sm"
                        variant="outline"
                        disabled={regeneratingReport}
                        onClick={() => void handleRegenerateReportUF(true)}
                      >
                        Gerar Resumo Para Usuário
                      </Button>
                    </div>
                    <div className="rounded-lg bg-[#0E1216] border border-[#1F2630] p-3.5">
                      <TacticalReportView
                        markdown={detail.report_user_friendly ?? ""}
                        onSeekTimestamp={seekTo}
                      />
                    </div>
                  </div>
                )}

                {rightTab === "stats" && (
                  <div className="space-y-3">
                    <p className="text-xs text-[#9AA7B8]">
                      Totais acumulados de todos os clipes ingeridos no banco SQLite{" "}
                      <code className="text-[#CBD5E1] font-mono">palmeiras_scout.db</code>.
                    </p>
                    <div className="rounded-lg border border-[#1F2630] overflow-hidden">
                      <table className="w-full text-left text-xs">
                        <thead className="bg-[#0E1216] border-b border-[#1F2630] text-[#9AA7B8]">
                          <tr>
                            <th className="py-2 px-3 font-medium">Time</th>
                            <th className="py-2 px-3 font-medium">Camisa</th>
                            <th className="py-2 px-3 font-medium text-right">Toques</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-[#1A2029] tabular-nums">
                          {stats.length === 0 ? (
                            <tr>
                              <td colSpan={3} className="py-6 text-center text-[#6F7C8D]">
                                Nenhum toque acumulado ainda.
                              </td>
                            </tr>
                          ) : (
                            stats.map((row, i) => (
                              <tr key={`${row.team}-${row.player_jersey ?? "null"}-${i}`} className="hover:bg-[#161C24]">
                                <td className="py-2 px-3 text-[#E6ECF2]">{teamLabel(row.team)}</td>
                                <td className="py-2 px-3">
                                  {row.player_jersey !== null ? (
                                    <span className="font-mono font-medium text-[#4ADE80]">
                                      #{row.player_jersey}
                                    </span>
                                  ) : (
                                    <Badge variant="warning">Não confirmada</Badge>
                                  )}
                                </td>
                                <td className="py-2 px-3 text-right font-mono font-semibold text-[#F1F5F9]">
                                  {row.total_touches}
                                </td>
                              </tr>
                            ))
                          )}
                        </tbody>
                      </table>
                    </div>
                  </div>
                )}
              </div>
            </aside>
          </div>
        )}
      </main>
    </div>
  );
}
