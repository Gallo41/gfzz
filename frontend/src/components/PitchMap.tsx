import { teamColorHex, formatSeconds } from "../lib/utils";
import type { FootballEvent } from "../types";

interface PitchMapProps {
  events: FootballEvent[];
  selectedEventId: string | null;
  onSelectEvent: (event: FootballEvent) => void;
}

export function PitchMap({ events, selectedEventId, onSelectEvent }: PitchMapProps) {
  const width = 680;
  const height = 176;
  const padX = 22;
  const padY = 14;
  const innerW = width - padX * 2;
  const innerH = height - padY * 2;

  return (
    <div className="rounded-xl bg-[#12161B] border border-[#1F2630] p-3">
      <div className="flex items-center justify-between gap-3 mb-2">
        <h2 className="text-xs font-semibold text-[#CBD5E1]">
          Mapa Espacial dos Eventos (coordenadas normalizadas)
        </h2>
        <div className="flex items-center gap-3 text-[11px] text-[#9AA7B8]">
          <span className="inline-flex items-center gap-1.5">
            <span className="h-2 w-2 rounded-full bg-[#22C55E]" aria-hidden="true" />
            Time A
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span className="h-2 w-2 rounded-full bg-[#38BDF8]" aria-hidden="true" />
            Time B
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span className="h-2 w-2 rounded-full bg-[#FACC15]" aria-hidden="true" />
            Goleiro
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span className="h-2 w-2 rounded-full border border-[#F59E0B]" aria-hidden="true" />
            Incerto
          </span>
        </div>
      </div>

      <svg
        viewBox={`0 0 ${width} ${height}`}
        className="w-full h-auto block rounded-lg bg-[#0D1A12] border border-[#1E3326]"
        role="img"
        aria-label="Mapa 2D dos eventos detectados no campo"
      >
        {/* Pitch geometry */}
        <rect
          x={padX}
          y={padY}
          width={innerW}
          height={innerH}
          fill="none"
          stroke="#264733"
          strokeWidth={1.5}
        />
        <line
          x1={width / 2}
          y1={padY}
          x2={width / 2}
          y2={height - padY}
          stroke="#264733"
          strokeWidth={1.2}
        />
        <circle
          cx={width / 2}
          cy={height / 2}
          r={28}
          fill="none"
          stroke="#264733"
          strokeWidth={1.2}
        />
        {/* Left penalty box */}
        <rect
          x={padX}
          y={height / 2 - 42}
          width={74}
          height={84}
          fill="none"
          stroke="#264733"
          strokeWidth={1.2}
        />
        {/* Right penalty box */}
        <rect
          x={width - padX - 74}
          y={height / 2 - 42}
          width={74}
          height={84}
          fill="none"
          stroke="#264733"
          strokeWidth={1.2}
        />

        {/* Pass connection lines */}
        {events.map((evt) => {
          const prevId = evt.related_event_ids[0];
          if (!prevId) return null;
          const prev = events.find((e) => e.event_id === prevId);
          if (!prev) return null;
          const x1 = padX + prev.start.x * innerW;
          const y1 = padY + prev.start.y * innerH;
          const x2 = padX + evt.start.x * innerW;
          const y2 = padY + evt.start.y * innerH;
          const sameTeam = prev.team === evt.team;
          return (
            <line
              key={`line-${evt.event_id}`}
              x1={x1}
              y1={y1}
              x2={x2}
              y2={y2}
              stroke={sameTeam ? teamColorHex(prev.team, prev.player_role) : "#64748B"}
              strokeOpacity={0.5}
              strokeWidth={1.5}
              strokeDasharray={sameTeam ? undefined : "4 3"}
            />
          );
        })}

        {/* Event markers */}
        {events.map((evt) => {
          const cx = padX + evt.start.x * innerW;
          const cy = padY + evt.start.y * innerH;
          const isSelected = evt.event_id === selectedEventId;
          const isUncertain = evt.player_jersey === null || evt.qa.flag === "identity_uncertain";
          const fill = teamColorHex(evt.team, evt.player_role);
          return (
            <g
              key={evt.event_id}
              onClick={() => onSelectEvent(evt)}
              onKeyDown={(e) => {
                if (e.key === "Enter" || e.key === " ") {
                  e.preventDefault();
                  onSelectEvent(evt);
                }
              }}
              tabIndex={0}
              role="button"
              aria-label={`Ir para evento ${evt.event_id} em ${formatSeconds(evt.video_time_s)}`}
              className="cursor-pointer focus:outline-none"
            >
              <title>
                {`${formatSeconds(evt.video_time_s)} · ${evt.team} · ${
                  evt.player_jersey !== null ? `#${evt.player_jersey}` : "Identidade incerta"
                }`}
              </title>
              {(isUncertain || isSelected) && (
                <circle
                  cx={cx}
                  cy={cy}
                  r={isSelected ? 12 : 9.5}
                  fill="none"
                  stroke={isSelected ? "#FFFFFF" : "#F59E0B"}
                  strokeWidth={isSelected ? 2 : 1.5}
                  strokeDasharray={!isSelected && isUncertain ? "3 2" : undefined}
                />
              )}
              <circle cx={cx} cy={cy} r={isSelected ? 7.5 : 6} fill={fill} stroke="#0B0E11" strokeWidth={1.5} />
              {evt.player_jersey !== null && (
                <text
                  x={cx}
                  y={cy + 3}
                  textAnchor="middle"
                  fontSize="7.5"
                  fontWeight="700"
                  fill="#0B0E11"
                  pointerEvents="none"
                >
                  {evt.player_jersey}
                </text>
              )}
            </g>
          );
        })}

        {events.length === 0 && (
          <text
            x={width / 2}
            y={height / 2 + 4}
            textAnchor="middle"
            fontSize="12"
            fill="#6F7C8D"
          >
            Nenhum evento de toque confirmado neste clipe
          </text>
        )}
      </svg>
    </div>
  );
}
