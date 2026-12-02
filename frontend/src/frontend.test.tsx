import { describe, it, expect, vi, afterEach } from "vitest";
import {
  render,
  screen,
  fireEvent,
  cleanup,
  waitFor,
} from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { capability, Studio } from "./studio";
import { VoiceInput } from "./VoiceInput";
import { Sources } from "./knowledge";
import { AuthPage, AuthProvider, Protected } from "./auth";
import { api, ApiError } from "./api";
import { imageConfiguration, imageSizeLabel } from "./providerConfiguration";
afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});
function wrapper(children: React.ReactNode) {
  return (
    <QueryClientProvider
      client={
        new QueryClient({ defaultOptions: { queries: { retry: false } } })
      }
    >
      <MemoryRouter>{children}</MemoryRouter>
    </QueryClientProvider>
  );
}
describe("Provider-aware real UI", () => {
  it("submits the configured Google model and selected aspect ratio without unsupported settings", async () => {
    const job = {
      id: "google-unit",
      status: "FAILED",
      original_prompt: "A painted garden",
      created_at: new Date().toISOString(),
      images: [],
      error_message: "Google quota unavailable",
    };
    const fetch = vi.fn((url: string, options?: RequestInit) =>
      Promise.resolve(
        new Response(
          JSON.stringify(
            url.endsWith("/models/status")
              ? {
                  providers: [
                    {
                      kind: "image",
                      provider: "google",
                      model: "configured-google-model",
                      available: true,
                    },
                  ],
                  capabilities: {
                    google: {
                      sizes: ["1024x1024", "1536x1024", "1024x1536"],
                      max_images: 1,
                      seed: false,
                      negative_prompt: false,
                    },
                  },
                }
              : url.includes("/generations")
                ? job
                : { items: [] },
          ),
        ),
      ),
    );
    vi.stubGlobal("fetch", fetch);
    render(wrapper(<Studio />));
    await screen.findByLabelText("Aspect ratio");
    fireEvent.change(screen.getByLabelText("Describe the image you want"), {
      target: { value: "A painted garden" },
    });
    fireEvent.change(screen.getByLabelText("Aspect ratio"), {
      target: { value: "1536x1024" },
    });
    expect(
      screen.getByLabelText("Images").querySelectorAll("option"),
    ).toHaveLength(1);
    expect(screen.getByLabelText("Seed")).toBeDisabled();
    expect(screen.getByLabelText("Negative prompt")).toBeDisabled();
    fireEvent.click(screen.getByRole("button", { name: "Generate image" }));
    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Google quota unavailable",
    );
    const call = fetch.mock.calls.find(
      ([url, options]) =>
        url.endsWith("/generations") && options?.method === "POST",
    );
    expect(JSON.parse(call![1]!.body as string)).toMatchObject({
      provider: "google",
      model: "configured-google-model",
      configuration: { size: "1536x1024", n: 1 },
    });
    expect(
      Object.keys(JSON.parse(call![1]!.body as string).configuration),
    ).toEqual(["size", "n"]);
  });
  it("drops unsupported stale settings and clamps image count for Google capabilities", () => {
    expect(imageSizeLabel("1536x1024", true)).toBe("3:2 · Landscape");
    expect(imageSizeLabel("1024x1536", true)).toBe("2:3 · Portrait");
    expect(
      imageConfiguration(
        {
          sizes: ["1024x1024", "1536x1024", "1024x1536"],
          max_images: 1,
          seed: false,
          negative_prompt: false,
        },
        { size: "512x512", count: 4, seed: "42", negative: "blur" },
      ),
    ).toEqual({ size: "1024x1024", n: 1 });
    expect(
      capability(
        {
          providers: [
            {
              kind: "image",
              provider: "google",
              model: "configured-google-model",
              available: true,
            },
          ],
          capabilities: { google: { sizes: ["1024x1024"], max_images: 1 } },
        },
        "image",
      ),
    ).toMatchObject({
      provider: "google",
      model: "configured-google-model",
      capabilities: { max_images: 1 },
    });
  });
  it("submits only supported provider configuration and reports real job failures", async () => {
    const job = {
      id: "job-unit",
      status: "FAILED",
      original_prompt: "A garden",
      created_at: new Date().toISOString(),
      images: [],
      error_message: "Provider rejected request",
    };
    const fetch = vi.fn((url: string, options?: RequestInit) =>
      Promise.resolve(
        new Response(
          JSON.stringify(
            url.endsWith("/models/status")
              ? {
                  providers: [
                    {
                      kind: "image",
                      provider: "openai",
                      model: "configured-model",
                      available: true,
                    },
                  ],
                  capabilities: {
                    openai: { sizes: ["1024x1024"], max_images: 4 },
                  },
                }
              : url.includes("/generations")
                ? job
                : { items: [] },
          ),
        ),
      ),
    );
    vi.stubGlobal("fetch", fetch);
    render(wrapper(<Studio />));
    fireEvent.change(screen.getByLabelText("Describe the image you want"), {
      target: { value: "A garden" },
    });
    await waitFor(() =>
      expect(
        screen.getByRole("button", { name: "Generate image" }),
      ).toBeEnabled(),
    );
    fireEvent.change(screen.getByLabelText("Images"), {
      target: { value: "2" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Generate image" }));
    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Provider rejected request",
    );
    const call = fetch.mock.calls.find(
      ([url, options]) =>
        url.endsWith("/generations") && options?.method === "POST",
    );
    expect(JSON.parse(call![1]!.body as string)).toMatchObject({
      prompt: "A garden",
      provider: "openai",
      model: "configured-model",
      rag: false,
      enhance: false,
      configuration: { size: "1024x1024", n: 2 },
    });
    expect(
      Object.keys(JSON.parse(call![1]!.body as string).configuration),
    ).toEqual(["size", "n"]);
  });
  it("reads provider array and provider-specific capabilities", () => {
    expect(
      capability(
        {
          providers: [
            { kind: "image", provider: "diffusers", available: true },
          ],
          capabilities: { diffusers: { sizes: ["512x512"] } },
        },
        "image",
      ),
    ).toEqual({
      kind: "image",
      provider: "diffusers",
      available: true,
      capabilities: { sizes: ["512x512"] },
    });
  });
  it("does not enable unavailable transcription", () => {
    render(
      <VoiceInput
        available={false}
        reason="Whisper model is not installed"
        onText={vi.fn()}
      />,
    );
    expect(
      screen.getByRole("button", { name: "Start recording" }),
    ).toBeDisabled();
    expect(
      screen.getByText("Whisper model is not installed"),
    ).toBeInTheDocument();
  });
  it("displays actual source evidence and similarity", () => {
    render(
      <Sources
        items={[
          {
            chunk_id: "x",
            text_content: "A real extracted passage",
            similarity_score: 0.8123,
            metadata: { filename: "source.txt" },
          },
        ]}
      />,
    );
    expect(screen.getByText("A real extracted passage")).toBeInTheDocument();
    expect(screen.getByText("Similarity 0.812")).toBeInTheDocument();
  });
  it("shows microphone permission errors", async () => {
    Object.defineProperty(navigator, "mediaDevices", {
      value: {
        getUserMedia: vi.fn().mockRejectedValue(new Error("Permission denied")),
      },
      configurable: true,
    });
    vi.stubGlobal("MediaRecorder", function () {});
    render(<VoiceInput available onText={vi.fn()} />);
    fireEvent.click(screen.getByRole("button", { name: "Start recording" }));
    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Permission denied",
    );
  });
  it("preserves editable prompt while disabling unavailable generation", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn((url: string) =>
        Promise.resolve(
          new Response(
            JSON.stringify(
              url.endsWith("/models/status")
                ? {
                    providers: [
                      {
                        kind: "image",
                        provider: "disabled",
                        available: false,
                        reason: "Configure image provider",
                      },
                    ],
                  }
                : { items: [] },
            ),
          ),
        ),
      ),
    );
    render(wrapper(<Studio />));
    fireEvent.change(screen.getByLabelText("Describe the image you want"), {
      target: { value: "My own architectural idea" },
    });
    expect(screen.getByLabelText("Describe the image you want")).toHaveValue(
      "My own architectural idea",
    );
    expect(
      await screen.findByText("Configure image provider"),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: "Generate image" }),
    ).toBeDisabled();
  });
  it("requires a valid registration password", async () => {
    render(wrapper(<AuthPage registering />));
    fireEvent.change(screen.getByLabelText("Email"), {
      target: { value: "a@example.com" },
    });
    fireEvent.change(screen.getByLabelText("Name"), {
      target: { value: "Test" },
    });
    fireEvent.change(screen.getByLabelText("Password"), {
      target: { value: "short" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Create account" }));
    expect(
      await screen.findByText("Use at least 12 characters"),
    ).toBeInTheDocument();
  });
  it("does not reveal protected content to an unauthenticated user", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(() =>
        Promise.resolve(
          new Response(JSON.stringify({ detail: "Not authenticated" }), {
            status: 401,
          }),
        ),
      ),
    );
    render(
      wrapper(
        <AuthProvider>
          <Protected>
            <div>Private documents</div>
          </Protected>
        </AuthProvider>,
      ),
    );
    await waitFor(() =>
      expect(screen.queryByText("Loading…")).not.toBeInTheDocument(),
    );
    expect(screen.queryByText("Private documents")).not.toBeInTheDocument();
  });
  it("includes session credentials and exposes backend failures", async () => {
    const fetch = vi.fn(() =>
      Promise.resolve(
        new Response(JSON.stringify({ detail: "Owned resource not found" }), {
          status: 404,
        }),
      ),
    );
    vi.stubGlobal("fetch", fetch);
    await expect(api("/documents/private")).rejects.toEqual(
      new ApiError(404, "Owned resource not found"),
    );
    expect(fetch.mock.calls[0]).toEqual(
      expect.arrayContaining([
        expect.objectContaining({ credentials: "include" }),
      ]),
    );
  });
});
