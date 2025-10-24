// src/utils/html.js
export const esc = (s) => String(s)
.replace(/&/g, "&amp;")
.replace(/</g, "&lt;")
.replace(/>/g, "&gt;")
.replace(/"/g, "&quot;")
.replace(/'/g, "&#39;");


export const joinIf = (arr, sep = " · ") => arr.filter(Boolean).join(sep);


export const badge = (text) => `<span class="il-badge">${esc(text)}</span>`;


export const section = (title, bodyHtml) => `
<div class="il-section">
<div class="il-section-title">${esc(title)}</div>
<div class="il-section-body">${bodyHtml}</div>
</div>`;


export const list = (itemsHtml) => `
<ul class="il-list">
${itemsHtml.map((h) => `<li>${h}</li>`).join("")}
</ul>`;


export const pill = (text) => `<span class="il-pill">${esc(text)}</span>`