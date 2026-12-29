import { type ButtonHTMLAttributes, forwardRef } from "react";
import { cn } from "../../lib/utils";

type ButtonVariant = "default" | "secondary" | "outline" | "ghost" | "danger";
type ButtonSize = "sm" | "md" | "icon";

export interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: ButtonVariant;
  size?: ButtonSize;
}

const variantClasses: Record<ButtonVariant, string> = {
  default:
    "bg-[#22C55E] text-[#05140A] hover:bg-[#1FB154] active:bg-[#1AA14B] border border-transparent font-medium",
  secondary:
    "bg-[#1A212B] text-[#E6ECF2] hover:bg-[#222B38] border border-[#2A3442]",
  outline:
    "bg-transparent text-[#CBD5E1] hover:bg-[#171C23] hover:text-[#F1F5F9] border border-[#2A3442]",
  ghost:
    "bg-transparent text-[#9AA7B8] hover:bg-[#171C23] hover:text-[#E6ECF2] border border-transparent",
  danger:
    "bg-[#3B1618] text-[#FCA5A5] hover:bg-[#4C1D20] border border-[#7F1D1D]",
};

const sizeClasses: Record<ButtonSize, string> = {
  sm: "h-8 px-2.5 text-xs rounded-md gap-1.5",
  md: "h-9 px-3.5 text-sm rounded-lg gap-2",
  icon: "h-8 w-8 p-0 rounded-md",
};

export const Button = forwardRef<HTMLButtonElement, ButtonProps>(
  ({ className, variant = "secondary", size = "md", type = "button", ...props }, ref) => (
    <button
      ref={ref}
      type={type}
      className={cn(
        "inline-flex items-center justify-center whitespace-nowrap select-none cursor-pointer touch-manipulation",
        "transition-[background-color,color,border-color,transform] duration-150 ease-[cubic-bezier(0.23,1,0.32,1)]",
        "active:scale-[0.98] disabled:opacity-45 disabled:pointer-events-none",
        "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#22C55E]/70 focus-visible:ring-offset-1 focus-visible:ring-offset-[#0B0E11]",
        variantClasses[variant],
        sizeClasses[size],
        className
      )}
      {...props}
    />
  )
);
Button.displayName = "Button";
