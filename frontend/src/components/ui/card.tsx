import type { HTMLAttributes } from "react";
import { cn } from "@/lib/utils";
export const Card = ({ className, ...p }: HTMLAttributes<HTMLDivElement>) => (
  <div
    className={cn("min-w-0 rounded-xl border bg-card shadow-soft", className)}
    {...p}
  />
);
export const CardHeader = ({
  className,
  ...p
}: HTMLAttributes<HTMLDivElement>) => (
  <div
    className={cn("flex items-start justify-between gap-4 p-6 pb-4", className)}
    {...p}
  />
);
export const CardTitle = ({
  className,
  ...p
}: HTMLAttributes<HTMLHeadingElement>) => (
  <h2
    className={cn("text-base font-semibold tracking-[-.015em]", className)}
    {...p}
  />
);
export const CardContent = ({
  className,
  ...p
}: HTMLAttributes<HTMLDivElement>) => (
  <div className={cn("p-6 pt-0", className)} {...p} />
);
