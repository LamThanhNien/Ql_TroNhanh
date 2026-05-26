"use client";

import { useState } from "react";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { Skeleton } from "@/components/ui/skeleton";
import { Button } from "@/components/ui/button";
import { ChevronDown, ChevronLeft, ChevronRight, ChevronUp } from "lucide-react";
import { PaginationMeta } from "@/types";

export interface Column<T> {
  key: string;
  header: string;
  cell: (row: T) => React.ReactNode;
  className?: string;
  hideOnMobile?: boolean;
}

interface DataTableProps<T> {
  columns: Column<T>[];
  data: T[];
  loading?: boolean;
  pagination?: PaginationMeta | null;
  onPageChange?: (page: number) => void;
  emptyMessage?: string;
  keyExtractor: (row: T) => string | number;
  /**
   * If provided, each row gets a leading expand chevron. Returning `null` for a
   * given row hides the chevron — useful when the row has nothing to expand.
   */
  renderExpanded?: (row: T) => React.ReactNode | null;
}

export function DataTable<T>({
  columns,
  data,
  loading,
  pagination,
  onPageChange,
  emptyMessage = "Không có dữ liệu",
  keyExtractor,
  renderExpanded,
}: DataTableProps<T>) {
  const [expanded, setExpanded] = useState<Set<string | number>>(() => new Set());
  const supportsExpand = !!renderExpanded;

  const toggle = (key: string | number) => {
    setExpanded((prev) => {
      const next = new Set(prev);
      if (next.has(key)) {
        next.delete(key);
      } else {
        next.add(key);
      }
      return next;
    });
  };

  const totalCols = columns.length + (supportsExpand ? 1 : 0);

  return (
    <div className="space-y-4">
      <div className="rounded-2xl border bg-card shadow-sm overflow-hidden">
        <Table>
          <TableHeader>
            <TableRow className="bg-muted/50 hover:bg-muted/50">
              {supportsExpand && (
                <TableHead className="w-10" aria-hidden="true" />
              )}
              {columns.map((col) => (
                <TableHead
                  key={col.key}
                  className={`text-[13px] font-semibold uppercase tracking-wide text-muted-foreground ${col.hideOnMobile ? "hidden sm:table-cell" : ""} ${col.className || ""}`}
                >
                  {col.header}
                </TableHead>
              ))}
            </TableRow>
          </TableHeader>
          <TableBody>
            {loading ? (
              Array.from({ length: 5 }).map((_, i) => (
                <TableRow key={`skeleton-row-${i}`}>
                  {supportsExpand && <TableCell />}
                  {columns.map((col) => (
                    <TableCell
                      key={`skeleton-${col.key}-${i}`}
                      className={col.hideOnMobile ? "hidden sm:table-cell" : ""}
                    >
                      <Skeleton className="h-5 w-full rounded-lg" />
                    </TableCell>
                  ))}
                </TableRow>
              ))
            ) : data.length === 0 ? (
              <TableRow>
                <TableCell
                  colSpan={totalCols}
                  className="text-center text-muted-foreground py-16 text-[15px]"
                >
                  {emptyMessage}
                </TableCell>
              </TableRow>
            ) : (
              data.flatMap((row) => {
                const key = keyExtractor(row);
                const expandedContent = supportsExpand ? renderExpanded!(row) : null;
                const canExpand = supportsExpand && expandedContent != null;
                const isOpen = canExpand && expanded.has(key);

                const mainRow = (
                  <TableRow
                    key={key}
                    className="h-[48px] transition-colors hover:bg-muted/30"
                  >
                    {supportsExpand && (
                      <TableCell className="w-10 align-middle">
                        {canExpand ? (
                          <button
                            type="button"
                            aria-label={isOpen ? "Thu gọn" : "Mở rộng"}
                            aria-expanded={isOpen}
                            className="inline-flex h-7 w-7 items-center justify-center rounded-lg text-muted-foreground hover:bg-muted hover:text-foreground transition"
                            onClick={() => toggle(key)}
                          >
                            {isOpen ? (
                              <ChevronUp className="h-4 w-4" />
                            ) : (
                              <ChevronDown className="h-4 w-4" />
                            )}
                          </button>
                        ) : null}
                      </TableCell>
                    )}
                    {columns.map((col) => (
                      <TableCell
                        key={col.key}
                        className={`text-[14px] ${col.hideOnMobile ? "hidden sm:table-cell" : ""} ${col.className || ""}`}
                      >
                        {col.cell(row)}
                      </TableCell>
                    ))}
                  </TableRow>
                );

                if (!isOpen) return [mainRow];

                return [
                  mainRow,
                  <TableRow key={`${key}-expanded`} className="bg-muted/20 hover:bg-muted/20">
                    <TableCell colSpan={totalCols} className="p-0">
                      <div className="p-4">{expandedContent}</div>
                    </TableCell>
                  </TableRow>,
                ];
              })
            )}
          </TableBody>
        </Table>
      </div>

      {pagination && pagination.total_pages > 1 && (
        <div className="flex items-center justify-between text-[13px] text-muted-foreground px-1">
          <span className="font-medium">
            Trang {pagination.page}/{pagination.total_pages} —{" "}
            {pagination.total_items} bản ghi
          </span>
          <div className="flex gap-2">
            <Button
              variant="outline"
              size="sm"
              className="h-10 w-10 rounded-xl tap-target btn-press"
              disabled={pagination.page <= 1}
              onClick={() => onPageChange?.(pagination.page - 1)}
            >
              <ChevronLeft className="h-4 w-4" />
            </Button>
            <Button
              variant="outline"
              size="sm"
              className="h-10 w-10 rounded-xl tap-target btn-press"
              disabled={pagination.page >= pagination.total_pages}
              onClick={() => onPageChange?.(pagination.page + 1)}
            >
              <ChevronRight className="h-4 w-4" />
            </Button>
          </div>
        </div>
      )}
    </div>
  );
}
