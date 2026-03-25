import { Client, ClientPulse } from "@/data/mockData";

const API_BASE_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

async function fetchApi<T>(endpoint: string, options?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${endpoint}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...options?.headers,
    },
  });

  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: "Unknown error" }));
    throw new Error(error.detail || `API error: ${response.status}`);
  }

  return response.json();
}

// ============ Client APIs ============

export async function getClients(): Promise<Client[]> {
  return fetchApi<Client[]>("/api/clients");
}

export async function getClient(clientId: string): Promise<Client> {
  return fetchApi<Client>(`/api/clients/${clientId}`);
}

export interface CreateClientRequest {
  name: string;
  owner: string;
  tier: "Enterprise" | "Growth" | "Startup";
  keywords: string[];
}

export async function createClient(data: CreateClientRequest): Promise<{ id: string }> {
  return fetchApi<{ id: string }>("/api/clients", {
    method: "POST",
    body: JSON.stringify(data),
  });
}

export async function updateClient(
  clientId: string,
  data: { name?: string; owner?: string; tier?: string; risk?: string }
): Promise<void> {
  return fetchApi(`/api/clients/${clientId}`, {
    method: "PATCH",
    body: JSON.stringify(data),
  });
}

export async function archiveClient(clientId: string): Promise<void> {
  return fetchApi(`/api/clients/${clientId}/archive`, {
    method: "POST",
  });
}

export async function deleteClient(clientId: string): Promise<void> {
  return fetchApi(`/api/clients/${clientId}`, {
    method: "DELETE",
  });
}

// ============ Message APIs ============

export interface ManualMessageRequest {
  client_id: string;
  source: "slack" | "gmail" | "zoom" | "phone" | "other";
  sender: string;
  content: string;
}

export async function addManualMessage(data: ManualMessageRequest): Promise<void> {
  return fetchApi("/api/messages", {
    method: "POST",
    body: JSON.stringify(data),
  });
}

export interface ClientMessage {
  id: string;
  source: string;
  sender: string;
  content: string;
  timestamp: string;
  threadId?: string;
}

export async function getClientMessages(clientId: string): Promise<ClientMessage[]> {
  return fetchApi<ClientMessage[]>(`/api/clients/${clientId}/messages`);
}

// ============ Pulse APIs ============

export async function getClientPulse(clientId: string): Promise<ClientPulse> {
  return fetchApi<ClientPulse>(`/api/clients/${clientId}/pulse`);
}

export interface ActionItemUpdateRequest {
  client_id: string;
  action_id: string;
  status: "open" | "done" | "cancelled";
}

export async function updateActionItem(data: ActionItemUpdateRequest): Promise<void> {
  return fetchApi(`/api/clients/${data.client_id}/action-item`, {
    method: "POST",
    body: JSON.stringify(data),
  });
}

export interface NotesUpdateRequest {
  client_id: string;
  notes: string;
}

export async function updateInternalNotes(data: NotesUpdateRequest): Promise<void> {
  return fetchApi(`/api/clients/${data.client_id}/notes`, {
    method: "PATCH",
    body: JSON.stringify(data),
  });
}

// ============ Trend APIs ============

export interface TrendPoint {
  date: string;
  score: number;
}

export async function getClientTrend(clientId: string, days: number = 30): Promise<TrendPoint[]> {
  return fetchApi<TrendPoint[]>(`/api/clients/${clientId}/trend?days=${days}`);
}

// ============ Pipeline APIs ============

export async function runPipeline(): Promise<{ message: string; clients_updated: string[] }> {
  return fetchApi("/api/pipeline/run", {
    method: "POST",
  });
}

export async function refreshClientPulse(clientId: string): Promise<{ message: string; pulse: ClientPulse }> {
  return fetchApi(`/api/pipeline/refresh/${clientId}`, {
    method: "POST",
  });
}

// ============ Health Check ============

export async function healthCheck(): Promise<{ status: string; timestamp: string }> {
  return fetchApi("/api/health");
}
