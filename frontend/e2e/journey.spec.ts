import { test, expect } from "@playwright/test";
test("real API registration, persisted knowledge, provider-aware controls, logout protection", async ({
  page,
}) => {
  const email = `browser-${Date.now()}@example.com`;
  const prohibitedCalls: string[] = [];
  await page.route(
    /\/api\/v1\/(?:generations|transcription|prompts\/enhance|evaluation\/runs)(?:\/|$)/,
    async (route) => {
      if (route.request().method() === "POST") {
        prohibitedCalls.push(new URL(route.request().url()).pathname);
        await route.abort("blockedbyclient");
      } else await route.continue();
    },
  );
  await page.goto("/register");
  await page.getByLabel("Name", { exact: true }).fill("Browser verification");
  await page.getByLabel("Email", { exact: true }).fill(email);
  await page
    .getByLabel("Password", { exact: true })
    .fill("Browser-test-password-42!");
  await page
    .getByRole("button", { name: "Create account", exact: true })
    .click();
  await expect(page).toHaveURL("/app");
  const statusResponse = await page.request.get("/api/v1/models/status");
  expect(statusResponse.ok()).toBeTruthy();
  const providerStatus = await statusResponse.json();
  const imageProvider = providerStatus.providers.find(
    (provider: any) => provider.kind === "image",
  );
  const voiceProvider = providerStatus.providers.find(
    (provider: any) => provider.kind === "transcription",
  );
  const embeddings = providerStatus.providers.find(
    (provider: any) => provider.kind === "embedding",
  );
  const localEmbedding = [
    "sentence-transformers",
    "local",
    "disabled",
  ].includes(embeddings?.provider);
  const safeUpload =
    localEmbedding ||
    process.env.E2E_ALLOW_AI_INGESTION === "true" ||
    process.env.E2E_WORKER_STOPPED === "true";
  await expect(
    page.getByText("Generated images", { exact: true }),
  ).toBeVisible();
  await page
    .getByRole("link", { name: "Knowledge library", exact: true })
    .click();
  await page
    .getByLabel("Name", { exact: true })
    .fill("Browser integration sources");
  await page
    .getByLabel("Description", { exact: true })
    .fill("Actual API persistence verification");
  await page
    .getByRole("button", { name: "Create knowledge base", exact: true })
    .click();
  await page
    .getByRole("link")
    .filter({ hasText: "Browser integration sources" })
    .click();
  if (safeUpload) {
    await page.getByLabel("Upload document", { exact: true }).setInputFiles({
      name: "browser-source.txt",
      mimeType: "text/plain",
      buffer: Buffer.from(
        "The reference garden has a central courtyard, sandstone paths, and a blue tiled fountain. Its planting includes lavender and drought tolerant grasses.",
      ),
    });
    await expect(
      page.getByText("browser-source.txt", { exact: true }),
    ).toBeVisible();
    await page.reload();
    await expect(
      page.getByText("browser-source.txt", { exact: true }),
    ).toBeVisible();
    await page.getByRole("button", { name: "Inspect", exact: true }).click();
    await expect(page.locator(".document-text")).toBeVisible();
    if (process.env.E2E_VERIFY_LOCAL_RETRIEVAL === "true") {
      expect(
        localEmbedding,
        "Local retrieval verification must use a local embedding provider",
      ).toBeTruthy();
      await expect(page.getByText("INDEXED", { exact: true })).toBeVisible({
        timeout: 45000,
      });
      await page
        .getByLabel("Search document chunks")
        .fill("blue tiled courtyard fountain");
      await page
        .getByRole("button", { name: "Search sources", exact: true })
        .click();
      await expect(page.locator(".source").first()).toContainText(
        "blue tiled fountain",
      );
    }
  } else {
    test.info().annotations.push({
      type: "cost-control",
      description:
        "Document upload omitted because embedding provider is remote/unknown; no remote ingestion was authorized.",
    });
    await page.reload();
    await expect(
      page.getByRole("heading", { name: "Browser integration sources" }),
    ).toBeVisible();
  }
  await page
    .getByRole("link", { name: "Creative studio", exact: true })
    .click();
  await page
    .getByLabel("Describe the image you want")
    .fill("A garden courtyard based on my sources");
  const generateButton = page.getByRole("button", {
    name: "Generate image",
    exact: true,
  });
  if (imageProvider?.available) await expect(generateButton).toBeEnabled();
  else await expect(generateButton).toBeDisabled();
  await page.getByRole("button", { name: "Use voice input" }).click();
  const recordButton = page.getByRole("button", { name: "Start recording" });
  if (voiceProvider?.available) await expect(recordButton).toBeEnabled();
  else await expect(recordButton).toBeDisabled();
  await page.screenshot({
    path: "../docs/evidence/studio-desktop.png",
    fullPage: true,
  });
  await page.setViewportSize({ width: 390, height: 844 });
  await expect(
    page.getByRole("button", { name: "Toggle navigation" }),
  ).toBeVisible();
  await expect(page.locator(".sidebar")).not.toBeVisible();
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= window.innerWidth,
    ),
  ).toBeTruthy();
  expect(
    (await page.getByLabel("Describe the image you want").boundingBox())!.x,
  ).toBeGreaterThanOrEqual(0);
  await page.screenshot({
    path: "../docs/evidence/studio-mobile.png",
    fullPage: true,
    animations: "disabled",
  });
  await page.setViewportSize({ width: 1280, height: 900 });
  await page.getByRole("link", { name: "Settings", exact: true }).click();
  await page.getByLabel("Use knowledge grounding by default").check();
  await page.getByRole("button", { name: "Save preferences" }).click();
  await expect(
    page.getByText(
      "Preferences saved. New studio sessions will use these defaults.",
    ),
  ).toBeVisible();
  await page
    .getByRole("link", { name: "Creative studio", exact: true })
    .click();
  await expect(
    page.getByRole("checkbox", { name: "Ground in your knowledge" }),
  ).toBeChecked();
  await page.getByRole("button", { name: "Light theme", exact: true }).click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "light");
  await page.screenshot({
    path: "../docs/evidence/studio-light.png",
    fullPage: true,
  });
  await page.getByRole("button", { name: "Dark theme", exact: true }).click();
  await page.getByRole("link", { name: "Gallery", exact: true }).click();
  await expect(
    page.getByText("Your collection starts with an idea."),
  ).toBeVisible();
  await page.getByRole("button", { name: "Sign out", exact: true }).click();
  await expect(page).toHaveURL("/login");
  await page.goto("/app/knowledge");
  await expect(page).toHaveURL("/login");
  const cleanupLogin = await page.request.post("/api/v1/auth/login", {
    data: { email, password: "Browser-test-password-42!" },
    headers: { Origin: new URL(page.url()).origin },
  });
  expect(cleanupLogin.ok()).toBeTruthy();
  const cleanup = await page.request.delete("/api/v1/users/me", {
    headers: { Origin: new URL(page.url()).origin },
  });
  expect(cleanup.status()).toBe(204);
  expect(
    prohibitedCalls,
    "Browser suite must not call AI-producing endpoints",
  ).toEqual([]);
});
test("mobile landing and sign-in navigation", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  await page.screenshot({
    path: "../docs/evidence/landing-mobile.png",
    fullPage: true,
  });
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= window.innerWidth,
    ),
  ).toBeTruthy();
  await expect(
    page.getByRole("heading", { name: "Turn knowledge into visuals." }),
  ).toBeVisible();
  await page.getByRole("link", { name: "Start creating" }).click();
  await expect(
    page.getByRole("heading", { name: "Make room for your ideas." }),
  ).toBeVisible();
  await page.setViewportSize({ width: 1280, height: 900 });
  await page.goto("/");
  await page.screenshot({
    path: "../docs/evidence/landing-desktop.png",
    fullPage: true,
  });
});
