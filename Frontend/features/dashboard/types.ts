export interface DashboardStats {
  total_rooms: number;
  occupied_rooms: number;
  empty_rooms: number;
  monthly_revenue: number;
  unpaid_bills: number;
  active_contracts: number;
  expiring_contracts: number;
}

export interface MonthlyRevenue {
  month: number;
  total_amount: number;
  total_paid: number;
}

export interface RoomStatusSummary {
  empty: number;
  rented: number;
  maintenance: number;
}

export interface MonthlyUtility {
  month: number;
  total_electric: number;
  total_water: number;
}

export interface UnpaidSummary {
  total_unpaid_count: number;
  total_unpaid_amount: number;
}
