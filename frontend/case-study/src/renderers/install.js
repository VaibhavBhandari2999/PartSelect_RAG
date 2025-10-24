// src/renderers/install.js
import { esc, section, list, pill } from "../utils/html";

export function renderInstall(env) {
  const v = env;
  const meta = [
    v.difficulty && `Difficulty: ${v.difficulty}`,
    (v.time_min != null && v.time_max != null) && `~${v.time_min}–${v.time_max} mins`
  ].filter(Boolean).map(pill).join(' ');

  const header = `
    <div class="il-install">
      <div class="il-card-title">Install: ${esc(v.ps_num)}</div>
      ${meta ? `<div class="il-card-meta">${meta}</div>` : ''}
      ${v.product_url ? `<a class="il-btn" href="${esc(v.product_url)}" target="_blank" rel="noreferrer">View part</a>` : ''}
      ${v.video_url ? `<a class="il-btn ghost" href="${esc(v.video_url)}" target="_blank" rel="noreferrer">Watch video</a>` : ''}
    </div>`;

  const steps = Array.isArray(v.steps) && v.steps.length
    ? section("Steps", list(v.steps
        .sort((a,b) => (a.order ?? 0) - (b.order ?? 0))
        .map(s => `<div><strong>#${esc(s.order)}</strong> ${esc(s.text)}</div>`))) : '';

  const tools = Array.isArray(v.tools) && v.tools.length
    ? section("Tools", list(v.tools.map(esc))) : '';

  const warns = Array.isArray(v.warnings) && v.warnings.length
    ? section("Warnings", list(v.warnings.map(esc))) : '';

  const follow = v.followups ? section("Follow-ups", list(v.followups.map(esc))) : '';
  const cites = v.citations ? section("Citations", list(v.citations.map(c => esc(`${c.source}:${c.id}`)))) : '';

  return [header, steps, tools, warns, follow, cites].join('\n');
}