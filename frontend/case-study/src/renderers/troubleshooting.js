import { esc } from "../utils/html";

export function renderTroubleshooting(env) {
  const v = env;

  let out = `**${esc(v.symptom)}**\n\n`;
  if (v.summary) out += `${esc(v.summary)}\n\n`;

  if (v.severity || v.time_minutes_estimate != null) {
    const sev = v.severity ? `Severity: ${esc(v.severity)}` : "";
    const mins =
      v.time_minutes_estimate != null
        ? `Time: ~${v.time_minutes_estimate} mins`
        : "";
    out += `${[sev, mins].filter(Boolean).join(" • ")}\n\n`;
  }

  if (Array.isArray(v.steps) && v.steps.length) {
    out += `### Steps\n`;
    v.steps.forEach((s, i) => {
      out += `${i + 1}. **${esc(s.title)}** — ${esc(s.detail)}\n`;
    });
    out += `\n`;
  }

  if (Array.isArray(v.tools) && v.tools.length) {
    out += `### Tools\n${v.tools.map(t => `- ${esc(t)}`).join("\n")}\n\n`;
  }

  if (Array.isArray(v.followups) && v.followups.length) {
    out += `### Follow-ups\n${v.followups.map(f => `- ${esc(f)}`).join("\n")}\n`;
  }

  return out.trim();
}
