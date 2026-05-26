"use client";

import { Component, type ReactNode } from "react";
import { AlertTriangle } from "lucide-react";
import { Button } from "@/components/ui/button";

interface State {
  hasError: boolean;
  error: Error | null;
}

interface Props {
  children: ReactNode;
  fallback?: (error: Error, reset: () => void) => ReactNode;
}

export class ErrorBoundary extends Component<Props, State> {
  state: State = { hasError: false, error: null };

  static getDerivedStateFromError(error: Error): State {
    return { hasError: true, error };
  }

  componentDidCatch(error: Error, info: unknown) {
    console.error("ErrorBoundary caught:", error, info);
  }

  reset = () => this.setState({ hasError: false, error: null });

  render() {
    if (this.state.hasError && this.state.error) {
      if (this.props.fallback) {
        return this.props.fallback(this.state.error, this.reset);
      }
      return (
        <div
          role="alert"
          className="flex min-h-[40vh] flex-col items-center justify-center rounded-2xl border border-dashed border-destructive/40 bg-destructive/5 p-8 text-center animate-fade-in"
        >
          <AlertTriangle
            className="mb-3 h-10 w-10 text-destructive"
            aria-hidden
          />
          <h3 className="text-base font-semibold text-foreground">
            Đã có lỗi xảy ra
          </h3>
          <p className="mt-1 max-w-md text-sm text-muted-foreground">
            {this.state.error.message ?? "Vui lòng thử lại."}
          </p>
          <Button variant="outline" size="sm" className="mt-4" onClick={this.reset}>
            Thử lại
          </Button>
        </div>
      );
    }
    return this.props.children;
  }
}
