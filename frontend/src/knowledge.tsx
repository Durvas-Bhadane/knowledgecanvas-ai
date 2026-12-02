import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Link, useParams } from "react-router-dom";
import { BookOpen, Plus, FileText, Search } from "lucide-react";
import {
  api,
  post,
  patch,
  remove,
  type Collection,
  type KnowledgeBase,
  type DocumentRecord,
  type Source,
} from "./api";
import { Badge, Busy, Empty, ErrorBox, Title, useAction } from "./ui";
export function Sources({ items }: { items: Source[] }) {
  return items.length ? (
    <div className="source-list">
      {items.map((s, i) => (
        <article className="source" key={s.chunk_id || s.id || i}>
          <div className="row">
            <Badge>Source {i + 1}</Badge>
            <small>
              {s.metadata?.filename ||
                s.source_snapshot?.metadata?.filename ||
                s.source_snapshot?.filename ||
                s.document_id}
            </small>
            {(s.metadata?.page ?? s.source_snapshot?.metadata?.page) !=
              null && (
              <small>
                Page {s.metadata?.page ?? s.source_snapshot?.metadata?.page}
              </small>
            )}
            {(s.similarity_score ?? s.score) !== undefined && (
              <small>
                Similarity {Number(s.similarity_score ?? s.score).toFixed(3)}
              </small>
            )}
          </div>
          <p>
            {s.text_content ||
              s.text ||
              s.source_snapshot?.text_content ||
              s.source_snapshot?.text ||
              JSON.stringify(s.source_snapshot)}
          </p>
        </article>
      ))}
    </div>
  ) : (
    <Empty>
      No retrieved evidence. Upload and index a document, then search for a
      related concept.
    </Empty>
  );
}
export function KnowledgePage() {
  const q = useQuery({
    queryKey: ["knowledge-bases"],
    queryFn: () => api<Collection<KnowledgeBase>>("/knowledge-bases"),
  });
  const client = useQueryClient();
  const action = useAction();
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  return (
    <>
      <Title eyebrow="YOUR SOURCE OF CONTEXT" title="Knowledge library" />
      <div className="split">
        <section>
          <p className="muted">
            Give your ideas a foundation. Organize documents into private
            knowledge bases for grounded image prompts.
          </p>
          {q.isPending ? (
            <Busy />
          ) : q.data?.items.length ? (
            <div className="card-grid">
              {q.data.items.map((k) => (
                <Link
                  className="panel knowledge-card"
                  to={`/app/knowledge/${k.id}`}
                  key={k.id}
                >
                  <BookOpen />
                  <h2>{k.name}</h2>
                  <p className="muted">
                    {k.description ||
                      "Open to upload documents and explore your sources."}
                  </p>
                  <span className="text-link">Explore knowledge base →</span>
                </Link>
              ))}
            </div>
          ) : (
            <Empty>Your library is ready for its first knowledge base.</Empty>
          )}
          <ErrorBox error={q.error} />
        </section>
        <form
          className="panel stack"
          onSubmit={(e) => {
            e.preventDefault();
            action.run(async () => {
              await post("/knowledge-bases", { name, description });
              setName("");
              setDescription("");
              await client.invalidateQueries({ queryKey: ["knowledge-bases"] });
            }, "Knowledge base created.");
          }}
        >
          <Plus />
          <h2>Create a knowledge base</h2>
          <label>
            Name
            <input
              value={name}
              onChange={(e) => setName(e.target.value)}
              required
              maxLength={200}
            />
          </label>
          <label>
            Description
            <textarea
              value={description}
              onChange={(e) => setDescription(e.target.value)}
            />
          </label>
          <button className="primary" disabled={action.busy}>
            Create knowledge base
          </button>
          <ErrorBox error={action.error} />
          {action.message && <p role="status">{action.message}</p>}
        </form>
      </div>
    </>
  );
}
export function KnowledgeDetail() {
  const { id } = useParams();
  const client = useQueryClient();
  const action = useAction();
  const [query, setQuery] = useState("");
  const [sources, setSources] = useState<Source[]>([]);
  const [document, setDocument] = useState<DocumentRecord>();
  const q = useQuery({
    queryKey: ["knowledge-base", id],
    queryFn: () => api<KnowledgeBase>(`/knowledge-bases/${id}`),
  });
  const docs = useQuery({
    queryKey: ["documents", id],
    queryFn: () =>
      api<Collection<DocumentRecord>>(`/knowledge-bases/${id}/documents`),
    refetchInterval: 3000,
  });
  const refresh = () =>
    client.invalidateQueries({ queryKey: ["documents", id] });
  return (
    <>
      <Title
        eyebrow="KNOWLEDGE LIBRARY"
        title={q.data?.name || "Knowledge base"}
      >
        <Link className="button" to="/app/knowledge">
          All knowledge bases
        </Link>
      </Title>
      <ErrorBox error={q.error || docs.error || action.error} />
      <div className="split">
        <section className="stack">
          <div className="panel">
            <h2>Source documents</h2>
            <p className="muted">
              PDF, DOCX, TXT or Markdown. Scanned PDFs need OCR before upload.
            </p>
            <label className="upload-area">
              <FileText />
              <strong>Choose a document to upload</strong>
              <span>Files are processed by the background worker.</span>
              <input
                aria-label="Upload document"
                type="file"
                accept=".pdf,.docx,.txt,.md"
                disabled={action.busy}
                onChange={(e) => {
                  const file = e.target.files?.[0];
                  if (file)
                    action.run(async () => {
                      const form = new FormData();
                      form.append("file", file);
                      await api(`/knowledge-bases/${id}/documents`, {
                        method: "POST",
                        body: form,
                      });
                      await refresh();
                    }, "Document uploaded. Processing status will update automatically.");
                  e.target.value = "";
                }}
              />
            </label>
            {action.busy && <Busy text="Working…" />}
            {action.message && <p role="status">{action.message}</p>}
            <div className="stack">
              {docs.data?.items.map((d) => (
                <article className="document-row" key={d.id}>
                  <div>
                    <strong>{d.original_filename}</strong>
                    <div className="row">
                      <Badge>{d.processing_status}</Badge>
                      <small>{d.chunk_count} chunks</small>
                    </div>
                    {d.indexed_at && (
                      <small>
                        Indexed {new Date(d.indexed_at).toLocaleString()}
                      </small>
                    )}
                    <ErrorBox error={d.processing_error} />
                  </div>
                  <div className="row">
                    <button
                      onClick={() =>
                        action.run(async () =>
                          setDocument(await api(`/documents/${d.id}`)),
                        )
                      }
                    >
                      Inspect
                    </button>
                    <button
                      onClick={() =>
                        action.run(async () => {
                          await post(`/documents/${d.id}/reindex`);
                          await refresh();
                        })
                      }
                    >
                      Reindex
                    </button>
                    <button
                      className="subtle danger-text"
                      onClick={() => {
                        if (
                          confirm(
                            `Delete ${d.original_filename} and its indexed chunks?`,
                          )
                        )
                          action.run(async () => {
                            await remove(`/documents/${d.id}`);
                            await refresh();
                          });
                      }}
                    >
                      Delete
                    </button>
                  </div>
                </article>
              ))}
            </div>
            {!docs.data?.items.length && (
              <Empty>No documents yet. Upload your first source above.</Empty>
            )}
          </div>
          {document && (
            <div className="panel">
              <div className="row spread">
                <h2>{document.original_filename}</h2>
                <button onClick={() => setDocument(undefined)}>Close</button>
              </div>
              <pre className="document-text">
                {document.extracted_text ||
                  document.chunks?.map((c) => c.text_content).join("\n\n") ||
                  "Text is not available yet. Check the processing status."}
              </pre>
            </div>
          )}
          <form
            className="panel stack"
            onSubmit={(e) => {
              e.preventDefault();
              action.run(async () => {
                const result = await post("/retrieval/search", {
                  knowledge_base_id: id,
                  query,
                  top_k: 5,
                });
                setSources(result.sources || result.items || result);
              });
            }}
          >
            <h2>
              <Search size={18} /> Explore your evidence
            </h2>
            <label>
              Search document chunks
              <input
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                required
              />
            </label>
            <button disabled={action.busy}>Search sources</button>
            <Sources items={sources} />
          </form>
        </section>
        <section className="panel fit">
          <h2>Knowledge base details</h2>
          {q.data && (
            <form
              className="stack"
              key={q.data.id}
              onSubmit={(e) => {
                e.preventDefault();
                const form = new FormData(e.currentTarget);
                action.run(async () => {
                  await patch(`/knowledge-bases/${id}`, {
                    name: form.get("name"),
                    description: form.get("description"),
                  });
                  await client.invalidateQueries({
                    queryKey: ["knowledge-base", id],
                  });
                  await client.invalidateQueries({
                    queryKey: ["knowledge-bases"],
                  });
                }, "Details saved.");
              }}
            >
              <label>
                Name
                <input name="name" defaultValue={q.data.name} required />
              </label>
              <label>
                Description
                <textarea
                  name="description"
                  defaultValue={q.data.description}
                />
              </label>
              <button disabled={action.busy}>Save details</button>
              <button
                type="button"
                className="danger-text"
                onClick={() => {
                  if (
                    confirm(
                      "Delete this knowledge base and all source documents?",
                    )
                  )
                    action.run(async () => {
                      await remove(`/knowledge-bases/${id}`);
                      window.location.assign("/app/knowledge");
                    });
                }}
              >
                Delete knowledge base
              </button>
            </form>
          )}
        </section>
      </div>
    </>
  );
}
