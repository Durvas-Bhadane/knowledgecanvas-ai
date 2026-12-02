import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from "recharts";
export function EvaluationChart({ runs }: { runs: any[] }) {
  const rated = runs.filter((run) => Object.keys(run.ratings || {}).length);
  if (!rated.length) return null;
  const criteria = [
    "relevance",
    "contextual_correctness",
    "visual_quality",
    "completeness",
    "evidence_consistency",
  ];
  const data = criteria.map((key) => {
    const values = (mode: string) =>
      rated
        .map((r) => r.ratings?.[mode]?.[key])
        .filter((x: unknown) => typeof x === "number");
    const direct = values("direct"),
      rag = values("rag");
    return {
      name: key.replaceAll("_", " "),
      direct: direct.length
        ? direct.reduce((a: number, b: number) => a + b, 0) / direct.length
        : undefined,
      rag: rag.length
        ? rag.reduce((a: number, b: number) => a + b, 0) / rag.length
        : undefined,
    };
  });
  return (
    <section className="panel section-gap">
      <h2>Human rating comparison</h2>
      <p className="muted">
        Means across {rated.length} rated runs on this page. Missing ratings are
        excluded; this is a subjective rubric, not proof of accuracy.
      </p>
      <ResponsiveContainer width="100%" height={280}>
        <BarChart data={data}>
          <XAxis dataKey="name" tick={{ fontSize: 10 }} interval={0} />
          <YAxis domain={[0, 5]} />
          <Tooltip />
          <Legend />
          <Bar name="Direct" dataKey="direct" fill="#8b91a7" />
          <Bar name="RAG enhanced" dataKey="rag" fill="#aa88e4" />
        </BarChart>
      </ResponsiveContainer>
    </section>
  );
}
