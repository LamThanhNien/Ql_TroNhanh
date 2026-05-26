"use client";

import { useState } from "react";
import Link from "next/link";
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
  UserCheck,
  UserX,
  KeyRound,
} from "lucide-react";

import { dashboardApi } from "@/features/dashboard/api";
import { accountsApi } from "@/features/accounts/api";
import type { AccountResponse } from "@/features/accounts/types";
import { logsApi } from "@/features/logs/api";
import type { ActivityLogResponse } from "@/features/logs/types";
import {
  formatLogAction,
  formatLogActor,
  formatLogTargetType,
} from "@/features/logs/utils";
import { extractData } from "@/lib/api";
import { formatCurrency, formatDateTime, getRoleName } from "@/lib/utils";
import { useAuth } from "@/lib/auth";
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
import { Button } from "@/components/ui/button";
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

const ROOM_STATUS_COLORS = ["#10b981", "#4f46e5", "#f59e0b"];
const ROOM_STATUS_LABELS = ["Trống", "Đang thuê", "Bảo trì"];

const ADMIN_ROLE_COLORS = ["#4f46e5", "#10b981", "#f59e0b"];
const currentYear = new Date().getFullYear();
const YEAR_OPTIONS = Array.from({ length: 5 }, (_, i) => currentYear - i);

// ─── Helper Components ────────────────────────────────────────────────────────

function SummaryCardSkeleton() {
  return (
    <Card className="rounded-2xl">
      <CardHeader className="pb-2">
        <Skeleton className="h-4 w-32 rounded-lg" />
      </CardHeader>
      <CardContent>
        <Skeleton className="h-8 w-24 mb-1 rounded-lg" />
        <Skeleton className="h-3 w-20 rounded-lg" />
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
    <Card className="rounded-2xl card-hover">
      <CardHeader className="pb-2">
        <div className="flex items-center justify-between">
          <CardDescription className="text-[13px] font-semibold">{title}</CardDescription>
          <div className={`rounded-xl p-2.5 ${iconBg}`}>{icon}</div>
        </div>
      </CardHeader>
      <CardContent>
        <div className="text-[24px] font-bold">{value}</div>
        {description && (
          <p className="text-[13px] text-muted-foreground mt-1">{description}</p>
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
    <div className="rounded-xl border bg-card p-3 shadow-lg text-[14px]">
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
    <div className="rounded-xl border bg-card p-3 shadow-lg text-[14px]">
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
    <div className="rounded-xl border bg-card p-3 shadow-lg text-[14px]">
      <p>
        {payload[0].name}: <span className="font-semibold">{payload[0].value} phòng</span>
      </p>
    </div>
  );
}

// ─── Main Page ────────────────────────────────────────────────────────────────

function CountTooltip({
  active,
  payload,
  label,
}: {
  active?: boolean;
  payload?: Array<{ name?: string; value?: number; color?: string }>;
  label?: string;
}) {
  if (!active || !payload?.length) return null;
  return (
    <div className="rounded-xl border bg-card p-3 shadow-lg text-[14px]">
      {label ? <p className="font-semibold mb-1">{label}</p> : null}
      {payload.map((entry, index) => (
        <p key={`${entry.name ?? "item"}-${index}`} style={{ color: entry.color }}>
          {entry.name}: {(entry.value ?? 0).toLocaleString("vi-VN")}
        </p>
      ))}
    </div>
  );
}

function toTimestamp(value?: string) {
  if (!value) return 0;
  const normalized = value.includes("T") ? value : value.replace(" ", "T");
  const time = new Date(normalized).getTime();
  return Number.isNaN(time) ? 0 : time;
}

export default function DashboardPage() {
  const [chartYear, setChartYear] = useState<number>(currentYear);
  const { isAdmin } = useAuth();
  const adminMode = isAdmin();

  // ── Data fetching ──
  const {
    data: summary,
    isLoading: summaryLoading,
    isError: summaryError,
  } = useQuery({
    queryKey: ["dashboard", "summary"],
    queryFn: () => dashboardApi.summary().then(extractData<DashboardSummary>),
    staleTime: 60_000,
    enabled: !adminMode,
  });

  const {
    data: revenueRaw,
    isLoading: revenueLoading,
  } = useQuery({
    queryKey: ["dashboard", "revenue", chartYear],
    queryFn: () =>
      dashboardApi.revenue({ year: chartYear }).then(extractData<RevenueItem[]>),
    staleTime: 60_000,
    enabled: !adminMode,
  });

  const {
    data: roomStatus,
    isLoading: roomStatusLoading,
  } = useQuery({
    queryKey: ["dashboard", "room-status"],
    queryFn: () => dashboardApi.roomStatus().then(extractData<RoomStatusData>),
    staleTime: 60_000,
    enabled: !adminMode,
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
    enabled: !adminMode,
  });

  const {
    data: adminAccounts = [],
    isLoading: adminAccountsLoading,
    isError: adminAccountsError,
  } = useQuery({
    queryKey: ["dashboard", "admin", "accounts-overview"],
    queryFn: () =>
      accountsApi
        .list({ page: 1, page_size: 200 })
        .then(extractData<AccountResponse[]>),
    staleTime: 60_000,
    enabled: adminMode,
  });

  const {
    data: adminLogs = [],
    isLoading: adminLogsLoading,
    isError: adminLogsError,
  } = useQuery({
    queryKey: ["dashboard", "admin", "activity-logs"],
    queryFn: () =>
      logsApi.list({ page: 1, page_size: 60 }).then(extractData<ActivityLogResponse[]>),
    staleTime: 30_000,
    enabled: adminMode,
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

  const totalAccounts = adminAccounts.length;
  const activeAccounts = adminAccounts.filter((account) => account.status === 1).length;
  const lockedAccounts = totalAccounts - activeAccounts;
  const requirePasswordReset = adminAccounts.filter(
    (account) => Number(account.must_change_password) === 1
  ).length;

  const roleChartData = [
    {
      name: getRoleName(0),
      value: adminAccounts.filter((account) => account.role === 0).length,
    },
    {
      name: getRoleName(1),
      value: adminAccounts.filter((account) => account.role === 1).length,
    },
    {
      name: getRoleName(2),
      value: adminAccounts.filter((account) => account.role === 2).length,
    },
  ].filter((item) => item.value > 0);

  const actionStatsMap = adminLogs.reduce<Record<string, number>>((acc, log) => {
    const key = log.action?.trim() ? log.action : "UNKNOWN";
    acc[key] = (acc[key] ?? 0) + 1;
    return acc;
  }, {});

  const actionChartData = Object.entries(actionStatsMap)
    .map(([action, count]) => ({ action, label: formatLogAction(action), count }))
    .sort((a, b) => b.count - a.count)
    .slice(0, 6);

  const recentLogs = [...adminLogs]
    .sort((a, b) => toTimestamp(b.created_date) - toTimestamp(a.created_date))
    .slice(0, 8);

  // ── Year selector shared between revenue & utility charts ──
  const yearSelector = (
    <Select
      value={String(chartYear)}
      onValueChange={(val) => setChartYear(Number(val))}
    >
      <SelectTrigger className="w-28 h-9 text-[14px] rounded-xl">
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

  if (adminMode) {
    return (
      <div className="space-y-6 animate-fade-in">
        <PageHeader
          title="Tổng quan quản trị"
          description="Theo dõi tài khoản và hoạt động hệ thống theo thời gian thực"
        />

        {(adminAccountsError || adminLogsError) && (
          <div className="flex items-center gap-2 text-destructive text-sm">
            <AlertCircle className="h-4 w-4" />
            Không thể tải đầy đủ dữ liệu giám sát. Vui lòng thử lại.
          </div>
        )}

        <section className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
          <SummaryCard
            title="Tổng tài khoản"
            value={totalAccounts}
            description="Tất cả tài khoản trong hệ thống"
            icon={<Users className="h-4 w-4" />}
            iconBg="bg-blue-100 text-blue-600 dark:bg-blue-900/30 dark:text-blue-400"
          />
          <SummaryCard
            title="Đang hoạt động"
            value={activeAccounts}
            description="Tài khoản trạng thái hoạt động"
            icon={<UserCheck className="h-4 w-4" />}
            iconBg="bg-green-100 text-green-600 dark:bg-green-900/30 dark:text-green-400"
          />
          <SummaryCard
            title="Đã khóa"
            value={lockedAccounts}
            description="Tài khoản tạm khóa"
            icon={<UserX className="h-4 w-4" />}
            iconBg="bg-red-100 text-red-600 dark:bg-red-900/30 dark:text-red-400"
          />
          <SummaryCard
            title="Cần đổi mật khẩu"
            value={requirePasswordReset}
            description="Cần đăng nhập đổi mật khẩu"
            icon={<KeyRound className="h-4 w-4" />}
            iconBg="bg-amber-100 text-amber-600 dark:bg-amber-900/30 dark:text-amber-400"
          />
        </section>

        <section className="grid grid-cols-1 gap-4 xl:grid-cols-2">
          <Card className="rounded-2xl">
            <CardHeader className="pb-2">
              <CardTitle className="text-base font-semibold">Phân bố vai trò</CardTitle>
              <CardDescription>Tỷ lệ tài khoản theo từng nhóm vai trò</CardDescription>
            </CardHeader>
            <CardContent>
              {adminAccountsLoading ? (
                <ChartSkeleton height={280} />
              ) : roleChartData.length === 0 ? (
                <p className="text-sm text-muted-foreground">Chưa có dữ liệu tài khoản.</p>
              ) : (
                <>
                  <ResponsiveContainer width="100%" height={220}>
                    <PieChart>
                      <Pie
                        data={roleChartData}
                        cx="50%"
                        cy="50%"
                        innerRadius={56}
                        outerRadius={88}
                        paddingAngle={3}
                        dataKey="value"
                      >
                        {roleChartData.map((_, index) => (
                          <Cell
                            key={`admin-role-${index}`}
                            fill={ADMIN_ROLE_COLORS[index % ADMIN_ROLE_COLORS.length]}
                          />
                        ))}
                      </Pie>
                      <Tooltip content={<CountTooltip />} />
                    </PieChart>
                  </ResponsiveContainer>
                  <div className="mt-2 space-y-2">
                    {roleChartData.map((item, index) => (
                      <div key={item.name} className="flex items-center justify-between text-sm">
                        <div className="flex items-center gap-2">
                          <span
                            className="inline-block h-3 w-3 rounded-full"
                            style={{ backgroundColor: ADMIN_ROLE_COLORS[index % ADMIN_ROLE_COLORS.length] }}
                          />
                          <span className="text-muted-foreground">{item.name}</span>
                        </div>
                        <span className="font-semibold">{item.value}</span>
                      </div>
                    ))}
                  </div>
                </>
              )}
            </CardContent>
          </Card>

          <Card className="rounded-2xl">
            <CardHeader className="pb-2">
              <CardTitle className="text-base font-semibold">Tần suất hành động</CardTitle>
              <CardDescription>Top hành động hệ thống xuất hiện nhiều nhất</CardDescription>
            </CardHeader>
            <CardContent>
              {adminLogsLoading ? (
                <ChartSkeleton height={280} />
              ) : actionChartData.length === 0 ? (
                <p className="text-sm text-muted-foreground">Chưa có dữ liệu hoạt động.</p>
              ) : (
                <ResponsiveContainer width="100%" height={280}>
                  <BarChart
                    data={actionChartData}
                    margin={{ top: 8, right: 16, left: 0, bottom: 0 }}
                  >
                    <CartesianGrid strokeDasharray="3 3" className="stroke-muted" />
                    <XAxis
                      dataKey="label"
                      tickFormatter={(value) => String(value).slice(0, 18)}
                      tick={{ fontSize: 11 }}
                      tickLine={false}
                      axisLine={false}
                    />
                    <YAxis
                      allowDecimals={false}
                      tick={{ fontSize: 11 }}
                      tickLine={false}
                      axisLine={false}
                    />
                    <Tooltip content={<CountTooltip label="Hành động" />} />
                    <Bar dataKey="count" name="Lần xuất hiện" fill="#4f46e5" radius={[6, 6, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              )}
            </CardContent>
          </Card>
        </section>

        <section className="grid grid-cols-1 gap-4 xl:grid-cols-2">
          <Card className="rounded-2xl">
            <CardHeader className="pb-2">
              <CardTitle className="text-base font-semibold">Hoạt động gần đây</CardTitle>
              <CardDescription>Nhật ký hệ thống mới nhất</CardDescription>
            </CardHeader>
            <CardContent className="space-y-3">
              {adminLogsLoading ? (
                Array.from({ length: 4 }).map((_, index) => (
                  <Skeleton key={index} className="h-16 w-full rounded-md" />
                ))
              ) : recentLogs.length === 0 ? (
                <p className="text-sm text-muted-foreground">Chưa có nhật ký hoạt động.</p>
              ) : (
                recentLogs.map((log, index) => (
                    <div key={`${log.log_id}-${index}`} className="rounded-xl border px-3 py-2.5">
                      <div className="flex items-center justify-between gap-2">
                      <p className="text-sm font-medium">{formatLogAction(log.action)}</p>
                      <span className="text-xs text-muted-foreground">
                        {formatDateTime(log.created_date)}
                      </span>
                    </div>
                    <p className="mt-1 text-xs text-muted-foreground">
                      {formatLogActor(log.username)} • {formatLogTargetType(log.target_type)}
                      {log.target_id ? ` #${log.target_id}` : ""}
                    </p>
                  </div>
                ))
              )}
            </CardContent>
          </Card>

          <Card className="rounded-2xl">
            <CardHeader className="pb-2">
              <CardTitle className="text-base font-semibold">Lối tắt quản trị</CardTitle>
              <CardDescription>Truy cập nhanh các khu vực quan trọng</CardDescription>
            </CardHeader>
            <CardContent className="grid grid-cols-1 gap-3 sm:grid-cols-2">
              <Button asChild variant="outline" className="justify-start rounded-xl h-11 text-[15px] btn-press">
                <Link href="/accounts">Quản lý tài khoản</Link>
              </Button>
              <Button asChild variant="outline" className="justify-start rounded-xl h-11 text-[15px] btn-press">
                <Link href="/config">Cấu hình hệ thống</Link>
              </Button>
              <Button asChild variant="outline" className="justify-start rounded-xl h-11 text-[15px] btn-press sm:col-span-2">
                <Link href="/logs">Theo dõi nhật ký hệ thống</Link>
              </Button>
            </CardContent>
          </Card>
        </section>
      </div>
    );
  }

  return (
    <div className="space-y-6 animate-fade-in">
      <PageHeader
        title="Tổng quan"
        description="Thống kê tổng hợp về tình trạng nhà trọ"
      />

      {adminMode && (
        <Card>
          <CardHeader className="pb-3">
            <CardTitle className="text-base font-semibold">Lối tắt quản trị</CardTitle>
            <CardDescription>
              Các mục quản trị chính dành cho quản trị viên để thao tác nhanh và gọn.
            </CardDescription>
          </CardHeader>
          <CardContent className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <Button asChild variant="outline" className="justify-start">
              <Link href="/accounts">Quản lý tài khoản</Link>
            </Button>
            <Button asChild variant="outline" className="justify-start">
              <Link href="/config">Cấu hình hệ thống</Link>
            </Button>
          </CardContent>
        </Card>
      )}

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

      {!adminMode && (
      <>
      {/* ── Charts Row 1: Revenue + Room Status ── */}
      <section className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        {/* Revenue Bar Chart */}
        <Card className="lg:col-span-2 rounded-2xl">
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
                  <Bar dataKey="paid" name="paid" fill="#10b981" radius={[6, 6, 0, 0]} />
                  <Bar dataKey="unpaid" name="unpaid" fill="#ef4444" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            )}
          </CardContent>
        </Card>

        {/* Room Status Donut Chart */}
        <Card className="rounded-2xl">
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
        <Card className="rounded-2xl">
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
      </>
      )}
    </div>
  );
}
