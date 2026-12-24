import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";
export const cn = (...inputs: ClassValue[]) => twMerge(clsx(inputs));
export const number = (n: number) => new Intl.NumberFormat("en-US").format(n);
export const percent = (n: number, digits = 1) =>
  `${(n * 100).toFixed(digits)}%`;
export const day = (date: string) => date.slice(0, 10);
export const dateLabel = (
  date: string,
  options: Intl.DateTimeFormatOptions = { month: "short", day: "numeric" },
) =>
  new Intl.DateTimeFormat("en-US", { ...options, timeZone: "UTC" }).format(
    new Date(date.length === 10 ? date + "T12:00:00Z" : date),
  );
export const addDays = (date: string, count: number) =>
  new Date(new Date(date + "T12:00:00Z").getTime() + count * 86400000)
    .toISOString()
    .slice(0, 10);
export const daysBetween = (start: string, end: string) =>
  Math.round((new Date(end).getTime() - new Date(start).getTime()) / 86400000) +
  1;
