import { api } from "@/lib/api";
import type { APIResponse } from "@/features/shared/types";

export interface Occupant {
  occupant_id: number;
  customer_id: number;
  full_name: string;
  cccd: string | null;
  date_of_birth: string | null;
  gender: string | null;
  permanent_address: string | null;
  relationship_to_host: string;
  already_registered_elsewhere: boolean;
  registration_confirmed_at: string | null;
  confirmation_note: string | null;
}

export interface Declaration {
  declaration_id: number;
  room_id: number;
  room_number: string;
  contract_id: number | null;
  landlord_account_id: number;
  status: "DRAFT" | "SUBMITTED" | "CONFIRMED" | "EXPIRED";
  submitted_at: string | null;
  expires_at: string | null;
  ct01_pdf_path: string | null;
  notes: string | null;
  occupants: Occupant[];
}

export const residenceApi = {
  list: (params?: { room_id?: number }) =>
    api.get<APIResponse>("/residence/declarations", { params }),

  get: (id: number) =>
    api.get<APIResponse>(`/residence/declarations/${id}`),

  create: (body: { room_id: number; contract_id?: number | null; notes?: string | null; validity_days?: number }) =>
    api.post<APIResponse>("/residence/declarations", body),

  addOccupant: (declarationId: number, body: {
    customer_id: number;
    relationship_to_host?: string;
    already_registered_elsewhere?: boolean;
    confirmation_note?: string | null;
  }) =>
    api.post<APIResponse>(`/residence/declarations/${declarationId}/occupants`, body),

  markOccupant: (declarationId: number, occupantId: number, body: {
    already_registered: boolean;
    confirmation_note?: string | null;
  }) =>
    api.patch<APIResponse>(`/residence/declarations/${declarationId}/occupants/${occupantId}`, body),

  finalize: (id: number) =>
    api.post<APIResponse>(`/residence/declarations/${id}/finalize`, {}),

  myResidence: () => api.get<APIResponse>("/residence/my-residence"),
};
