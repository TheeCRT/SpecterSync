// File metadata shown next to each loaded file. No DOM access.

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

// Format an ISO 8601 time with an explicit offset, in that offset (not the viewer's zone),
// so every viewer reads the same clock time: "4 Dec 2026, 22:17 (UTC+7)".
// Returns null for a missing or malformed value.
export function formatStamp(iso) {
  const m = /^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})(?::\d{2}(?:\.\d+)?)?(Z|[+-]\d{2}:\d{2})$/.exec(iso ?? "");
  if (!m) return null;
  const [, y, mo, d, h, mi, off] = m;
  const month = MONTHS[Number(mo) - 1];
  if (!month) return null;
  let zone = "UTC";
  if (off !== "Z") {
    const [oh, om] = off.slice(1).split(":").map(Number);
    if (oh || om) zone += off[0] + oh + (om ? ":" + String(om).padStart(2, "0") : "");
  }
  return `${Number(d)} ${month} ${y}, ${h}:${mi} (${zone})`;
}

// Hover text for a file: its name, where the bundled copy comes from, and when it was added.
export function fileTitle(file, source, updated) {
  const lines = [file];
  if (source) lines.push(`source: ${source}`);
  const when = formatStamp(updated);
  lines.push(when ? `updated ${when}` : "loaded from your computer");
  return lines.join("\n");
}
