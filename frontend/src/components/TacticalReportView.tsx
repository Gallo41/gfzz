import { Fragment } from "react";

interface TacticalReportViewProps {
  markdown: string;
  onSeekTimestamp: (seconds: number) => void;
}

interface UserFriendlyReport {
  title?: string;
  summary: string;
  key_moments?: string[];
  sector_analysis?: string[];
  role_distribution?: string[];
  data_gaps?: string[];
  closing?: string;
}

function parseUserFriendlyReport(reportText: string): UserFriendlyReport {
  const lines = reportText.split("\n");
  let currentSection = "";
  let inKeyMoments = false;
  let keyMoments: string[] = [];
  let sectorAnalysis: string[] = [];
  let roleDistribution: string[] = [];
  let dataGaps: string[] = [];
  let closing = "";

  for (const line of lines) {
    const trimmed = line.trim();

    if (trimmed.startsWith("Resumo:")) {
      currentSection = "summary";
      continue;
    }
    if (trimmed.startsWith("Momentos-chave:")) {
      inKeyMoments = true;
      currentSection = "key_moments";
      continue;
    }
    if (trimmed.startsWith("Comportamento por setor do campo:")) {
      currentSection = "sector_analysis";
      continue;
    }
    if (trimmed.startsWith("Distribuição por função:")) {
      currentSection = "role_distribution";
      continue;
    }
    if (trimmed.startsWith("Lacunas de dados:")) {
      currentSection = "data_gaps";
      continue;
    }
    if (trimmed.startsWith("Resumo final:") || trimmed.startsWith("Resumo:")) {
      currentSection = "closing";
      continue;
    }

    if (inKeyMoments) {
      if (trimmed.startsWith("- ")) {
        keyMoments.push(trimmed.slice(2));
      } else {
        inKeyMoments = false;
        currentSection = "";
      }
      continue;
    }

    if (currentSection === "sector_analysis" && trimmed.startsWith("- ")) {
      sectorAnalysis.push(trimmed.slice(2));
      continue;
    }

    if (currentSection === "role_distribution" && trimmed.startsWith("- ")) {
      roleDistribution.push(trimmed.slice(2));
      continue;
    }

    if (currentSection === "data_gaps" && trimmed.startsWith("- ")) {
      dataGaps.push(trimmed.slice(2));
      continue;
    }

    if (currentSection === "closing" && trimmed.length > 0) {
      closing = trimmed;
      currentSection = "";
      continue;
    }
  }

  return {
    summary: lines.find((l) => l.startsWith("Nesta análise")) || "",
    key_moments: keyMoments.length > 0 ? keyMoments : undefined,
    sector_analysis: sectorAnalysis.length > 0 ? sectorAnalysis : undefined,
    role_distribution: roleDistribution.length > 0 ? roleDistribution : undefined,
    data_gaps: dataGaps.length > 0 ? dataGaps : undefined,
    closing: closing || undefined,
  };
}

function renderInlineWithTimestamps(text: string, onSeek: (s: number) => void) {
  const parts = text.split(/(`[^`]+`|\*\*[^*]+\*\*|\b\d+\.\d{1,3}s\b)/g);
  return parts.map((part, idx) => {
    if (!part) return null;
    if (part.startsWith("`") && part.endsWith("`")) {
      const inner = part.slice(1, -1);
      const tsMatch = inner.match(/^(\d+\.\d{1,3})s$/);
      if (tsMatch) {
        const sec = Number(tsMatch[1]);
        return (
          <button
            key={idx}
            type="button"
            onClick={() => onSeek(sec)}
            className="inline-flex items-center px-1.5 py-0.5 mx-0.5 rounded bg-[#16281E] border border-[#225236] text-[#4ADE80] font-mono text-[11px] tabular-nums cursor-pointer hover:bg-[#1D3628] transition-[background-color] duration-150 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#22C55E]"
          >
            {inner}
          </button>
        );
      }
      return (
        <code
          key={idx}
          className="px-1 py-0.5 rounded bg-[#1A212B] text-[#CBD5E1] font-mono text-[11px]"
        >
          {inner}
        </code>
      );
    }
    if (part.startsWith("**") && part.endsWith("**")) {
      return (
        <strong key={idx} className="font-semibold text-[#F1F5F9]">
          {part.slice(2, -2)}
        </strong>
      );
    }
    const bareTs = part.match(/^(\d+\.\d{1,3})s$/);
    if (bareTs) {
      const sec = Number(bareTs[1]);
      return (
        <button
          key={idx}
          type="button"
          onClick={() => onSeek(sec)}
          className="underline decoration-[#22C55E]/70 underline-offset-2 text-[#4ADE80] font-mono text-[12px] tabular-nums cursor-pointer hover:text-[#86EFAC]"
        >
          {part}
        </button>
      );
    }
    return <Fragment key={idx}>{part}</Fragment>;
  });
}

export function TacticalReportView({ markdown, onSeekTimestamp }: TacticalReportViewProps) {
  const parsed = markdown.startsWith("Nesta análise")
    ? parseUserFriendlyReport(markdown)
    : null;

  const lines = markdown.split(/\r?\n/);
  return (
    <div className="space-y-1.5 text-[13px] leading-relaxed text-[#CBD5E1] max-w-[70ch]">
      {parsed && parsed.summary && (
        <div className="mb-3 rounded-lg bg-[#16281E] border border-[#225236] p-3.5">
          <p className="text-[13px] leading-relaxed text-[#CBD5E1]">{parsed.summary}</p>
        </div>
      )}

      {/* Key moments section if parsed */}
      {parsed && parsed.key_moments && parsed.key_moments.length > 0 && (
        <div className="mb-3">
          <h4 className="text-xs font-semibold uppercase tracking-wide text-[#9AA7B8] mb-2">
            Momentos-chave
          </h4>
          <div className="space-y-1">
            {parsed.key_moments.map((moment, i) => (
              <p key={i} className="text-[12px] text-[#CBD5E1]">
                {renderInlineWithTimestamps(moment, onSeekTimestamp)}
              </p>
            ))}
          </div>
        </div>
      )}

      {/* Sector analysis if parsed */}
      {parsed && parsed.sector_analysis && parsed.sector_analysis.length > 0 && (
        <div className="mb-3">
          <h4 className="text-xs font-semibold uppercase tracking-wide text-[#9AA7B8] mb-2">
            Comportamento por setor
          </h4>
          <div className="space-y-1">
            {parsed.sector_analysis.map((sector, i) => (
              <p key={i} className="text-[11px] text-[#CBD5E1]">
                {sector}
              </p>
            ))}
          </div>
        </div>
      )}

      {/* Role distribution if parsed */}
      {parsed && parsed.role_distribution && parsed.role_distribution.length > 0 && (
        <div className="mb-3">
          <h4 className="text-xs font-semibold uppercase tracking-wide text-[#9AA7B8] mb-2">
            Distribuição por função
          </h4>
          <div className="space-y-1">
            {parsed.role_distribution.map((role, i) => (
              <p key={i} className="text-[11px] text-[#CBD5E1]">
                {role}
              </p>
            ))}
          </div>
        </div>
      )}

      {/* Data gaps if parsed */}
      {parsed && parsed.data_gaps && parsed.data_gaps.length > 0 && (
        <div className="mb-3">
          <h4 className="text-xs font-semibold uppercase tracking-wide text-[#9AA7B8] mb-2">
            Lacunas de dados
          </h4>
          <div className="space-y-1">
            {parsed.data_gaps.map((gap, i) => (
              <p key={i} className="text-[12px] text-[#CBD5E1]">
                {renderInlineWithTimestamps(gap, onSeekTimestamp)}
              </p>
            ))}
          </div>
        </div>
      )}

      {/* Closing if parsed */}
      {parsed && parsed.closing && (
        <div className="mt-3 p-3 rounded-lg bg-[#1A212B] border border-[#2A3442]">
          <p className="text-[11px] text-[#9AA7B8]">{parsed.closing}</p>
        </div>
      )}

      {/* Fallback: render original markdown if not a user-friendly report */}
      {!parsed && (
        <div>{lines.map((line, i) => {
          const trimmed = line.trim();
          if (!trimmed) return <div key={i} className="h-1" />;
          if (trimmed.startsWith("# ")) {
            return (
              <h3 key={i} className="text-sm font-semibold text-[#F1F5F9] pt-1 pb-1">
                {renderInlineWithTimestamps(trimmed.slice(2), onSeekTimestamp)}
              </h3>
            );
          }
          if (trimmed.startsWith("## ")) {
            return (
              <h4
                key={i}
                className="text-xs font-semibold uppercase tracking-wide text-[#9AA7B8] pt-3 pb-1 border-b border-[#1F2630]"
              >
                {trimmed.slice(3)}
              </h4>
            );
          }
          if (trimmed.startsWith("### ")) {
            return (
              <h5 key={i} className="text-[13px] font-semibold text-[#E6ECF2] pt-2">
                {trimmed.slice(4)}
              </h5>
            );
          }
          if (trimmed.startsWith("- ")) {
            const indent = line.startsWith("  - ") ? "pl-4" : "";
            return (
              <div key={i} className={`flex items-start gap-2 ${indent}`}>
                <span className="mt-2 h-1 w-1 rounded-full bg-[#6F7C8D] shrink-0" aria-hidden="true" />
                <p className="min-w-0 flex-1">
                  {renderInlineWithTimestamps(trimmed.slice(2), onSeekTimestamp)}
                </p>
              </div>
            );
          }
          return (
            <p key={i} className="text-[#CBD5E1]">
              {renderInlineWithTimestamps(trimmed, onSeekTimestamp)}
            </p>
          );
        })}</div>
      )}
    </div>
  );
}
