import type { ModuleId, ModulePayload } from "./types";

// NEXT_PUBLIC_ vars are inlined into the browser bundle at build time.
// The fallback keeps `npm run dev` working with zero configuration.
export const API_BASE_URL = (process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000").replace(
  /\/$/,
  "",
);

export class ApiError extends Error {
  constructor(
    message: string,
    readonly status?: number,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

export async function fetchModule(id: ModuleId, signal?: AbortSignal): Promise<ModulePayload> {
  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}/api/modules/${id}`, { signal });
  } catch (error) {
    if (signal?.aborted) throw error;
    throw new ApiError("Could not reach the server.");
  }
  if (!response.ok) {
    throw new ApiError(`Server responded with ${response.status}.`, response.status);
  }
  return (await response.json()) as ModulePayload;
}
