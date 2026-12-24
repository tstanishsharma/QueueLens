import * as Pop from "@radix-ui/react-popover";
import type { ComponentPropsWithoutRef } from "react";
import { cn } from "@/lib/utils";
export const Popover = Pop.Root;
export const PopoverTrigger = Pop.Trigger;
export const PopoverClose = Pop.Close;
export function PopoverContent({
  className,
  sideOffset = 8,
  ...p
}: ComponentPropsWithoutRef<typeof Pop.Content>) {
  return (
    <Pop.Portal>
      <Pop.Content
        sideOffset={sideOffset}
        collisionPadding={16}
        className={cn(
          "z-40 w-80 rounded-xl border bg-card p-4 shadow-lg",
          className,
        )}
        {...p}
      />
    </Pop.Portal>
  );
}
