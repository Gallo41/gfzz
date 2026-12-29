import { type InputHTMLAttributes, forwardRef } from "react";
import { cn } from "../../lib/utils";

export const Input = forwardRef<HTMLInputElement, InputHTMLAttributes<HTMLInputElement>>(
  ({ className, ...props }, ref) => (
    <input
      ref={ref}
      className={cn(
        "h-8 w-full rounded-md bg-[#0E1216] border border-[#2A3442] px-2.5 text-sm text-[#E6ECF2]",
        "placeholder:text-[#6F7C8D] tabular-nums",
        "transition-[border-color] duration-150",
        "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#22C55E]/60 focus-visible:border-[#22C55E]",
        "disabled:opacity-50",
        className
      )}
      {...props}
    />
  )
);
Input.displayName = "Input";
