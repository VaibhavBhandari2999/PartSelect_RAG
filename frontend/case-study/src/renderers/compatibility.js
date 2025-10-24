// src/renderers/compatibility.js
import { esc, section, list, pill } from "../utils/html";

const verdictClass = (v) => ({
  compatible: 'ok',
  incompatible: 'bad',
  unknown: 'dim'
}[v] || 'dim');

export function renderCompatibility(env) {
  const v = env;
  const header = `
    <div class="il-compat il-${verdictClass(v.verdict)}">
      <div class="il-compat-title">${esc(v.verdict.toUpperCase())}</div>
      <div class="il-compat-sub">
        Model: ${esc(v.model?.brand || '')} ${esc(v.model?.number || '')}
      </div>
      ${v.product_url ? `<a class="il-btn" href="${esc(v.product_url)}" target="_blank" rel="noreferrer">View part</a>` : ''}
    </div>`;

  const why = v.reason ? section("Reason", `<div class="il-preline">${esc(v.reason)}</div>`) : '';
  const considered = Array.isArray(v.models_considered) && v.models_considered.length
    ? section("Models considered", list(v.models_considered.map(esc))) : '';

  const alts = Array.isArray(v.alternatives) && v.alternatives.length
    ? section("Alternatives", list(v.alternatives.map(a => `
        <div>
          <span class="il-mono">${esc(a.ps_num)}</span> — ${esc(a.name || 'Part')}
          ${a.product_url ? ` · <a href="${esc(a.product_url)}" target="_blank" rel="noreferrer">view</a>` : ''}
          ${a.why ? ` · ${pill(a.why)}` : ''}
        </div>`))) : '';

  const follow = v.followups ? section("Follow-ups", list(v.followups.map(esc))) : '';
  const cites = v.citations ? section("Citations", list(v.citations.map(c => esc(`${c.source}:${c.id}`)))) : '';

  return [header, why, considered, alts, follow, cites].join('\n');
}