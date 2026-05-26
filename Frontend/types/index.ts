// Re-export all types from feature modules for backward compatibility.
// New code should import directly from @/features/<feature>/types.

// Common
export type { PaginationMeta, APIResponse } from "@/features/shared/types";

// Auth
export type {
  LoginRequest, CurrentUser,
} from "@/features/auth/types";

// Account
export type { AccountResponse, AccountCreate, AccountUpdate } from "@/features/accounts/types";

// Room
export type { RoomResponse, RoomCreate, RoomUpdate } from "@/features/rooms/types";

// Customer
export type {
  AutoContractData, CustomerResponse, CustomerCreate, CustomerUpdate,
} from "@/features/customers/types";

// Contract
export type {
  ContractResponse, ContractCreate, ContractUpdate, ContractRenew,
} from "@/features/contracts/types";

// Service
export type { ServiceResponse, ServiceCreate, ServiceUpdate } from "@/features/services/types";

// Utilities
export type {
  SoDienNuocResponse, SoDienNuocCreate, BulkRecord, SoDienNuocBulk,
} from "@/features/utilities/types";

// Bill
export type { BillDetailResponse, BillResponse, BillGenerate } from "@/features/bills/types";

// Payment
export type { PaymentResponse, PaymentCreate } from "@/features/payments/types";

// Request
export type {
  RequestResponse, RequestCreate, RequestStatusUpdate,
} from "@/features/requests/types";

// Notification
export type {
  NotificationResponse, NotificationCreate, NotificationBroadcast,
} from "@/features/notifications/types";

// Config
export type { ConfigResponse, ConfigUpdate } from "@/features/config/types";

// Dashboard
export type { DashboardStats } from "@/features/dashboard/types";
