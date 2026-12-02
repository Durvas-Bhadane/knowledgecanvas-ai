import { useState } from "react";
import { Link } from "react-router-dom";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Grid2X2, List, Heart, Download } from "lucide-react";
import {
  api,
  post,
  remove,
  imageUrl,
  type Collection,
  type Job,
  type KnowledgeBase,
} from "./api";
import { Badge, Busy, Empty, ErrorBox, Title, useAction } from "./ui";
export function Gallery({ history = false }: { history?: boolean }) {
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("");
  const [model, setModel] = useState("");
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [kb, setKb] = useState("");
  const knowledge = useQuery({
    queryKey: ["knowledge-bases"],
    queryFn: () => api<Collection<KnowledgeBase>>("/knowledge-bases"),
  });
  const [favorites, setFavorites] = useState(false);
  const [list, setList] = useState(history);
  const action = useAction();
  const client = useQueryClient();
  const params = new URLSearchParams({
    page: String(page),
    page_size: "12",
    search,
    ...(status ? { status } : {}),
    ...(model ? { model } : {}),
    ...(favorites ? { favorite: "true" } : {}),
    ...(dateFrom ? { date_from: dateFrom } : {}),
    ...(dateTo ? { date_to: dateTo } : {}),
    ...(!history && kb ? { knowledge_base_id: kb } : {}),
  });
  const q = useQuery({
    queryKey: [history ? "history" : "gallery", params.toString()],
    queryFn: () =>
      api<Collection<any>>(`/${history ? "generations" : "gallery"}?${params}`),
    refetchInterval: 5000,
  });
  return (
    <>
      <Title
        eyebrow="MADE WITH KNOWLEDGE"
        title={history ? "Generation history" : "Your gallery"}
      >
        <Link className="button primary" to="/app/studio">
          Create an image
        </Link>
      </Title>
      <div className="toolbar">
        <label className="grow">
          Search
          <input
            aria-label="Search generations"
            placeholder="Search your prompts…"
            value={search}
            onChange={(e) => {
              setSearch(e.target.value);
              setPage(1);
            }}
          />
        </label>
        {history && (
          <label>
            Status
            <select
              value={status}
              onChange={(e) => {
                setStatus(e.target.value);
                setPage(1);
              }}
            >
              <option value="">All statuses</option>
              <option value="COMPLETED">Completed</option>
              <option value="FAILED">Failed</option>
              <option value="QUEUED">Queued</option>
            </select>
          </label>
        )}
        <label>
          Model
          <input
            value={model}
            onChange={(e) => {
              setModel(e.target.value);
              setPage(1);
            }}
            placeholder="Filter model"
          />
        </label>
        {!history && (
          <button
            aria-pressed={favorites}
            onClick={() => {
              setFavorites((v) => !v);
              setPage(1);
            }}
          >
            <Heart size={17} /> Favorites
          </button>
        )}
        <button
          aria-label={list ? "Switch to grid" : "Switch to list"}
          onClick={() => setList((v) => !v)}
        >
          {list ? <Grid2X2 size={18} /> : <List size={18} />}
        </button>
      </div>
      <div className="toolbar">
        <label>
          From date
          <input
            type="date"
            value={dateFrom}
            onChange={(e) => {
              setDateFrom(e.target.value);
              setPage(1);
            }}
          />
        </label>
        <label>
          Through date
          <input
            type="date"
            value={dateTo}
            min={dateFrom}
            onChange={(e) => {
              setDateTo(e.target.value);
              setPage(1);
            }}
          />
        </label>
        {!history && (
          <label>
            Knowledge base
            <select
              value={kb}
              onChange={(e) => {
                setKb(e.target.value);
                setPage(1);
              }}
            >
              <option value="">All knowledge bases</option>
              {knowledge.data?.items.map((k) => (
                <option value={k.id} key={k.id}>
                  {k.name}
                </option>
              ))}
            </select>
          </label>
        )}
      </div>
      <ErrorBox error={q.error || action.error} />
      {q.isPending ? (
        <Busy />
      ) : !q.data?.items.length ? (
        <Empty>
          <h2>
            {search || status || favorites
              ? "No matching results."
              : "Your collection starts with an idea."}
          </h2>
          <p>Completed images and generation records will appear here.</p>
          <Link to="/app/studio">Open the studio →</Link>
        </Empty>
      ) : (
        <div className={list ? "history-list" : "gallery-grid"}>
          {q.data.items.map((item) => (
            <article className="panel gallery-card" key={item.id}>
              {!history && (
                <Link to={`/app/history/${item.generation_job_id}`}>
                  <img
                    src={imageUrl(item.id)}
                    alt={item.original_prompt || "Generated image"}
                    loading="lazy"
                  />
                </Link>
              )}
              <div className="gallery-body">
                <div className="row spread">
                  <Badge>{item.status || "completed"}</Badge>
                  <small>{item.model_name}</small>
                </div>
                <h3>
                  <Link
                    to={`/app/history/${history ? item.id : item.generation_job_id}`}
                  >
                    {item.original_prompt}
                  </Link>
                </h3>
                <small className="muted">
                  {item.created_at &&
                    new Date(item.created_at).toLocaleString()}
                </small>
                {item.error_message && (
                  <p className="error-text">{item.error_message}</p>
                )}
                {!history && (
                  <div className="row">
                    <button
                      aria-label={
                        item.favorite ? "Remove favorite" : "Add favorite"
                      }
                      onClick={() =>
                        action.run(async () => {
                          await (item.favorite
                            ? remove(`/images/${item.id}/favorite`)
                            : post(`/images/${item.id}/favorite`));
                          await client.invalidateQueries({
                            queryKey: ["gallery"],
                          });
                        })
                      }
                    >
                      <Heart
                        size={16}
                        fill={item.favorite ? "currentColor" : "none"}
                      />
                    </button>
                    <a
                      className="button"
                      href={imageUrl(item.id, true)}
                      download
                    >
                      <Download size={16} /> Download
                    </a>
                  </div>
                )}
              </div>
            </article>
          ))}
        </div>
      )}
      <nav className="pagination" aria-label="Pagination">
        <button disabled={page === 1} onClick={() => setPage((p) => p - 1)}>
          Previous
        </button>
        <span>
          Page {page} · {q.data?.total ?? 0} records
        </span>
        <button
          disabled={!q.data || page * 12 >= q.data.total}
          onClick={() => setPage((p) => p + 1)}
        >
          Next
        </button>
      </nav>
    </>
  );
}
export function RecentJobs({ jobs }: { jobs: Job[] }) {
  return jobs.length ? (
    <div className="history-list">
      {jobs.map((job) => (
        <Link
          className="document-row"
          key={job.id}
          to={`/app/history/${job.id}`}
        >
          <div>
            <strong>{job.original_prompt}</strong>
            <p className="muted">{new Date(job.created_at).toLocaleString()}</p>
          </div>
          <Badge>{job.status}</Badge>
        </Link>
      ))}
    </div>
  ) : (
    <Empty>No generations yet. Your first creation will appear here.</Empty>
  );
}
