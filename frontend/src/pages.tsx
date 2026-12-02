import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { WandSparkles, BookOpen, ArrowUpRight, Activity } from "lucide-react";
import {
  api,
  post,
  patch,
  remove,
  type Collection,
  type KnowledgeBase,
} from "./api";
import { useAuth } from "./auth";
import { Badge, Busy, Empty, ErrorBox, Title, useAction } from "./ui";
import { RecentJobs } from "./gallery";
import { useProviders, JobView } from "./studio";
import { Preferences } from "./preferences";
import { EvaluationChart } from "./EvaluationChart";
export function ProviderStatus() {
  const q = useProviders();
  return (
    <>
      <ErrorBox error={q.error} />
      {q.data?.providers?.map((p: any) => (
        <div className="provider-row" key={p.kind}>
          <div>
            <strong>{p.kind}</strong>
            <small>
              {p.provider} {p.model && `· ${p.model}`}
            </small>
          </div>
          <Badge>{p.available ? "Configured" : "Unavailable"}</Badge>
          {p.reason && <p className="muted">{p.reason}</p>}
        </div>
      ))}
    </>
  );
}
export function Dashboard() {
  const { user } = useAuth();
  const q = useQuery({
    queryKey: ["dashboard"],
    queryFn: () => api("/dashboard"),
    refetchInterval: 10000,
  });
  return (
    <>
      <Title
        eyebrow="YOUR CREATIVE WORKSPACE"
        title={`Welcome back${user?.name ? `, ${user.name}` : ""}.`}
      >
        <Link className="button primary" to="/app/studio">
          <WandSparkles size={17} /> New creation
        </Link>
      </Title>
      <div className="welcome-banner">
        <div>
          <span className="eyebrow">CREATE WITH CONTEXT</span>
          <h2>
            Good ideas grow
            <br />
            from what you know.
          </h2>
          <p>
            Bring your documents, references, and imagination together in one
            creative space.
          </p>
          <Link className="button" to="/app/knowledge">
            Build your knowledge library <ArrowUpRight size={17} />
          </Link>
        </div>
        <div className="abstract-canvas" aria-hidden="true">
          <span>◈</span>
          <small>KNOWLEDGE → IMAGINATION</small>
        </div>
      </div>
      <ErrorBox error={q.error} />
      {q.isPending ? (
        <Busy />
      ) : (
        <div className="stat-grid">
          {[
            ["Generated images", q.data?.total_images],
            ["Generation requests", q.data?.total_generations],
            ["Knowledge bases", q.data?.total_knowledge_bases],
            ["Processing jobs", q.data?.processing_jobs],
          ].map(([label, value]) => (
            <div className="panel stat" key={label}>
              <span>{label}</span>
              <strong>{value ?? "—"}</strong>
            </div>
          ))}
        </div>
      )}
      <div className="split">
        <div className="panel">
          <div className="row spread">
            <h2>Recent generations</h2>
            <Link to="/app/history">View all →</Link>
          </div>
          <RecentJobs jobs={q.data?.recent_generations || []} />
        </div>
        <div className="panel">
          <h2>Provider availability</h2>
          <ProviderStatus />
        </div>
      </div>
    </>
  );
}
export function Settings() {
  const { user, reload } = useAuth();
  const action = useAction();
  const [name, setName] = useState(user?.name || "");
  const [current, setCurrent] = useState("");
  const [next, setNext] = useState("");
  return (
    <>
      <Title eyebrow="MAKE IT YOURS" title="Settings" />
      <Preferences />
      <ErrorBox error={action.error} />
      {action.message && (
        <p className="notice" role="status">
          {action.message}
        </p>
      )}
      <div className="split">
        <div className="stack">
          <form
            className="panel stack"
            onSubmit={(e) => {
              e.preventDefault();
              action.run(async () => {
                await patch("/users/me", { name });
                await reload();
              }, "Profile saved.");
            }}
          >
            <h2>Profile</h2>
            <label>
              Name
              <input
                value={name}
                onChange={(e) => setName(e.target.value)}
                required
              />
            </label>
            <label>
              Email
              <input readOnly value={user?.email || ""} />
            </label>
            <button disabled={action.busy}>Save profile</button>
          </form>
          <form
            className="panel stack"
            onSubmit={(e) => {
              e.preventDefault();
              action.run(async () => {
                await post("/users/me/password", {
                  current_password: current,
                  new_password: next,
                });
                setCurrent("");
                setNext("");
              }, "Password changed.");
            }}
          >
            <h2>Change password</h2>
            <label>
              Current password
              <input
                type="password"
                autoComplete="current-password"
                value={current}
                onChange={(e) => setCurrent(e.target.value)}
                required
              />
            </label>
            <label>
              New password
              <input
                type="password"
                minLength={12}
                autoComplete="new-password"
                value={next}
                onChange={(e) => setNext(e.target.value)}
                required
              />
            </label>
            <button disabled={action.busy}>Change password</button>
          </form>
        </div>
        <div className="stack">
          <div className="panel">
            <h2>Provider configuration</h2>
            <p className="muted">
              Providers and credentials are managed securely by the server
              administrator.
            </p>
            <ProviderStatus />
          </div>
          <div className="panel stack">
            <h2>Your privacy</h2>
            <p className="muted">
              Documents and images are private to your account. Configured
              external AI services receive the content needed to process a
              request. Avoid uploading content you do not have permission to
              share.
            </p>
            <button
              onClick={() =>
                action.run(async () => {
                  const data = await api("/users/me/export");
                  const url = URL.createObjectURL(
                    new Blob([JSON.stringify(data, null, 2)], {
                      type: "application/json",
                    }),
                  );
                  const a = document.createElement("a");
                  a.href = url;
                  a.download = "knowledgecanvas-export.json";
                  a.click();
                  URL.revokeObjectURL(url);
                })
              }
            >
              Export account data
            </button>
            <button
              className="danger-text"
              onClick={() => {
                if (
                  confirm(
                    "Permanently delete your account, documents and generated images?",
                  )
                )
                  action.run(async () => {
                    await remove("/users/me");
                    window.location.assign("/");
                  });
              }}
            >
              Delete account
            </button>
          </div>
        </div>
      </div>
    </>
  );
}
const ratingKeys = [
  "relevance",
  "contextual_correctness",
  "visual_quality",
  "completeness",
  "evidence_consistency",
];
export function Evaluation() {
  const action = useAction();
  const client = useQueryClient();
  const [prompt, setPrompt] = useState("");
  const [kb, setKb] = useState("");
  const q = useQuery({
    queryKey: ["evaluation"],
    queryFn: () => api<Collection<any>>("/evaluation/runs"),
  });
  const knowledge = useQuery({
    queryKey: ["knowledge-bases"],
    queryFn: () => api<Collection<KnowledgeBase>>("/knowledge-bases"),
  });
  return (
    <>
      <Title eyebrow="MEASURE, DON'T ASSUME" title="Compare direct and RAG" />
      <EvaluationChart runs={q.data?.items || []} />
      <p className="muted">
        Run the same prompt through both workflows, inspect their evidence, and
        rate each image with a consistent rubric. Results do not establish
        factual correctness without human review.
      </p>
      <form
        className="panel stack"
        onSubmit={(e) => {
          e.preventDefault();
          action.run(async () => {
            await post("/evaluation/runs", {
              prompt,
              knowledge_base_id: kb,
              configuration: {},
            });
            await client.invalidateQueries({ queryKey: ["evaluation"] });
          }, "Paired generation requests created.");
        }}
      >
        <label>
          Comparison prompt
          <textarea
            required
            value={prompt}
            onChange={(e) => setPrompt(e.target.value)}
          />
        </label>
        <label>
          Knowledge base
          <select value={kb} onChange={(e) => setKb(e.target.value)} required>
            <option value="">Select knowledge base</option>
            {knowledge.data?.items.map((k) => (
              <option key={k.id} value={k.id}>
                {k.name}
              </option>
            ))}
          </select>
        </label>
        <button className="primary" disabled={action.busy}>
          Run paired comparison
        </button>
        <small>
          Starts two image-generation jobs using the configured providers.
          External provider charges may apply.
        </small>
      </form>
      <ErrorBox error={action.error || q.error} />
      {action.message && <p role="status">{action.message}</p>}
      <div className="stack section-gap">
        {q.data?.items.length ? (
          q.data.items.map((run) => (
            <article className="panel" key={run.id}>
              <h2>{run.prompt}</h2>
              <div className="form-grid">
                <div>
                  <h3>Direct generation</h3>
                  <JobView id={run.direct_job_id} />
                </div>
                <div>
                  <h3>RAG enhanced</h3>
                  <JobView id={run.rag_job_id} />
                </div>
              </div>
              <div className="row">
                <Link
                  className="button"
                  to={`/app/history/${run.direct_job_id}`}
                >
                  Inspect direct generation
                </Link>
                <Link className="button" to={`/app/history/${run.rag_job_id}`}>
                  Inspect RAG generation
                </Link>
              </div>
              <form
                className="stack"
                onSubmit={(e) => {
                  e.preventDefault();
                  const form = new FormData(e.currentTarget);
                  const ratings = Object.fromEntries(
                    ["direct", "rag"].map((mode) => [
                      mode,
                      Object.fromEntries(
                        ratingKeys.map((key) => [
                          key,
                          Number(form.get(`${mode}.${key}`)),
                        ]),
                      ),
                    ]),
                  );
                  action.run(async () => {
                    await patch(`/evaluation/runs/${run.id}`, { ratings });
                    await client.invalidateQueries({
                      queryKey: ["evaluation"],
                    });
                  }, "Ratings saved.");
                }}
              >
                <div className="form-grid">
                  {["direct", "rag"].map((mode) => (
                    <fieldset key={mode}>
                      <legend>
                        {mode === "rag" ? "RAG enhanced" : "Direct generation"}
                      </legend>
                      {ratingKeys.map((key) => (
                        <label key={key}>
                          {key.replaceAll("_", " ")}
                          <select
                            required
                            name={`${mode}.${key}`}
                            defaultValue={run.ratings?.[mode]?.[key] || ""}
                          >
                            <option value="">Not rated</option>
                            {[1, 2, 3, 4, 5].map((n) => (
                              <option key={n} value={n}>
                                {n} / 5
                              </option>
                            ))}
                          </select>
                        </label>
                      ))}
                    </fieldset>
                  ))}
                </div>
                <button disabled={action.busy}>Save human ratings</button>
              </form>
            </article>
          ))
        ) : (
          <Empty>
            No evaluation results yet. Scores will appear after real comparisons
            are run and rated.
          </Empty>
        )}
      </div>
    </>
  );
}
export function Landing() {
  return (
    <div className="landing">
      <header className="landing-nav">
        <Link className="brand" to="/">
          ◈ KnowledgeCanvas <span>AI</span>
        </Link>
        <nav>
          <Link to="/login">Sign in</Link>
          <Link className="button primary" to="/register">
            Start creating <ArrowUpRight size={16} />
          </Link>
        </nav>
      </header>
      <main>
        <section className="hero">
          <span className="eyebrow">IMAGINATION, INFORMED.</span>
          <h1>
            Turn knowledge
            <br />
            into <em>visuals.</em>
          </h1>
          <p>
            A creative studio that brings your sources into the picture.
            Transform text, voice, and knowledge into image prompts grounded in
            context.
          </p>
          <div className="row">
            <Link className="button primary" to="/register">
              Open your creative workspace <ArrowUpRight size={18} />
            </Link>
            <a href="#workflow" className="button">
              See how it works
            </a>
          </div>
          <div
            className="hero-art"
            aria-label="Abstract illustration of knowledge flowing into a canvas"
          >
            <div className="art-note">
              <BookOpen size={20} />
              <strong>Your sources</strong>
              <small>Documents · Research · Context</small>
            </div>
            <div className="art-canvas">
              <span>◈</span>
              <p>A canvas for what you know.</p>
            </div>
            <div className="art-note">
              <WandSparkles size={20} />
              <strong>Your imagination</strong>
              <small>Text · Voice · Visuals</small>
            </div>
          </div>
        </section>
        <section id="workflow" className="landing-section">
          <span className="eyebrow">CONTEXT MAKES THE DIFFERENCE</span>
          <h2>From source material to a new perspective.</h2>
          <div className="feature-grid">
            {[
              [
                BookOpen,
                "01 · Bring your knowledge",
                "Upload documents to a private knowledge base. The system extracts text and builds a semantic index.",
              ],
              [
                Activity,
                "02 · Make the connection",
                "Describe an idea or record your voice. Retrieve relevant source passages and inspect the evidence.",
              ],
              [
                WandSparkles,
                "03 · Create with intent",
                "Enhance your prompt with source context, generate an image, and keep its provenance in your gallery.",
              ],
            ].map(([Icon, title, description]: any) => (
              <article className="panel" key={title}>
                <Icon size={24} />
                <h3>{title}</h3>
                <p className="muted">{description}</p>
              </article>
            ))}
          </div>
          <p className="muted">
            For learning materials, architecture references, research
            visualization, and creative exploration. AI capabilities require
            configured providers. No example generation is presented as a real
            output.
          </p>
        </section>
      </main>
      <footer>
        <Link className="brand" to="/">
          ◈ KnowledgeCanvas AI
        </Link>
        <span>Turn knowledge into visuals.</span>
        <Link to="/register">Get started →</Link>
      </footer>
    </div>
  );
}
