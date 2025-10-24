// src/renderers/productInfo.js
import { esc, joinIf, badge, section, list, pill } from "../utils/html";

function renderPrice(price) {
    if (!price) return null;
    if (typeof price === "string") return price;              // <— fallback
    if (price.display) return price.display;
    if (typeof price.value === "number") return `$${price.value.toFixed(2)}`;
    return null;
  }

function renderAvailability(av, avDisp) {
  return avDisp || (av ? av.replaceAll('_', ' ') : null);
}

function renderCitations(citations) {
  if (!Array.isArray(citations) || citations.length === 0) return "";
  const items = citations.map(c => {
    const src = c.source ? pill(c.source.toUpperCase()) : "";
    const id = c.id ? esc(c.id) : "";
    const link = c.url ? ` — <a href="${esc(c.url)}" target="_blank" rel="noreferrer">source</a>` : "";
    return `${src} <span class="il-mono">${id}</span>${link}`;
  });
  return section("Citations", list(items));
}

function renderFollowups(followups) {
  if (!Array.isArray(followups) || followups.length === 0) return "";
  return section("Follow-ups", list(followups.map(esc)));
}

function renderReplaces(repl) {
  if (!Array.isArray(repl) || repl.length === 0) return null;
  return section("Replaces", list(repl.map(esc)));
}

function renderCrossRefs(models) {
  if (!Array.isArray(models) || models.length === 0) return null;
  return section("Cross-reference models", list(models.map(esc)));
}

export function renderProductInfoGeneric(env) {
    const p = env.product || {};
    const price = renderPrice(p.price);
    const avail = renderAvailability(p.availability, p.availability_display);
    const meta  = [
      p.install?.difficulty && `Difficulty: ${p.install.difficulty}`,
      (p.install?.time_min != null && p.install?.time_max != null) && `~${p.install.time_min}–${p.install.time_max} mins`
    ].filter(Boolean).map(pill).join(" ");
  
    return `
      <div class="il-card il-card--stack il-compact">
        <!-- Row: image + title + price/availability + CTA -->
        <div class="il-card-row">
          ${p.image_url ? `<img class="il-card-img" src="${esc(p.image_url)}" alt="${esc(p.name || p.ps_num)}" />` : ""}
          <div class="il-card-body">
            <div class="il-card-title">${esc(p.name || p.ps_num)}</div>
            <div class="il-card-sub">${joinIf([price, avail])}</div>
            ${meta ? `<div class="il-card-meta">${meta}</div>` : ""}
            ${p.product_url ? `<a class="il-btn" href="${esc(p.product_url)}" target="_blank" rel="noreferrer">View on PartSelect</a>` : ""}
          </div>
        </div>
  
        <div class="il-divider"></div>
  
        <!-- Specs grid -->
        <div class="il-grid il-grid--compact">
          ${p.ps_num ? `<div><div class="il-spec-key">Part #</div><div class="il-mono">${esc(p.ps_num)}</div></div>` : ""}
          ${p.brand ? `<div><div class="il-spec-key">Brand</div><div>${esc(p.brand)}</div></div>` : ""}
          ${p.manufacturer ? `<div><div class="il-spec-key">Manufacturer</div><div>${esc(p.manufacturer)}</div></div>` : ""}
          ${p.manufactured_for ? `<div><div class="il-spec-key">Manufactured For</div><div>${esc(p.manufactured_for)}</div></div>` : ""}
        </div>
  
        ${p.description ? `
          <div class="il-divider"></div>
          <div class="il-section il-section--compact">
            <div class="il-section-title">Description</div>
            <div class="il-preline">${esc(p.description)}</div>
          </div>` : ""}
  
        ${p.video_url ? `
          <div class="il-divider"></div>
          <div class="il-section il-section--compact">
            <a href="${esc(p.video_url)}" class="il-link" target="_blank" rel="noreferrer">Watch installation</a>
          </div>` : ""}
      </div>
    `;
  }

export function renderProductInfoAttribute(env) {
  const v = env;
  const value = (v.display ?? v.value ?? null);
  const head = `
    <div class="il-attr">
      <div class="il-attr-key">${esc(v.requested_attribute)}</div>
      <div class="il-attr-val">${value != null ? esc(String(value)) : '<span class="il-dim">unknown</span>'}</div>
      ${v.units ? `<div class="il-attr-units">${esc(v.units)}</div>` : ''}
      ${v.product_url ? `<a class="il-link" href="${esc(v.product_url)}" target="_blank" rel="noreferrer">View part</a>` : ''}
    </div>`;
  const note = v.context_note ? `<div class="il-note">${esc(v.context_note)}</div>` : '';
  return [head, note].join('\n');
}