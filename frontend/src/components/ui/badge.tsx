import { type HTMLAttributes } from "react";
import { cn } from "../../lib/utils";

type BadgeVariant = "neutral" | "teamA" | "teamB" | "goalkeeper" | "warning" | "success";

const badgeClasses: Record<BadgeVariant, string> = {
  neutral: "bg-[#1A212B] text-[#CBD5E1] border-[#2A3442]",
  teamA: "bg-[#0F2A1A] text-[#4ADE80] border-[#1E5634]",
  teamB: "bg-[#0C2233] text-[#7DD3FC] border-[#1B4A6D]",
  goalkeeper: "bg-[#2C250B] text-[#FDE047] border-[#5E4E15]",
  warning: "bg-[#2B1D0A] text-[#FBBF24] border-[#614013]",
  success: "bg-[#0F2A1A] text-[#4ADE80] border-[#1E5634]",
};

export interface BadgeProps extends HTMLAttributes<HTMLSpanElement> {
  variant?: BadgeVariant;
}

export function Badge({ className, variant = "neutral", ...props }: BadgeProps) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1 px-2 py-0.5 text-[11px] font-medium rounded-full border whitespace-nowrap tabular-nums",
        badgeClasses[variant],
        className
      )}
      {...props}
    />
  );
}
