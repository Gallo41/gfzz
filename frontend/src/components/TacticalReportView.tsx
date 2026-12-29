import { Fragment } from "react";

interface TacticalReportViewProps {
  markdown: string;
  onSeekTimestamp: (seconds: number) => void;
}

function renderInlineWithTimestamps(text: string, onSeek: (s: number) => void) {
  // Highlight timestamps like 1.50s and inline backtick code spans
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
  const lines = markdown.split(/\r?\n/);
  return (
    <div className="space-y-1.5 text-[13px] leading-relaxed text-[#CBD5E1] max-w-[70ch]">
      {lines.map((line, i) => {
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
      })}
    </div>
  );
}
