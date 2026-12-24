import { useEffect, useState } from "react";
import { CalendarDays, ChevronDown, Check } from "lucide-react";
import {
  Popover,
  PopoverContent,
  PopoverTrigger,
} from "@/components/ui/popover";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import type { DateRange } from "@/lib/types";
import { addDays, dateLabel } from "@/lib/utils";
export function DateRangePicker({
  value,
  onChange,
  anchor,
}: {
  value: DateRange;
  onChange: (range: DateRange) => void;
  anchor: string;
}) {
  const [open, setOpen] = useState(false),
    [start, setStart] = useState(value.start),
    [end, setEnd] = useState(value.end),
    [error, setError] = useState("");
  useEffect(() => {
    setStart(value.start);
    setEnd(value.end);
  }, [value.start, value.end]);
  function apply() {
    if (!start || !end || start > end) {
      setError("Choose an end date on or after the start date.");
      return;
    }
    if (
      (new Date(end).getTime() - new Date(start).getTime()) / 86400000 >
      366
    ) {
      setError("Choose a range of up to one year.");
      return;
    }
    onChange({ start, end, label: "Custom range" });
    setOpen(false);
    setError("");
  }
  return (
    <Popover
      open={open}
      onOpenChange={(next) => {
        setOpen(next);
        if (next) {
          setError("");
          setStart(value.start);
          setEnd(value.end);
        }
      }}
    >
      <PopoverTrigger asChild>
        <Button
          variant="outline"
          className="gap-2"
          aria-label={`Date range: ${value.label}`}
        >
          <CalendarDays />
          <span>{value.label}</span>
          <ChevronDown className="text-muted" />
        </Button>
      </PopoverTrigger>
      <PopoverContent align="end" className="w-[min(340px,calc(100vw-32px))]">
        <p className="mb-2 text-xs font-medium text-muted">
          COHORT ADMISSION DATES · UTC
        </p>
        <div className="mb-4 grid grid-cols-3 gap-2">
          {[7, 30, 90].map((days) => (
            <Button
              key={days}
              size="sm"
              variant={
                value.label === `Last ${days} days` ? "default" : "outline"
              }
              onClick={() => {
                onChange({
                  start: addDays(anchor, 1 - days),
                  end: anchor,
                  label: `Last ${days} days`,
                });
                setOpen(false);
              }}
            >
              {days} days
            </Button>
          ))}
        </div>
        <div className="grid grid-cols-2 gap-3">
          <label className="min-w-0 space-y-1.5 text-xs text-muted">
            Start date
            <Input
              type="date"
              value={start}
              onChange={(e) => setStart(e.target.value)}
              aria-label="Start date"
            />
          </label>
          <label className="min-w-0 space-y-1.5 text-xs text-muted">
            End date
            <Input
              type="date"
              value={end}
              onChange={(e) => setEnd(e.target.value)}
              aria-label="End date"
            />
          </label>
        </div>
        {error && (
          <p className="mt-2 text-xs text-danger" role="alert">
            {error}
          </p>
        )}
        <div className="mt-4 flex items-center justify-between gap-2">
          <span className="text-xs text-muted">
            {dateLabel(value.start)} – {dateLabel(value.end)}
          </span>
          <Button size="sm" onClick={apply}>
            <Check />
            Apply range
          </Button>
        </div>
      </PopoverContent>
    </Popover>
  );
}
