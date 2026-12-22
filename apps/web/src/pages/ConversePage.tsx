import React, { useEffect, useRef, useState } from "react";
import { Plus, Trash2, Send, Copy, Check, Square, RotateCcw, Pencil, History, X } from "lucide-react";
import { apiFetch, getCsrfToken } from "../lib/api";
import { MarkdownMessage } from "../components/MarkdownMessage";

interface Conv {
  id: string;
  title: string;
  document_scope: "manual" | "library";
}

interface Msg {
  id: string;
  role: "user" | "assistant";
  content: string;
}

export function ConversePage() {
  const [convs, setConvs] = useState<Conv[]>([]);
  const [activeId, setActiveId] = useState<string | null>(null);
  const [messages, setMessages] = useState<Msg[]>([]);
  const [input, setInput] = useState("");
  const [streaming, setStreaming] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [renamingId, setRenamingId] = useState<string | null>(null);
  const [renameText, setRenameText] = useState("");
  const [editingParentId, setEditingParentId] = useState<string | null>(null);
  const abortRef = useRef<AbortController | null>(null);

  const loadConvs = async () => {
    const d = await apiFetch<{ conversations: Conv[] }>("/api/v1/conversations");
    setConvs(d.conversations);
  };

  useEffect(() => {
    loadConvs();
  }, []);

  useEffect(() => {
    if (!activeId) {
      setMessages([]);
      return;
    }
    apiFetch<{ messages: Msg[] }>(`/api/v1/conversations/${activeId}`).then((d) => setMessages(d.messages));
  }, [activeId]);

  const activeConv = convs.find((c) => c.id === activeId);

  const handleNew = async () => {
    const d = await apiFetch<{ conversation: Conv }>("/api/v1/conversations", {
      method: "POST",
      body: JSON.stringify({ title: "New conversation" }),
    });
    setConvs((p) => [d.conversation, ...p]);
    setActiveId(d.conversation.id);
    setMessages([]);
    setError(null);
    setDrawerOpen(false);
  };

  const handleRename = async (id: string) => {
    const next = renameText.trim();
    if (!next) {
      setRenamingId(null);
      return;
    }
    try {
      await apiFetch(`/api/v1/conversations/${id}`, {
        method: "PATCH",
        body: JSON.stringify({ title: next }),
      });
      setConvs((p) => p.map((c) => (c.id === id ? { ...c, title: next } : c)));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Rename failed.");
    } finally {
      setRenamingId(null);
    }
  };

  const handleToggleScope = async () => {
    if (!activeConv) return;
    const nextScope = activeConv.document_scope === "manual" ? "library" : "manual";
    await apiFetch(`/api/v1/conversations/${activeConv.id}`, {
      method: "PATCH",
      body: JSON.stringify({ document_scope: nextScope }),
    });
    setConvs((p) => p.map((c) => (c.id === activeConv.id ? { ...c, document_scope: nextScope } : c)));
  };

  const handleDelete = async (id: string) => {
    await apiFetch(`/api/v1/conversations/${id}`, { method: "DELETE" });
    setConvs((p) => p.filter((c) => c.id !== id));
    if (activeId === id) {
      setActiveId(null);
      setMessages([]);
    }
  };

  const sendText = async (text: string, parentMessageId?: string) => {
    if (!text.trim() || streaming) return;
    setError(null);
    let cid = activeId;
    try {
      if (!cid) {
        const created = await apiFetch<{ conversation: Conv }>("/api/v1/conversations", {
          method: "POST",
          body: JSON.stringify({ title: text.slice(0, 60) }),
        });
        cid = created.conversation.id;
        setConvs((p) => [created.conversation, ...p]);
        setActiveId(cid);
      }

      setStreaming(true);
      const controller = new AbortController();
      abortRef.current = controller;

      const res = await fetch("/api/v1/chat/completions", {
        method: "POST",
        credentials: "include",
        signal: controller.signal,
        headers: {
          "Content-Type": "application/json",
          ...(getCsrfToken() ? { "X-CSRF-Token": getCsrfToken()! } : {}),
        },
        body: JSON.stringify({ conversation_id: cid, message: text, parent_message_id: parentMessageId }),
      });

      const reader = res.body?.getReader();
      const dec = new TextDecoder();
      let buf = "";
      let assistantTmp = "";
      while (reader) {
        const { value, done } = await reader.read();
        if (done) break;
        buf += dec.decode(value, { stream: true });
        const frames = buf.split("\n\n");
        buf = frames.pop() || "";
        for (const frame of frames) {
          const evLine = frame.split("\n").find((l) => l.startsWith("event: "));
          const dataLine = frame.split("\n").find((l) => l.startsWith("data: "));
          if (!evLine || !dataLine) continue;
          const ev = evLine.slice(7).trim();
          const payload = JSON.parse(dataLine.slice(6));
          if (ev === "start") {
            setMessages((p) => [...p, payload.user_message]);
          } else if (ev === "content") {
            assistantTmp += payload.delta;
            setMessages((p) => {
              const last = p[p.length - 1];
              if (last?.id === "streaming") return [...p.slice(0, -1), { ...last, content: assistantTmp }];
              return [...p, { id: "streaming", role: "assistant", content: assistantTmp }];
            });
          } else if (ev === "complete") {
            setMessages((p) => [...p.filter((m) => m.id !== "streaming"), payload.message]);
          } else if (ev === "error") {
            setError(payload.message);
            setInput(text); // restore input on failure
          }
        }
      }
      loadConvs();
    } catch (err) {
      if ((err as Error).name !== "AbortError") {
        setError("Connection error while contacting the N.O.V.A. API.");
        setInput(text);
      }
    } finally {
      abortRef.current = null;
      setEditingParentId(null);
      setStreaming(false);
    }
  };

  const handleSend = (e: React.FormEvent) => {
    e.preventDefault();
    const text = input;
    if (!text.trim() || streaming) return;
    setInput("");
    sendText(text, editingParentId || undefined);
  };

  const listPanel = (
    <div className="flex flex-col h-full p-3 gap-3">
      <div className="flex items-center justify-between lg:hidden">
        <span className="text-xs font-medium text-muted">Conversations</span>
        <button type="button" onClick={() => setDrawerOpen(false)} aria-label="Close conversations">
          <X className="h-4 w-4" />
        </button>
      </div>
      <button type="button" onClick={handleNew} className="w-full flex items-center justify-center gap-2 rounded-lg bg-accent text-white text-xs font-medium py-2">
        <Plus className="h-3.5 w-3.5" /> New conversation
      </button>
      <div className="flex-1 overflow-y-auto space-y-1">
        {convs.map((c) => (
          <div
            key={c.id}
            onClick={() => {
              setActiveId(c.id);
              setDrawerOpen(false);
            }}
            className={`group flex items-center justify-between px-2.5 py-2 rounded-lg text-xs cursor-pointer ${
              activeId === c.id ? "bg-subtle font-medium" : "text-muted hover:bg-subtle/60"
            }`}
          >
            {renamingId === c.id ? (
              <input
                autoFocus
                value={renameText}
                onChange={(e) => setRenameText(e.target.value)}
                onBlur={() => handleRename(c.id)}
                onKeyDown={(e) => e.key === "Enter" && handleRename(c.id)}
                onClick={(e) => e.stopPropagation()}
                className="w-full bg-transparent focus:outline-none"
              />
            ) : (
              <>
                <span className="truncate">{c.title}</span>
                <div className="flex items-center gap-1 opacity-0 group-hover:opacity-100">
                  <button
                    type="button"
                    aria-label="Rename conversation"
                    onClick={(e) => {
                      e.stopPropagation();
                      setRenamingId(c.id);
                      setRenameText(c.title);
                    }}
                    className="hover:text-ink"
                  >
                    <Pencil className="h-3 w-3" />
                  </button>
                  <button
                    type="button"
                    aria-label="Delete conversation"
                    onClick={(e) => {
                      e.stopPropagation();
                      handleDelete(c.id);
                    }}
                    className="hover:text-red-500"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              </>
            )}
          </div>
        ))}
      </div>
    </div>
  );

  return (
    <div className="flex-1 flex h-[calc(100vh-3rem)] md:h-screen overflow-hidden relative">
      <div className="hidden lg:flex w-64 border-r border-line bg-surface flex-col">{listPanel}</div>

      {drawerOpen && (
        <div className="fixed inset-0 z-30 lg:hidden flex">
          <div className="w-64 bg-surface border-r border-line h-full">{listPanel}</div>
          <div className="flex-1 bg-black/40" onClick={() => setDrawerOpen(false)} />
        </div>
      )}

      <div className="flex-1 flex flex-col min-w-0">
        <div className="h-11 border-b border-line bg-surface px-4 flex items-center justify-between text-xs">
          <div className="flex items-center gap-2 min-w-0">
            <button type="button" onClick={() => setDrawerOpen(true)} className="lg:hidden p-1 text-muted hover:text-ink" aria-label="Open conversations">
              <History className="h-4 w-4" />
            </button>
            <span className="truncate font-medium">{activeConv ? activeConv.title : "CONVERSE"}</span>
          </div>
          {activeConv && (
            <button
              type="button"
              onClick={handleToggleScope}
              className="px-2.5 py-1 rounded border border-line text-muted hover:text-ink"
            >
              Docs: {activeConv.document_scope === "library" ? "Library" : "Manual"}
            </button>
          )}
        </div>

        <div className="flex-1 overflow-y-auto px-4 py-8">
          {messages.length === 0 ? (
            <div className="h-full flex flex-col items-center justify-center text-center max-w-lg mx-auto space-y-2">
              <h1 className="text-2xl font-medium">N.O.V.A. — CONVERSE</h1>
              <p className="text-sm text-muted">
                Independent conversational AI powered by a custom decoder-only Transformer. Context budget: 2,048 tokens. No cross-conversation memory.
              </p>
            </div>
          ) : (
            <div className="max-w-3xl mx-auto space-y-6">
              {messages.map((m) => (
                <div key={m.id} className={`flex flex-col ${m.role === "user" ? "items-end" : "items-start"}`}>
                  {m.role === "user" ? (
                    <>
                      <div className="max-w-[80%] rounded-xl px-4 py-2.5 text-sm leading-relaxed whitespace-pre-wrap bg-subtle">
                        {m.content}
                      </div>
                      <button
                        type="button"
                        onClick={() => {
                          setInput(m.content);
                          setEditingParentId(m.id);
                        }}
                        className="mt-1 flex items-center gap-1 text-xs text-muted hover:text-ink"
                      >
                        <Pencil className="h-3 w-3" /> Edit
                      </button>
                    </>
                  ) : (
                    <>
                      <div className="w-full"><MarkdownMessage content={m.content} /></div>
                      <div className="mt-1 flex items-center gap-3 text-xs text-muted">
                        <button
                          type="button"
                          onClick={() => {
                            navigator.clipboard.writeText(m.content);
                            setCopiedId(m.id);
                            setTimeout(() => setCopiedId(null), 1500);
                          }}
                          className="flex items-center gap-1 hover:text-ink"
                        >
                          {copiedId === m.id ? <Check className="h-3 w-3" /> : <Copy className="h-3 w-3" />}
                          {copiedId === m.id ? "Copied" : "Copy"}
                        </button>
                        <button
                          type="button"
                          onClick={() => {
                            const lastUser = [...messages].reverse().find((x) => x.role === "user");
                            if (lastUser) sendText(lastUser.content);
                          }}
                          className="flex items-center gap-1 hover:text-ink"
                        >
                          <RotateCcw className="h-3 w-3" /> Regenerate
                        </button>
                      </div>
                    </>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>

        {error && (
          <div className="max-w-3xl mx-auto w-full px-4 mb-2">
            <div role="alert" className="rounded-lg border border-amber-500/40 bg-amber-500/10 px-3 py-2 text-xs">
              {error}
            </div>
          </div>
        )}

        <form onSubmit={handleSend} className="p-4 border-t border-line bg-surface">
          <div className="max-w-3xl mx-auto flex gap-2">
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder={editingParentId ? "Edit your message..." : "Message N.O.V.A...."}
              className="flex-1 rounded-lg border border-line bg-canvas px-3 py-2 text-sm"
            />
            {streaming ? (
              <button
                type="button"
                onClick={() => abortRef.current?.abort()}
                className="flex items-center gap-1.5 rounded-lg bg-red-500/15 text-red-500 px-4 py-2 text-sm font-medium"
              >
                <Square className="h-4 w-4" /> Stop
              </button>
            ) : (
              <button
                type="submit"
                disabled={!input.trim()}
                className="flex items-center gap-1.5 rounded-lg bg-accent text-white px-4 py-2 text-sm font-medium disabled:opacity-50"
              >
                <Send className="h-4 w-4" /> Send
              </button>
            )}
          </div>
        </form>
      </div>
    </div>
  );
}
