import { useEffect, useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Link, useParams } from "react-router-dom";
import { WandSparkles, ArrowUpRight, Download, Heart } from "lucide-react";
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
import { Sources } from "./knowledge";
import { VoiceInput } from "./VoiceInput";
import { useAuth } from "./auth";
import { imageConfiguration, imageSizeLabel } from "./providerConfiguration";
export function useProviders() {
  return useQuery({
    queryKey: ["providers"],
    queryFn: () => api("/models/status"),
    refetchInterval: 30000,
  });
}
export function capability(data: any, key: string): any {
  if (!data) return {};
  const p = Array.isArray(data.providers)
    ? data.providers.find((x: any) => x.kind === key)
    : data[key] || data.providers?.[key];
  return {
    ...p,
    capabilities: data.capabilities?.[p?.provider] || p?.capabilities,
  };
}
export function JobView({ id }: { id: string }) {
  const q = useQuery({
    queryKey: ["generation", id],
    queryFn: () => api<Job>(`/generations/${id}`),
    refetchInterval: (query) =>
      ["completed", "failed", "cancelled"].includes(
        query.state.data?.status?.toLowerCase() || "",
      )
        ? false
        : 2000,
  });
  const sources = useQuery({
    queryKey: ["sources", id],
    queryFn: () => api<any>(`/generations/${id}/sources`),
    enabled: q.data?.status?.toLowerCase() === "completed",
  });
  const action = useAction();
  const client = useQueryClient();
  const job = q.data;
  return (
    <section className="stack">
      <ErrorBox error={q.error || action.error} />
      {!job ? (
        <Busy />
      ) : (
        <>
          <div className="panel">
            <div className="row spread">
              <h2>Generation details</h2>
              <Badge>{job.status}</Badge>
            </div>
            {!["completed", "failed", "cancelled"].includes(
              job.status.toLowerCase(),
            ) && (
              <Busy
                text={`Processing · ${job.status.replaceAll("_", " ").toLowerCase()}`}
              />
            )}
            <ErrorBox error={job.error_message} />
            <p>{job.original_prompt}</p>
            {job.transcribed_text && (
              <details>
                <summary>Original voice transcription</summary>
                <p className="preserve">{job.transcribed_text}</p>
              </details>
            )}
            {job.enhanced_prompt && (
              <details open>
                <summary>Enhanced prompt</summary>
                <p className="preserve">{job.enhanced_prompt}</p>
              </details>
            )}
            <dl>
              <dt>Mode</dt>
              <dd>{job.generation_mode}</dd>
              <dt>Provider / model</dt>
              <dd>
                {job.selected_provider} / {job.model_name}
              </dd>
              <dt>Created</dt>
              <dd>{new Date(job.created_at).toLocaleString()}</dd>
              {job.completed_at && job.started_at && (
                <>
                  <dt>Processing time</dt>
                  <dd>
                    {(
                      (Date.parse(job.completed_at) -
                        Date.parse(job.started_at)) /
                      1000
                    ).toFixed(1)}{" "}
                    seconds
                  </dd>
                </>
              )}
            </dl>
            <details>
              <summary>Generation configuration</summary>
              <pre>{JSON.stringify(job.configuration, null, 2)}</pre>
            </details>
            <div className="row">
              <button
                onClick={() =>
                  action.run(async () => {
                    const next = await post(`/generations/${id}/regenerate`);
                    window.location.assign(`/app/history/${next.id}`);
                  })
                }
              >
                Regenerate
              </button>
              <button
                className="danger-text"
                onClick={() => {
                  if (confirm("Delete this generation and all its images?"))
                    action.run(async () => {
                      await remove(`/generations/${id}`);
                      await client.invalidateQueries();
                      window.location.assign("/app/history");
                    });
                }}
              >
                Delete generation
              </button>
            </div>
          </div>
          {job.images?.map((img) => (
            <figure className="panel image-result" key={img.id}>
              <a href={imageUrl(img.id)} target="_blank" rel="noreferrer">
                <img src={imageUrl(img.id)} alt={job.original_prompt} />
              </a>
              <figcaption className="row spread">
                <span>
                  {img.width} × {img.height}
                </span>
                <div className="row">
                  <button
                    aria-label={
                      img.favorite ? "Remove favorite" : "Add favorite"
                    }
                    onClick={() =>
                      action.run(async () => {
                        await (img.favorite
                          ? remove(`/images/${img.id}/favorite`)
                          : post(`/images/${img.id}/favorite`));
                        await client.invalidateQueries({
                          queryKey: ["generation", id],
                        });
                      })
                    }
                  >
                    <Heart
                      size={16}
                      fill={img.favorite ? "currentColor" : "none"}
                    />
                  </button>
                  <a className="button" href={imageUrl(img.id, true)} download>
                    <Download size={16} /> Download
                  </a>
                </div>
              </figcaption>
            </figure>
          ))}
          <div className="panel">
            <h2>Retrieved evidence</h2>
            <Sources
              items={
                sources.data?.items ||
                sources.data?.sources ||
                sources.data ||
                job.sources ||
                []
              }
            />
          </div>
        </>
      )}
    </section>
  );
}
export function Studio() {
  const { user } = useAuth();
  const [prompt, setPrompt] = useState("");
  const [kb, setKb] = useState("");
  const [rag, setRag] = useState(user?.preferences?.rag || false);
  const [enhance, setEnhance] = useState(user?.preferences?.enhance || false);
  const [enhanced, setEnhanced] = useState("");
  const [style, setStyle] = useState(user?.preferences?.style || "");
  const [size, setSize] = useState(user?.preferences?.size || "1024x1024");
  const [count, setCount] = useState(1);
  const [evidence, setEvidence] = useState<any>();
  const [transcript, setTranscript] = useState("");
  useEffect(() => {
    setEnhanced("");
    setEvidence(undefined);
  }, [kb, rag, style]);
  const [seed, setSeed] = useState("");
  const [negative, setNegative] = useState("");
  const [job, setJob] = useState("");
  const [voice, setVoice] = useState(false);
  const action = useAction();
  const providers = useProviders();
  const image = capability(providers.data, "image");
  const llm = capability(providers.data, "llm");
  const transcription = capability(providers.data, "transcription");
  const knowledge = useQuery({
    queryKey: ["knowledge-bases"],
    queryFn: () => api<Collection<KnowledgeBase>>("/knowledge-bases"),
  });
  const available = image.available === true;
  useEffect(() => {
    const sizes = image.capabilities?.sizes;
    if (sizes?.length && !sizes.includes(size)) setSize(sizes[0]);
    setCount((previous) =>
      Math.min(previous, image.capabilities?.max_images || 1),
    );
    if (!image.capabilities?.seed) setSeed("");
    if (!image.capabilities?.negative_prompt) setNegative("");
  }, [
    image.provider,
    image.model,
    image.capabilities?.sizes?.join(","),
    image.capabilities?.max_images,
    image.capabilities?.seed,
    image.capabilities?.negative_prompt,
  ]);
  return (
    <>
      <Title eyebrow="FROM IDEA TO IMAGE" title="Creative studio">
        <Badge>
          {rag ? "Knowledge-grounded generation" : "Direct generation"}
        </Badge>
      </Title>
      <div className="studio-grid">
        <section className="stack">
          <form
            className="panel stack"
            onSubmit={(e) => {
              e.preventDefault();
              action.run(async () => {
                const result = await post<Job>("/generations", {
                  prompt: style ? prompt + "\nVisual style: " + style : prompt,
                  knowledge_base_id: rag ? kb : undefined,
                  rag,
                  enhance,
                  transcribed_text: transcript || undefined,
                  enhanced_prompt: enhanced || undefined,
                  preview_id: enhanced ? evidence?.preview_id : undefined,
                  provider: image.provider,
                  model: image.model,
                  configuration: imageConfiguration(image.capabilities, {
                    size,
                    count,
                    seed,
                    negative,
                  }),
                });
                setJob(result.id);
              });
            }}
          >
            <div className="row spread">
              <h2>Your idea</h2>
              <button
                type="button"
                className="subtle"
                onClick={() => setVoice((v) => !v)}
              >
                {voice ? "Hide voice input" : "Use voice input"}
              </button>
            </div>
            {voice && (
              <VoiceInput
                onText={(text) => {
                  setPrompt(text);
                  setTranscript(text);
                  setEnhanced("");
                  setEvidence(undefined);
                }}
                available={transcription.available === true}
                reason={transcription.reason || transcription.message}
              />
            )}
            <label>
              Describe the image you want
              <textarea
                className="prompt-editor"
                placeholder="A quiet courtyard inspired by the architecture in my sources, lit by warm afternoon light…"
                value={prompt}
                onChange={(e) => {
                  setPrompt(e.target.value);
                  setEnhanced("");
                  setEvidence(undefined);
                }}
                required
                maxLength={10000}
              />
            </label>
            <div className="row wrap">
              <span className="muted">Try an idea</span>
              {[
                "A botanical illustration of a desert garden",
                "An architectural study of a learning courtyard",
              ].map((text) => (
                <button
                  className="chip"
                  type="button"
                  key={text}
                  onClick={() => {
                    setPrompt(text);
                    setEnhanced("");
                  }}
                >
                  {text}
                </button>
              ))}
            </div>
            <div className="divider" />
            <label className="toggle">
              <input
                type="checkbox"
                checked={rag}
                onChange={(e) => setRag(e.target.checked)}
              />
              <span>
                <strong>Ground in your knowledge</strong>
                <small>Retrieve evidence from your source documents.</small>
              </span>
            </label>
            {rag && (
              <label>
                Knowledge base
                <select
                  required
                  value={kb}
                  onChange={(e) => setKb(e.target.value)}
                >
                  <option value="">Select a knowledge base</option>
                  {knowledge.data?.items.map((k) => (
                    <option key={k.id} value={k.id}>
                      {k.name}
                    </option>
                  ))}
                </select>
              </label>
            )}
            <label className="toggle">
              <input
                type="checkbox"
                checked={enhance || rag}
                onChange={(e) => setEnhance(e.target.checked)}
                disabled={rag || !llm.available}
              />
              <span>
                <strong>Enhance prompt with an LLM</strong>
                <small>
                  {llm.available
                    ? "Expand your idea into a detailed visual description."
                    : llm.reason ||
                      "Configure an LLM provider to enable enhancement."}
                </small>
              </span>
            </label>
            {(enhance || rag) && (
              <button
                type="button"
                disabled={
                  !llm.available || !prompt || action.busy || (rag && !kb)
                }
                onClick={() =>
                  action.run(async () => {
                    const result = await post("/prompts/enhance", {
                      prompt: style
                        ? prompt + "\nVisual style: " + style
                        : prompt,
                      rag,
                      knowledge_base_id: rag ? kb : undefined,
                    });
                    setEnhanced(result.enhanced_prompt);
                    setEvidence(result);
                  })
                }
              >
                <WandSparkles size={16} /> Preview enhanced prompt
              </button>
            )}
            {evidence && (
              <div className="stack">
                <Sources items={evidence.sources || []} />
                {evidence.warnings?.map((warning: string) => (
                  <p className="notice" key={warning}>
                    {warning}
                  </p>
                ))}
              </div>
            )}
            {enhanced && (
              <label>
                Enhanced prompt · editable
                <textarea
                  value={enhanced}
                  onChange={(e) => setEnhanced(e.target.value)}
                  rows={6}
                />
              </label>
            )}
            <div className="form-grid">
              <label>
                Provider
                <input readOnly value={image.provider || "Not configured"} />
              </label>
              <label>
                Model
                <input readOnly value={image.model || "Not configured"} />
              </label>
              <label>
                {image.provider === "google" ? "Aspect ratio" : "Resolution"}
                <select value={size} onChange={(e) => setSize(e.target.value)}>
                  {(image.capabilities?.sizes || ["1024x1024"]).map(
                    (x: string) => (
                      <option key={x} value={x}>
                        {imageSizeLabel(x, image.provider === "google")}
                      </option>
                    ),
                  )}
                </select>
              </label>
              <label>
                Images
                <select
                  value={count}
                  onChange={(e) => setCount(Number(e.target.value))}
                >
                  {Array.from(
                    { length: image.capabilities?.max_images || 1 },
                    (_, i) => (
                      <option key={i} value={i + 1}>
                        {i + 1}
                      </option>
                    ),
                  )}
                </select>
              </label>
            </div>
            <details>
              <summary>Advanced settings</summary>
              <div className="stack">
                <label>
                  Style instruction
                  <select
                    value={style}
                    onChange={(e) => setStyle(e.target.value)}
                  >
                    <option value="">No preset</option>
                    <option>Watercolor illustration</option>
                    <option>Architectural visualization</option>
                    <option>Photorealistic</option>
                  </select>
                </label>
                <label>
                  Seed
                  <input
                    type="number"
                    min="0"
                    disabled={!image.capabilities?.seed}
                    value={seed}
                    onChange={(e) => setSeed(e.target.value)}
                    placeholder={
                      image.capabilities?.seed
                        ? "Random if empty"
                        : "Provider does not expose seeds"
                    }
                  />
                </label>
                <label>
                  Negative prompt
                  <textarea
                    disabled={!image.capabilities?.negative_prompt}
                    value={negative}
                    onChange={(e) => setNegative(e.target.value)}
                    placeholder={
                      image.capabilities?.negative_prompt
                        ? "Describe elements to exclude"
                        : "This provider does not support a negative prompt"
                    }
                  />
                </label>
              </div>
            </details>
            {!available && (
              <div className="notice">
                {image.reason ||
                  image.message ||
                  "Image generation is unavailable. Configure a provider on the backend to generate images."}
              </div>
            )}
            {image.provider === "google" && (
              <p className="muted">
                <small>
                  Google AI processes your submitted prompt and chooses the
                  final pixel dimensions. Image availability depends on the
                  configured model and your Google project access. Credentials
                  stay on the server.
                </small>
              </p>
            )}
            <ErrorBox error={action.error || providers.error} />
            <button
              className="primary generate"
              disabled={
                !available ||
                action.busy ||
                !prompt ||
                (rag && !kb) ||
                ((rag || enhance) && !enhanced && !llm.available)
              }
            >
              <WandSparkles size={18} />
              {action.busy ? "Submitting…" : "Generate image"}
              <ArrowUpRight size={18} />
            </button>
            <small className="muted">
              {rag
                ? "Your documents provide retrieval context."
                : "Only your prompt is used; no documents are retrieved."}{" "}
              Configured external providers receive submitted content.
            </small>
          </form>
        </section>
        <section>
          {job ? (
            <JobView id={job} />
          ) : (
            <div className="preview-empty">
              <div className="canvas-mark">◈</div>
              <h2>Your next idea starts here.</h2>
              <p>
                Describe a scene, add your knowledge, and create something
                informed.
              </p>
              <div className="pipeline">
                <span>Idea</span>
                <span>Context</span>
                <span>Prompt</span>
                <span>Image</span>
              </div>
              <Link to="/app/history">Explore generation history →</Link>
            </div>
          )}
        </section>
      </div>
    </>
  );
}
export function HistoryDetail() {
  const { id } = useParams();
  return (
    <>
      <Title title="Generation history">
        <Link className="button" to="/app/history">
          All generations
        </Link>
      </Title>
      {id && <JobView id={id} />}
    </>
  );
}
