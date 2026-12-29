import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function formatSeconds(seconds: number): string {
  const safe = Math.max(0, Number.isFinite(seconds) ? seconds : 0);
  const mins = Math.floor(safe / 60);
  const rem = safe - mins * 60;
  return `${String(mins).padStart(2, "0")}:${rem.toFixed(2).padStart(5, "0")}`;
}

export function teamColorHex(team: string, role?: string): string {
  if (role === "goalkeeper" || team === "Goalkeeper") return "#FACC15";
  if (role === "referee" || team === "Referee") return "#94A3B8";
  if (team === "Team_A") return "#22C55E";
  if (team === "Team_B") return "#38BDF8";
  return "#9AA7B8";
}

export function teamLabel(team: string): string {
  if (team === "Team_A") return "Time A";
  if (team === "Team_B") return "Time B";
  if (team === "Goalkeeper") return "Goleiro";
  return team;
}
