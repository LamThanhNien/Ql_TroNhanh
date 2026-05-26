"use client";

import { Wifi, WifiOff } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { useIotHealth } from "../hooks";

export function IotHealthBadge() {
  const { data, isError } = useIotHealth();
  const isHealthy = data?.status === "healthy" && !isError;

  return (
    <Badge
      className={
        isHealthy
          ? "bg-emerald-100 text-emerald-800 dark:bg-emerald-900/50 dark:text-emerald-300 border-0 gap-1.5"
          : "bg-red-100 text-red-800 dark:bg-red-900/50 dark:text-red-300 border-0 gap-1.5"
      }
    >
      {isHealthy ? <Wifi className="h-3.5 w-3.5" /> : <WifiOff className="h-3.5 w-3.5" />}
      {isHealthy ? "MQTT trực tuyến" : "MQTT ngoại tuyến"}
    </Badge>
  );
}
