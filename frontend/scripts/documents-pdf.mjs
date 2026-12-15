// Produit les PDF de la documentation (section 3.13) à partir du Markdown de /docs.
// Usage : node scripts/documents-pdf.mjs   (Chromium ou Edge requis par Playwright)
import { readFileSync, writeFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { pathToFileURL } from "node:url";
import { chromium } from "@playwright/test";

const DOCS = resolve(import.meta.dirname, "../../docs");
const DOCUMENTS = [
  ["guides/installation.md", "Guide d'installation"],
  ["guides/architecture.md", "Dossier d'architecture et de conception"],
  ["guides/exploitation.md", "Guide d'exploitation"],
  ["guides/utilisateur.md", "Guide utilisateur"],
  ["recette/pv-recette.md", "Procès-verbal de recette"],
  ["recette/questionnaire-SUS.md", "Questionnaire SUS"],
];

const escape = (s) => s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");

function inline(text) {
  const codes = [];
  let s = escape(text).replace(/`([^`]+)`/g, (_, c) => `\u0000${codes.push(c) - 1}\u0000`);
  s = s
    .replace(/!\[([^\]]*)\]\(([^)]+)\)/g, '<img alt="$1" src="$2">')
    .replace(/\[([^\]]+)\]\(([^)]+)\)/g, "$1")
    .replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>")
    .replace(/(^|[^*\w])\*([^*\s][^*]*)\*/g, "$1<em>$2</em>");
  return s.replace(/\u0000(\d+)\u0000/g, (_, i) => `<code>${codes[Number(i)]}</code>`);
}

const cells = (line) =>
  line
    .trim()
    .replace(/^\||\|$/g, "")
    .split("|")
    .map((c) => c.trim());

function toHtml(markdown) {
  const lines = markdown.replace(/\r/g, "").split("\n");
  const out = [];
  for (let i = 0; i < lines.length;) {
    const line = lines[i];
    if (line.startsWith("```")) {
      const block = [];
      for (i++; i < lines.length && !lines[i].startsWith("```"); i++) block.push(lines[i]);
      out.push(`<pre><code>${escape(block.join("\n"))}</code></pre>`);
      i++;
    } else if (/^#{1,6} /.test(line)) {
      const level = line.indexOf(" ");
      out.push(`<h${level}>${inline(line.slice(level + 1))}</h${level}>`);
      i++;
    } else if (line.startsWith("|")) {
      const rows = [];
      for (; i < lines.length && lines[i].startsWith("|"); i++) rows.push(lines[i]);
      const body = rows.filter((_, k) => k !== 1 || !/^\|[\s|:-]+\|$/.test(rows[1]));
      const [head, ...rest] = body;
      out.push(
        "<table><thead><tr>" +
          cells(head)
            .map((c) => `<th>${inline(c)}</th>`)
            .join("") +
          "</tr></thead><tbody>" +
          rest
            .map(
              (r) =>
                "<tr>" +
                cells(r)
                  .map((c) => `<td>${inline(c)}</td>`)
                  .join("") +
                "</tr>",
            )
            .join("") +
          "</tbody></table>",
      );
    } else if (/^\s*([*-]|\d+\.) /.test(line)) {
      const ordered = /^\s*\d+\./.test(line);
      const items = [];
      for (; i < lines.length && /^\s*([*-]|\d+\.) |^\s{2,}\S/.test(lines[i]); i++) {
        const nested = /^\s{2,}/.test(lines[i]);
        const text = lines[i].replace(/^\s*([*-]|\d+\.) /, "").trim();
        if (nested && items.length) items[items.length - 1] += `<br>${inline(text)}`;
        else items.push(inline(text));
      }
      const tag = ordered ? "ol" : "ul";
      out.push(`<${tag}>${items.map((t) => `<li>${t}</li>`).join("")}</${tag}>`);
    } else if (line.trim() === "") {
      i++;
    } else {
      const para = [];
      for (
        ;
        i < lines.length && lines[i].trim() && !/^(#|\||```|\s*([*-]|\d+\.) )/.test(lines[i]);
        i++
      )
        para.push(lines[i].trim());
      out.push(`<p>${inline(para.join(" "))}</p>`);
    }
  }
  return out.join("\n");
}

const STYLE = `
  @page { size: A4; margin: 18mm 16mm; }
  body { font: 10.5pt/1.45 "Segoe UI", Arial, sans-serif; color: #1b2430; }
  h1 { font-size: 20pt; color: #17457a; border-bottom: 2px solid #17457a; padding-bottom: 4px; }
  h2 { font-size: 14pt; color: #17457a; margin-top: 18px; break-after: avoid; }
  h3 { font-size: 12pt; break-after: avoid; }
  table { border-collapse: collapse; width: 100%; margin: 8px 0; font-size: 9pt; break-inside: auto; }
  th, td { border: 1px solid #c8d0da; padding: 4px 6px; text-align: left; vertical-align: top; }
  th { background: #eef2f7; }
  tr { break-inside: avoid; }
  code { font: 9pt Consolas, monospace; background: #f1f3f6; padding: 0 2px; }
  pre { background: #f1f3f6; padding: 8px; white-space: pre-wrap; font-size: 8.5pt; break-inside: avoid; }
  pre code { background: none; }
  img { max-width: 100%; max-height: 120mm; display: block; margin: 8px auto; border: 1px solid #c8d0da; }
  .pied { color: #5a6676; font-size: 8pt; margin-top: 24px; }`;

const browser = await chromium.launch({ channel: process.env.PDF_NAVIGATEUR ?? "msedge" });
const page = await browser.newPage();
for (const [file, title] of DOCUMENTS) {
  const source = resolve(DOCS, file);
  const html = `<!doctype html><html lang="fr"><head><meta charset="utf-8"><title>${title}</title>
    <base href="${pathToFileURL(dirname(source)).href}/"><style>${STYLE}</style></head><body>
    ${toHtml(readFileSync(source, "utf8"))}
    <p class="pied">Scoring de crédit bancaire — ${title} — produit depuis docs/${file}</p></body></html>`;
  const temporary = source.replace(/\.md$/, ".tmp.html");
  writeFileSync(temporary, html);
  await page.goto(pathToFileURL(temporary).href, { waitUntil: "load" });
  await page.pdf({
    path: source.replace(/\.md$/, ".pdf"),
    format: "A4",
    printBackground: true,
    displayHeaderFooter: true,
    headerTemplate: "<span></span>",
    footerTemplate:
      '<div style="font-size:8px;width:100%;text-align:center;color:#5a6676"><span class="pageNumber"></span> / <span class="totalPages"></span></div>',
    margin: { top: "16mm", bottom: "18mm", left: "16mm", right: "16mm" },
  });
  const { unlinkSync } = await import("node:fs");
  unlinkSync(temporary);
  console.log(`docs/${file.replace(/\.md$/, ".pdf")}`);
}
await browser.close();
