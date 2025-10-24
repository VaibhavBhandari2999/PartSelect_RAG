// src/renderers/index.js
import { renderProductInfoGeneric, renderProductInfoAttribute } from "./productInfo";
import { renderCompatibility } from "./compatibility";
import { renderTroubleshooting } from "./troubleshooting";
import { renderInstall } from "./install";

export function renderByIntent(env) {
  switch (env.intent) {
    case 'product_info':
      if (env.sub_intent === 'attribute') return renderProductInfoAttribute(env);
      return renderProductInfoGeneric(env);
    case 'compatibility':
      return renderCompatibility(env);
    case 'troubleshooting':{
        return renderTroubleshooting(env);
      }
    case 'install':
      return renderInstall(env);
    default:
      return null;
  }
}
// add this helper
export function renderProductMarkdown(env) {
    // env is your parsed envelope: { version, intent: "product_info", status, data, ... }
    const p = env.data || env; // be flexible if backend shape changes
  
    const lines = [];
  
    if (p.name || p.mp_num) {
      lines.push(`### ${p.name || ""}${p.mp_num ? ` (${p.mp_num})` : ""}`.trim());
    }
  
    // price / availability / difficulty / time
    const badges = [
      p.price ? `**${p.price}**` : null,
      p.availability ? `*${p.availability}*` : null,
      p.installation_complexity ? `Difficulty: ${p.installation_complexity}` : null,
      p.installation_time ? `~${p.installation_time}` : null,
    ].filter(Boolean);
    if (badges.length) lines.push(badges.join(" · "));
  
    // key facts in two columns using a table (Markdown -> nice in marked)
    const rows = [];
    if (p.ps_num) rows.push(["Part #", p.ps_num]);
    if (p.brand) rows.push(["Brand", p.brand]);
    if (p.manufacturer) rows.push(["Manufacturer", p.manufacturer]);
    if (p.manufactured_for?.length) rows.push(["Manufactured For", p.manufactured_for.join(", ")]);
    if (p.appliance) rows.push(["Appliance", p.appliance]);
  
    if (rows.length) {
      lines.push("");
      lines.push("|  |  |");
      lines.push("|---|---|");
      for (const [k, v] of rows) lines.push(`| **${k}** | ${v} |`);
    }
  
    // description
    if (p.description) {
      lines.push("\n**Description**");
      lines.push(p.description.trim());
    }
  
    // optional bullets: symptoms, tools
    if (p.symptoms?.length) {
      lines.push("\n**Common symptoms**");
      for (const s of p.symptoms) lines.push(`- ${s}`);
    }
    if (p.tools?.length) {
      lines.push("\n**Suggested tools**");
      for (const t of p.tools) lines.push(`- ${t}`);
    }
  
    // links
    const links = [];
    if (p.product_url) links.push(`[View on PartSelect](${p.product_url})`);
    if (p.video_url) {
      const vids = Array.isArray(p.video_url) ? p.video_url : [p.video_url];
      vids.filter(Boolean).forEach((u, i) => links.push(`[Install video ${i+1}](${u})`));
    }
    if (links.length) {
      lines.push("\n" + links.join("  \n"));
    }
  
    // graceful fallback
    if (!lines.length) return "I couldn’t find details for that part.";
  
    return lines.join("\n");
  }
  