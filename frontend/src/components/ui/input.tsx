import * as React from "react";
import { cn } from "@/lib/utils";
export const Input = React.forwardRef<
  HTMLInputElement,
  React.InputHTMLAttributes<HTMLInputElement>
>(({ className, ...p }, ref) => (
  <input
    ref={ref}
    className={cn(
      "h-10 w-full min-w-0 rounded-lg border bg-background px-3 text-sm text-foreground placeholder:text-muted disabled:opacity-50",
      className,
    )}
    {...p}
  />
));
Input.displayName = "Input";
