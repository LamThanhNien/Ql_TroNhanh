"use client";

import { useState } from "react";
import { PageHeader } from "@/components/shared/PageHeader";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend } from "recharts";
import { IotHealthBadge } from "@/features/iot/components/IotHealthBadge";
import { CumulativeSummaryCards } from "@/features/iot/components/CumulativeSummaryCards";
import { useIotAggregation } from "@/features/iot/hooks";

export default function IotMonitoringPage() {
  const [period, setPeriod] = useState("hourly");
  const { data: aggregation, isLoading, isError, error } = useIotAggregation({ period });

  const chartData = (aggregation ?? []).map((item) => ({
    bucket: item.bucket?.slice(5, 16) ?? "",
    electricity: item.total_electricity,
    water: item.total_water,
    device: item.device_id,
  }));

  return (
    <div className="space-y-6 animate-fade-in">
      <PageHeader
        title="Giám sát IoT"
        description="Theo dõi tiêu thụ điện, nước theo thời gian thực"
        action={<IotHealthBadge />}
      />

      <CumulativeSummaryCards />

      <Card>
        <CardHeader className="flex flex-row items-center justify-between pb-3">
          <CardTitle className="text-base">Biểu đồ tổng hợp</CardTitle>
          <Select value={period} onValueChange={setPeriod}>
            <SelectTrigger className="w-[140px]">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="hourly">Theo giờ</SelectItem>
              <SelectItem value="daily">Theo ngày</SelectItem>
            </SelectContent>
          </Select>
        </CardHeader>
        <CardContent>
          {isLoading ? (
            <div className="h-64 flex items-center justify-center text-muted-foreground">
              Đang tải...
            </div>
          ) : isError ? (
            <div className="h-64 flex items-center justify-center text-muted-foreground">
              {error instanceof Error ? error.message : "Không thể tải dữ liệu giám sát IoT"}
            </div>
          ) : chartData.length === 0 ? (
            <div className="h-64 flex items-center justify-center text-muted-foreground">
              Chưa có dữ liệu
            </div>
          ) : (
            <ResponsiveContainer width="100%" height={320}>
              <LineChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" className="opacity-30" />
                <XAxis dataKey="bucket" fontSize={12} />
                <YAxis fontSize={12} />
                <Tooltip />
                <Legend />
                <Line type="monotone" dataKey="electricity" stroke="#f59e0b" name="Điện (kWh)" strokeWidth={2} dot={false} />
                <Line type="monotone" dataKey="water" stroke="#3b82f6" name="Nước (L)" strokeWidth={2} dot={false} />
              </LineChart>
            </ResponsiveContainer>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
