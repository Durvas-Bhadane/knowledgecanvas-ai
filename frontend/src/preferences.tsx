import { useState } from "react";
import { useAuth } from "./auth";
import { patch } from "./api";
import { useProviders, capability } from "./studio";
import { imageSizeLabel } from "./providerConfiguration";
import { ErrorBox, useAction } from "./ui";
export function Preferences() {
  const { user, reload } = useAuth();
  const [prefs, setPrefs] = useState(user?.preferences || {});
  const q = useProviders();
  const image = capability(q.data, "image");
  const action = useAction();
  return (
    <form
      className="panel stack"
      onSubmit={(e) => {
        e.preventDefault();
        action.run(async () => {
          await patch("/users/me", { preferences: prefs });
          if (prefs.theme) {
            localStorage.setItem("theme", prefs.theme);
            document.documentElement.dataset.theme = prefs.theme;
            window.dispatchEvent(new Event("themechange"));
          }
          await reload();
        }, "Preferences saved. New studio sessions will use these defaults.");
      }}
    >
      <h2>Creative defaults</h2>
      <label className="toggle">
        <input
          type="checkbox"
          checked={prefs.rag || false}
          onChange={(e) => setPrefs({ ...prefs, rag: e.target.checked })}
        />
        Use knowledge grounding by default
      </label>
      <label className="toggle">
        <input
          type="checkbox"
          checked={prefs.enhance || false}
          onChange={(e) => setPrefs({ ...prefs, enhance: e.target.checked })}
        />
        Enhance prompts by default
      </label>
      <label>
        {image.provider === "google"
          ? "Preferred aspect ratio"
          : "Preferred resolution"}
        <select
          value={prefs.size || ""}
          onChange={(e) => setPrefs({ ...prefs, size: e.target.value })}
        >
          <option value="">Provider default</option>
          {image.capabilities?.sizes?.map((size: string) => (
            <option key={size} value={size}>
              {imageSizeLabel(size, image.provider === "google")}
            </option>
          ))}
        </select>
      </label>
      <label>
        Default style
        <select
          value={prefs.style || ""}
          onChange={(e) => setPrefs({ ...prefs, style: e.target.value })}
        >
          <option value="">No preset</option>
          <option>Watercolor illustration</option>
          <option>Architectural visualization</option>
          <option>Photorealistic</option>
        </select>
      </label>
      <label>
        Theme
        <select
          value={prefs.theme || localStorage.getItem("theme") || "dark"}
          onChange={(e) => setPrefs({ ...prefs, theme: e.target.value })}
        >
          <option value="dark">Dark</option>
          <option value="light">Light</option>
        </select>
      </label>
      <p className="muted">
        Provider and model defaults come from the server configuration. The
        studio adjusts unsupported resolutions to a supported size.
      </p>
      <button disabled={action.busy}>Save preferences</button>
      <ErrorBox error={action.error} />
      {action.message && <p role="status">{action.message}</p>}
    </form>
  );
}
