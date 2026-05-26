"use client";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend } from "recharts";
import { useIotDeviceHistory } from "../hooks";

interface Props {
  deviceId: string;
}

export function DeviceHistoryChart({ deviceId }: Props) {
  const { data: records, isLoading, isError, error } = useIotDeviceHistory(deviceId, { limit: 50 });

  const chartData = (records ?? []).slice().reverse().map((record) => ({
    time: record.timestamp?.slice(11, 16) ?? "",
    electricity: record.electricity_delta,
    water: record.water_delta,
  }));

  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-base">Lịch sử tiêu thụ</CardTitle>
      </CardHeader>
      <CardContent>
        {isLoading ? (
          <div className="h-64 flex items-center justify-center text-muted-foreground">
            Đang tải...
          </div>
        ) : isError ? (
          <div className="h-64 flex items-center justify-center text-muted-foreground">
            {error instanceof Error ? error.message : "Không thể tải lịch sử tiêu thụ"}
          </div>
        ) : chartData.length === 0 ? (
          <div className="h-64 flex items-center justify-center text-muted-foreground">
            Chưa có dữ liệu
          </div>
        ) : (
          <ResponsiveContainer width="100%" height={280}>
            <LineChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" className="opacity-30" />
              <XAxis dataKey="time" fontSize={12} />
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
  );
}
