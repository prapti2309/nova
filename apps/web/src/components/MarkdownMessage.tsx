import React, { useState } from "react";
import { Check, Copy } from "lucide-react";

function isSafeUrl(url: string): boolean {
  try {
    const parsed = new URL(url, window.location.origin);
    return parsed.protocol === "http:" || parsed.protocol === "https:" || parsed.protocol === "mailto:";
  } catch {
    return false;
  }
}

function renderInline(text: string): React.ReactNode[] {
  const parts = text.split(/(`[^`]+`|\$\$[^$]+\$\$|\$[^$\n]+\$|\*\*[^*]+\*\*|\*[^*\n]+\*|\[[^\]]+\]\([^)]+\))/g);
  return parts.map((part, idx) => {
    if (part.startsWith("`") && part.endsWith("`")) {
      return (
        <code key={idx} className="px-1.5 py-0.5 rounded bg-subtle text-[13px] font-mono">
          {part.slice(1, -1)}
        </code>
      );
    }
    if (part.startsWith("$$") && part.endsWith("$$")) {
      return (
        <code key={idx} className="block my-2 px-3 py-2 rounded bg-subtle text-[13px] font-mono text-center">
          {part.slice(2, -2).trim()}
        </code>
      );
    }
    if (part.startsWith("$") && part.endsWith("$") && part.length > 2) {
      return (
        <code key={idx} className="px-1 py-0.5 rounded bg-subtle text-[13px] font-mono">
          {part.slice(1, -1)}
        </code>
      );
    }
    if (part.startsWith("**") && part.endsWith("**")) {
      return <strong key={idx} className="font-semibold">{part.slice(2, -2)}</strong>;
    }
    if (part.startsWith("*") && part.endsWith("*") && part.length > 2) {
      return <em key={idx} className="italic">{part.slice(1, -1)}</em>;
    }
    const linkMatch = part.match(/^\[([^\]]+)\]\(([^)]+)\)$/);
    if (linkMatch) {
      const [, label, href] = linkMatch;
      if (isSafeUrl(href)) {
        return (
          <a key={idx} href={href} target="_blank" rel="noopener noreferrer" className="text-accent underline">
            {label}
          </a>
        );
      }
      return <span key={idx}>{label}</span>;
    }
    return <React.Fragment key={idx}>{part}</React.Fragment>;
  });
}

function CodeBlock({ lang, code }: { lang: string; code: string }) {
  const [copied, setCopied] = useState(false);
  return (
    <div className="my-3 rounded-lg overflow-hidden border border-line bg-surface">
      <div className="flex items-center justify-between px-3 py-1.5 text-[11px] text-muted border-b border-line bg-canvas">
        <span className="font-mono">{lang || "code"}</span>
        <button
          type="button"
          onClick={() => {
            navigator.clipboard.writeText(code);
            setCopied(true);
            setTimeout(() => setCopied(false), 1500);
          }}
          className="flex items-center gap-1 hover:text-ink"
        >
          {copied ? <Check className="h-3 w-3" /> : <Copy className="h-3 w-3" />}
          {copied ? "Copied" : "Copy"}
        </button>
      </div>
      <pre className="p-3 overflow-x-auto text-[13px] leading-relaxed font-mono">
        <code className={lang ? `language-${lang}` : undefined}>{code}</code>
      </pre>
    </div>
  );
}

function renderTable(lines: string[], key: string) {
  const rows = lines
    .filter((l) => l.trim().startsWith("|"))
    .map((l) => l.trim().slice(1, -1).split("|").map((c) => c.trim()));
  if (rows.length < 2) return null;
  const header = rows[0];
  const body = rows.slice(1).filter((r) => !r.every((c) => /^[-:]+$/.test(c)));
  return (
    <div key={key} className="overflow-x-auto my-2 rounded-lg border border-line">
      <table className="w-full text-xs text-left">
        <thead className="bg-canvas border-b border-line">
          <tr>{header.map((h, i) => <th key={i} className="px-3 py-2 font-semibold">{renderInline(h)}</th>)}</tr>
        </thead>
        <tbody>
          {body.map((r, ri) => (
            <tr key={ri} className="border-b last:border-0 border-line">
              {r.map((c, ci) => <td key={ci} className="px-3 py-2">{renderInline(c)}</td>)}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function MarkdownMessage({ content }: { content: string }) {
  const blocks = content.split(/(```[\s\S]*?```)/g);
  return (
    <div className="text-sm leading-relaxed space-y-2.5">
      {blocks.map((block, bIdx) => {
        if (block.startsWith("```") && block.endsWith("```")) {
          const lines = block.slice(3, -3).split("\n");
          return <CodeBlock key={bIdx} lang={lines[0]?.trim() || ""} code={lines.slice(1).join("\n")} />;
        }
        return block
          .split(/\n{2,}/)
          .filter((p) => p.trim())
          .map((p, pIdx) => {
            const lines = p.split("\n");
            if (lines.length >= 2 && lines[0].trim().startsWith("|") && lines[1].includes("---")) {
              return renderTable(lines, `${bIdx}-${pIdx}`);
            }
            if (lines.every((l) => l.trim().startsWith("- ") || l.trim().startsWith("* "))) {
              return (
                <ul key={`${bIdx}-${pIdx}`} className="list-disc pl-5 space-y-1">
                  {lines.map((l, i) => <li key={i}>{renderInline(l.trim().slice(2))}</li>)}
                </ul>
              );
            }
            if (lines.every((l) => /^\d+\.\s/.test(l.trim()))) {
              return (
                <ol key={`${bIdx}-${pIdx}`} className="list-decimal pl-5 space-y-1">
                  {lines.map((l, i) => <li key={i}>{renderInline(l.trim().replace(/^\d+\.\s/, ""))}</li>)}
                </ol>
              );
            }
            if (p.startsWith("### ")) return <h3 key={`${bIdx}-${pIdx}`} className="text-sm font-semibold">{renderInline(p.slice(4))}</h3>;
            if (p.startsWith("## ")) return <h2 key={`${bIdx}-${pIdx}`} className="text-base font-semibold">{renderInline(p.slice(3))}</h2>;
            if (p.startsWith("> ")) return <blockquote key={`${bIdx}-${pIdx}`} className="border-l-2 border-accent pl-3 text-muted italic">{renderInline(p.slice(2))}</blockquote>;
            return <p key={`${bIdx}-${pIdx}`} className="whitespace-pre-wrap">{renderInline(p)}</p>;
          });
      })}
    </div>
  );
}
