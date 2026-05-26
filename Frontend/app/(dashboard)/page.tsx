"use client";

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  BarChart,
  Bar,
  LineChart,
  Line,
  PieChart,
  Pie,
  Cell,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from "recharts";
import {
  BedDouble,
  Users,
  Receipt,
  TrendingUp,
  AlertCircle,
  Wrench,
} from "lucide-react";

import { dashboardApi } from "@/features/dashboard/api";
import { extractData } from "@/lib/api";
import { formatCurrency } from "@/lib/utils";
import { PageHeader } from "@/components/shared/PageHeader";
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
  CardDescription,
} from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { Badge } from "@/components/ui/badge";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";

// ─── Types ───────────────────────────────────────────────────────────────────

interface DashboardSummary {
  total_rooms: number;
  occupied_rooms: number;
  empty_rooms: number;
  maintenance_rooms: number;
  total_customers: number;
  active_contracts: number;
  revenue_this_month: number;
  unpaid_bills: number;
  unpaid_amount: number;
  pending_requests: number;
}

interface RevenueItem {
  month: number;
  total: number;
  paid: number;
  unpaid: number;
}

interface RoomStatusData {
  empty: number;
  rented: number;
  maintenance: number;
}

interface UtilityItem {
  month: number;
  electric_usage: number;
  water_usage: number;
}

// ─── Constants ───────────────────────────────────────────────────────────────

const MONTH_LABELS = [
  "T1", "T2", "T3", "T4", "T5", "T6",
  "T7", "T8", "T9", "T10", "T11", "T12",
];

const ROOM_STATUS_COLORS = ["#22c55e", "#3b82f6", "#f59e0b"];
const ROOM_STATUS_LABELS = ["Trống", "Đang thuê", "Bảo trì"];

const currentYear = new Date().getFullYear();
const YEAR_OPTIONS = Array.from({ length: 5 }, (_, i) => currentYear - i);

// ─── Helper Components ────────────────────────────────────────────────────────

function SummaryCardSkeleton() {
  return (
    <Card>
      <CardHeader className="pb-2">
        <Skeleton className="h-4 w-32" />
      </CardHeader>
      <CardContent>
        <Skeleton className="h-8 w-24 mb-1" />
        <Skeleton className="h-3 w-20" />
      </CardContent>
    </Card>
  );
}

function ChartSkeleton({ height = 300 }: { height?: number }) {
  return (
    <div className="w-full" style={{ height }}>
      <Skeleton className="h-full w-full rounded-lg" />
    </div>
  );
}

interface SummaryCardProps {
  title: string;
  value: string | number;
  description?: string;
  icon: React.ReactNode;
  badge?: React.ReactNode;
  iconBg?: string;
}

function SummaryCard({
  title,
  value,
  description,
  icon,
  badge,
  iconBg = "bg-primary/10 text-primary",
}: SummaryCardProps) {
  return (
    <Card>
      <CardHeader className="pb-2">
        <div className="flex items-center justify-between">
          <CardDescription className="text-sm font-medium">{title}</CardDescription>
          <div className={`rounded-full p-2 ${iconBg}`}>{icon}</div>
        </div>
      </CardHeader>
      <CardContent>
        <div className="text-2xl font-bold">{value}</div>
        {description && (
          <p className="text-xs text-muted-foreground mt-1">{description}</p>
        )}
        {badge && <div className="mt-2">{badge}</div>}
      </CardContent>
    </Card>
  );
}

// ─── Custom Tooltip for Revenue Chart ────────────────────────────────────────

function RevenueTooltip({
  active,
  payload,
  label,
}: {
  active?: boolean;
  payload?: Array<{ name: string; value: number; color: string }>;
  label?: string;
}) {
  if (!active || !payload?.length) return null;
  return (
    <div className="rounded-lg border bg-background p-3 shadow-md text-sm">
      <p className="font-semibold mb-1">{label}</p>
      {payload.map((entry) => (
        <p key={entry.name} style={{ color: entry.color }}>
          {entry.name}: {formatCurrency(entry.value)}
        </p>
      ))}
    </div>
  );
}

// ─── Custom Tooltip for Utility Chart ────────────────────────────────────────

function UtilityTooltip({
  active,
  payload,
  label,
}: {
  active?: boolean;
  payload?: Array<{ name: string; value: number; color: string }>;
  label?: string;
}) {
  if (!active || !payload?.length) return null;
  return (
    <div className="rounded-lg border bg-background p-3 shadow-md text-sm">
      <p className="font-semibold mb-1">{label}</p>
      {payload.map((entry) => (
        <p key={entry.name} style={{ color: entry.color }}>
          {entry.name}: {entry.value.toLocaleString("vi-VN")} kWh/m³
        </p>
      ))}
    </div>
  );
}

// ─── Custom Tooltip for Donut Chart ──────────────────────────────────────────

function DonutTooltip({
  active,
  payload,
}: {
  active?: boolean;
  payload?: Array<{ name: string; value: number }>;
}) {
  if (!active || !payload?.length) return null;
  return (
    <div className="rounded-lg border bg-background p-3 shadow-md text-sm">
      <p>
        {payload[0].name}: <span className="font-semibold">{payload[0].value} phòng</span>
      </p>
    </div>
  );
}

// ─── Main Page ────────────────────────────────────────────────────────────────

export default function DashboardPage() {
  const [chartYear, setChartYear] = useState<number>(currentYear);

  // ── Data fetching ──
  const {
    data: summary,
    isLoading: summaryLoading,
    isError: summaryError,
  } = useQuery({
    queryKey: ["dashboard", "summary"],
    queryFn: () => dashboardApi.summary().then(extractData<DashboardSummary>),
    staleTime: 60_000,
  });

  const {
    data: revenueRaw,
    isLoading: revenueLoading,
  } = useQuery({
    queryKey: ["dashboard", "revenue", chartYear],
    queryFn: () =>
      dashboardApi.revenue({ year: chartYear }).then(extractData<RevenueItem[]>),
    staleTime: 60_000,
  });

  const {
    data: roomStatus,
    isLoading: roomStatusLoading,
  } = useQuery({
    queryKey: ["dashboard", "room-status"],
    queryFn: () => dashboardApi.roomStatus().then(extractData<RoomStatusData>),
    staleTime: 60_000,
  });

  const {
    data: utilityRaw,
    isLoading: utilityLoading,
  } = useQuery({
    queryKey: ["dashboard", "utility-chart", chartYear],
    queryFn: () =>
      dashboardApi
        .utilityChart({ year: chartYear })
        .then(extractData<UtilityItem[]>),
    staleTime: 60_000,
  });

  // ── Chart data transformation ──
  const revenueChartData = revenueRaw?.map((item) => ({
    ...item,
    name: `Th${item.month}`,
  })) ?? [];

  const roomStatusChartData = roomStatus
    ? [
        { name: "Trống", value: roomStatus.empty },
        { name: "Đang thuê", value: roomStatus.rented },
        { name: "Bảo trì", value: roomStatus.maintenance },
      ]
    : [];

  const utilityChartData = utilityRaw?.map((item) => ({
    ...item,
    name: `Th${item.month}`,
  })) ?? [];

  // ── Year selector shared between revenue & utility charts ──
  const yearSelector = (
    <Select
      value={String(chartYear)}
      onValueChange={(val) => setChartYear(Number(val))}
    >
      <SelectTrigger className="w-28 h-8 text-sm">
        <SelectValue />
      </SelectTrigger>
      <SelectContent>
        {YEAR_OPTIONS.map((y) => (
          <SelectItem key={y} value={String(y)}>
            Năm {y}
          </SelectItem>
        ))}
      </SelectContent>
    </Select>
  );

  return (
    <div className="space-y-6">
      <PageHeader
        title="Tổng quan"
        description="Thống kê tổng hợp về tình trạng nhà trọ"
      />

      {/* ── Summary Cards ── */}
      <section>
        <h2 className="text-lg font-semibold mb-3 text-muted-foreground uppercase tracking-wide text-xs">
          Thống kê chung
        </h2>
        {summaryError && (
          <div className="flex items-center gap-2 text-destructive text-sm mb-4">
            <AlertCircle className="h-4 w-4" />
            Không thể tải dữ liệu tổng quan. Vui lòng thử lại.
          </div>
        )}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {summaryLoading ? (
            Array.from({ length: 8 }).map((_, i) => <SummaryCardSkeleton key={i} />)
          ) : summary ? (
            <>
              <SummaryCard
                title="Tổng số phòng"
                value={summary.total_rooms}
                description={`${summary.occupied_rooms} đang thuê • ${summary.empty_rooms} trống`}
                icon={<BedDouble className="h-4 w-4" />}
                iconBg="bg-blue-100 text-blue-600 dark:bg-blue-900/30 dark:text-blue-400"
              />
              <SummaryCard
                title="Phòng đang thuê"
                value={summary.occupied_rooms}
                description={`${summary.active_contracts} hợp đồng hiệu lực`}
                icon={<BedDouble className="h-4 w-4" />}
                iconBg="bg-green-100 text-green-600 dark:bg-green-900/30 dark:text-green-400"
              />
              <SummaryCard
                title="Phòng trống"
                value={summary.empty_rooms}
                description="Sẵn sàng cho thuê"
                icon={<BedDouble className="h-4 w-4" />}
                iconBg="bg-gray-100 text-gray-500 dark:bg-gray-800 dark:text-gray-400"
              />
              <SummaryCard
                title="Phòng bảo trì"
                value={summary.maintenance_rooms}
                description="Đang sửa chữa"
                icon={<Wrench className="h-4 w-4" />}
                iconBg="bg-amber-100 text-amber-600 dark:bg-amber-900/30 dark:text-amber-400"
              />
              <SummaryCard
                title="Khách thuê"
                value={summary.total_customers}
                description="Tổng số khách thuê"
                icon={<Users className="h-4 w-4" />}
                iconBg="bg-purple-100 text-purple-600 dark:bg-purple-900/30 dark:text-purple-400"
              />
              <SummaryCard
                title="Doanh thu tháng này"
                value={formatCurrency(summary.revenue_this_month)}
                description="Tổng tiền đã thu"
                icon={<TrendingUp className="h-4 w-4" />}
                iconBg="bg-emerald-100 text-emerald-600 dark:bg-emerald-900/30 dark:text-emerald-400"
              />
              <SummaryCard
                title="Hóa đơn chưa thanh toán"
                value={summary.unpaid_bills}
                description={formatCurrency(summary.unpaid_amount)}
                icon={<Receipt className="h-4 w-4" />}
                iconBg="bg-red-100 text-red-600 dark:bg-red-900/30 dark:text-red-400"
                badge={
                  summary.unpaid_bills > 0 ? (
                    <Badge variant="destructive" className="text-xs">
                      Cần xử lý
                    </Badge>
                  ) : undefined
                }
              />
              <SummaryCard
                title="Yêu cầu chờ duyệt"
                value={summary.pending_requests}
                description="Yêu cầu từ khách thuê"
                icon={<AlertCircle className="h-4 w-4" />}
                iconBg="bg-orange-100 text-orange-600 dark:bg-orange-900/30 dark:text-orange-400"
                badge={
                  summary.pending_requests > 0 ? (
                    <Badge variant="outline" className="text-xs border-orange-400 text-orange-600">
                      Chờ xử lý
                    </Badge>
                  ) : undefined
                }
              />
            </>
          ) : null}
        </div>
      </section>

      {/* ── Charts Row 1: Revenue + Room Status ── */}
      <section className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        {/* Revenue Bar Chart */}
        <Card className="lg:col-span-2">
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <div>
              <CardTitle className="text-base font-semibold">Doanh thu theo tháng</CardTitle>
              <CardDescription>Tổng hợp thu nhập hàng tháng</CardDescription>
            </div>
            {yearSelector}
          </CardHeader>
          <CardContent>
            {revenueLoading ? (
              <ChartSkeleton height={300} />
            ) : (
              <ResponsiveContainer width="100%" height={300}>
                <BarChart
                  data={revenueChartData}
                  margin={{ top: 4, right: 16, left: 0, bottom: 0 }}
                >
                  <CartesianGrid strokeDasharray="3 3" className="stroke-muted" />
                  <XAxis
                    dataKey="name"
                    tick={{ fontSize: 12 }}
                    tickLine={false}
                    axisLine={false}
                  />
                  <YAxis
                    tick={{ fontSize: 11 }}
                    tickLine={false}
                    axisLine={false}
                    tickFormatter={(v) =>
                      v >= 1_000_000
                        ? `${(v / 1_000_000).toFixed(0)}tr`
                        : v >= 1_000
                        ? `${(v / 1_000).toFixed(0)}k`
                        : String(v)
                    }
                  />
                  <Tooltip content={<RevenueTooltip />} />
                  <Legend
                    wrapperStyle={{ fontSize: 12 }}
                    formatter={(value) => {
                      const map: Record<string, string> = {
                        paid: "Đã thanh toán",
                        unpaid: "Chưa thanh toán",
                        total: "Tổng",
                      };
                      return map[value] ?? value;
                    }}
                  />
                  <Bar dataKey="paid" name="paid" fill="#22c55e" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="unpaid" name="unpaid" fill="#f87171" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            )}
          </CardContent>
        </Card>

        {/* Room Status Donut Chart */}
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-base font-semibold">Trạng thái phòng</CardTitle>
            <CardDescription>Phân bổ tình trạng hiện tại</CardDescription>
          </CardHeader>
          <CardContent>
            {roomStatusLoading ? (
              <ChartSkeleton height={300} />
            ) : (
              <>
                <ResponsiveContainer width="100%" height={220}>
                  <PieChart>
                    <Pie
                      data={roomStatusChartData}
                      cx="50%"
                      cy="50%"
                      innerRadius={60}
                      outerRadius={90}
                      paddingAngle={3}
                      dataKey="value"
                    >
                      {roomStatusChartData.map((_, index) => (
                        <Cell
                          key={`cell-${index}`}
                          fill={ROOM_STATUS_COLORS[index % ROOM_STATUS_COLORS.length]}
                        />
                      ))}
                    </Pie>
                    <Tooltip content={<DonutTooltip />} />
                  </PieChart>
                </ResponsiveContainer>
                {/* Legend */}
                <div className="flex flex-col gap-2 mt-2">
                  {roomStatusChartData.map((item, index) => (
                    <div key={item.name} className="flex items-center justify-between text-sm">
                      <div className="flex items-center gap-2">
                        <span
                          className="inline-block h-3 w-3 rounded-full"
                          style={{ backgroundColor: ROOM_STATUS_COLORS[index] }}
                        />
                        <span className="text-muted-foreground">
                          {ROOM_STATUS_LABELS[index]}
                        </span>
                      </div>
                      <span className="font-semibold">{item.value} phòng</span>
                    </div>
                  ))}
                </div>
              </>
            )}
          </CardContent>
        </Card>
      </section>

      {/* ── Charts Row 2: Utility Line Chart ── */}
      <section>
        <Card>
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <div>
              <CardTitle className="text-base font-semibold">Tiêu thụ điện - nước</CardTitle>
              <CardDescription>Lượng tiêu thụ điện và nước theo tháng</CardDescription>
            </div>
            {yearSelector}
          </CardHeader>
          <CardContent>
            {utilityLoading ? (
              <ChartSkeleton height={280} />
            ) : (
              <ResponsiveContainer width="100%" height={280}>
                <LineChart
                  data={utilityChartData}
                  margin={{ top: 4, right: 16, left: 0, bottom: 0 }}
                >
                  <CartesianGrid strokeDasharray="3 3" className="stroke-muted" />
                  <XAxis
                    dataKey="name"
                    tick={{ fontSize: 12 }}
                    tickLine={false}
                    axisLine={false}
                  />
                  <YAxis
                    tick={{ fontSize: 11 }}
                    tickLine={false}
                    axisLine={false}
                    tickFormatter={(v) => v.toLocaleString("vi-VN")}
                  />
                  <Tooltip content={<UtilityTooltip />} />
                  <Legend
                    wrapperStyle={{ fontSize: 12 }}
                    formatter={(value) => {
                      const map: Record<string, string> = {
                        electric_usage: "Điện (kWh)",
                        water_usage: "Nước (m³)",
                      };
                      return map[value] ?? value;
                    }}
                  />
                  <Line
                    type="monotone"
                    dataKey="electric_usage"
                    name="electric_usage"
                    stroke="#f59e0b"
                    strokeWidth={2}
                    dot={{ r: 4, fill: "#f59e0b" }}
                    activeDot={{ r: 6 }}
                  />
                  <Line
                    type="monotone"
                    dataKey="water_usage"
                    name="water_usage"
                    stroke="#3b82f6"
                    strokeWidth={2}
                    dot={{ r: 4, fill: "#3b82f6" }}
                    activeDot={{ r: 6 }}
                  />
                </LineChart>
              </ResponsiveContainer>
            )}
          </CardContent>
        </Card>
      </section>
    </div>
  );
}
