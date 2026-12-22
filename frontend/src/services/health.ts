import { apiGet } from "./api-client";

export interface Health {
  status: string;
}

export function getHealth(signal?: AbortSignal): Promise<Health> {
  return apiGet<Health>("/healthz", signal);
}
