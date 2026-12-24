import * as Menu from "@radix-ui/react-dropdown-menu";
import type { ComponentPropsWithoutRef } from "react";
import { cn } from "@/lib/utils";
export const DropdownMenu = Menu.Root;
export const DropdownMenuTrigger = Menu.Trigger;
export function DropdownMenuContent({
  className,
  sideOffset = 8,
  ...p
}: ComponentPropsWithoutRef<typeof Menu.Content>) {
  return (
    <Menu.Portal>
      <Menu.Content
        sideOffset={sideOffset}
        className={cn(
          "z-50 min-w-48 rounded-lg border bg-card p-1.5 shadow-lg",
          className,
        )}
        {...p}
      />
    </Menu.Portal>
  );
}
export function DropdownMenuItem({
  className,
  ...p
}: ComponentPropsWithoutRef<typeof Menu.Item>) {
  return (
    <Menu.Item
      className={cn(
        "flex cursor-pointer items-center gap-2 rounded-md px-3 py-2 text-sm outline-none focus:bg-raised [&_svg]:size-4",
        className,
      )}
      {...p}
    />
  );
}
export const DropdownMenuSeparator = () => (
  <Menu.Separator className="my-1 h-px bg-border" />
);
