import type { ComparisonResult, QuestionAnswer, UploadResult } from "./types";

async function parseResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    let detail = `Request failed (${response.status})`;
    try {
      const body = await response.json();
      if (typeof body.detail === "string") detail = body.detail;
    } catch {
      // Keep the HTTP status when the server does not return JSON.
    }
    throw new Error(detail);
  }
  return response.json() as Promise<T>;
}

export async function uploadAnalysis(
  original: File,
  revised: File,
  supporting: File[],
): Promise<UploadResult> {
  const form = new FormData();
  form.append("original", original);
  form.append("revised", revised);
  supporting.forEach((file) => form.append("supporting", file));
  return parseResponse<UploadResult>(
    await fetch("/api/analyses", { method: "POST", body: form }),
  );
}

export async function compareAnalysis(runId: string): Promise<ComparisonResult> {
  return parseResponse<ComparisonResult>(
    await fetch(`/api/analyses/${encodeURIComponent(runId)}/compare`, {
      method: "POST",
    }),
  );
}

export async function askAboutChange(
  runId: string,
  changeId: number,
  question: string,
): Promise<QuestionAnswer> {
  return parseResponse<QuestionAnswer>(
    await fetch(`/api/analyses/${encodeURIComponent(runId)}/questions`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ change_id: changeId, question }),
    }),
  );
}
