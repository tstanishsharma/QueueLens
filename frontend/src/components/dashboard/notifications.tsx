import { useState } from "react";
import { Bell, CheckCheck, ArrowRight, Inbox } from "lucide-react";
import type { Activity } from "@/lib/types";
import {
  Popover,
  PopoverTrigger,
  PopoverContent,
} from "@/components/ui/popover";
import { Button } from "@/components/ui/button";
import { dateLabel } from "@/lib/utils";
export function Notifications({
  items,
  onOpen,
  onAll,
}: {
  items: Activity[];
  onOpen: (id: string) => void;
  onAll: () => void;
}) {
  const [open, setOpen] = useState(false),
    [read, setRead] = useState<string[]>([]);
  const notifications = items.filter((i) => i.attention).slice(0, 8),
    unread = notifications.filter((n) => !read.includes(n.id)).length;
  return (
    <Popover open={open} onOpenChange={setOpen}>
      <PopoverTrigger asChild>
        <Button
          size="icon"
          variant="ghost"
          className="relative"
          aria-label={`Notifications, ${unread} unread`}
        >
          <Bell />
          {unread > 0 && (
            <span className="absolute right-1.5 top-1.5 flex size-4 items-center justify-center rounded-full bg-danger text-xs font-semibold text-background">
              {unread}
            </span>
          )}
        </Button>
      </PopoverTrigger>
      <PopoverContent
        align="end"
        className="w-[min(360px,calc(100vw-32px))] p-0"
      >
        <div className="flex items-center justify-between border-b p-4">
          <h2 className="font-semibold">Notifications</h2>
          <Button
            variant="ghost"
            size="compact"
            disabled={!unread}
            aria-label="Mark all notifications read"
            onClick={() => setRead(notifications.map((n) => n.id))}
          >
            <CheckCheck />
          </Button>
        </div>
        {notifications.length ? (
          <div className="max-h-80 overflow-y-auto">
            {notifications.map((n) => (
              <button
                key={n.id}
                onClick={() => {
                  setRead((p) => [...p, n.id]);
                  if (n.cohortId) onOpen(n.cohortId);
                  setOpen(false);
                }}
                className="block w-full border-b p-4 text-left hover:bg-raised"
              >
                <div className="flex items-start justify-between gap-3">
                  <span className="text-xs font-medium">{n.title}</span>
                  {!read.includes(n.id) && (
                    <span className="rounded-full bg-link p-1">
                      <span className="sr-only">Unread</span>
                    </span>
                  )}
                </div>
                <p className="mt-1 text-xs leading-5 text-muted">
                  {n.description}
                </p>
                <p className="mt-2 text-xs text-muted">{dateLabel(n.at)}</p>
              </button>
            ))}
          </div>
        ) : (
          <div className="flex flex-col items-center gap-2 p-8 text-muted">
            <Inbox className="mb-2 size-6" />
            <p className="text-sm">You're all caught up</p>
            <p className="text-xs">No attention items in this period.</p>
          </div>
        )}
        <div className="p-2">
          <Button
            className="w-full justify-between"
            variant="ghost"
            onClick={() => {
              onAll();
              setOpen(false);
            }}
          >
            Open activity
            <ArrowRight />
          </Button>
        </div>
      </PopoverContent>
    </Popover>
  );
}
