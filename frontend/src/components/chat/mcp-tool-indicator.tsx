/**
 * MCP Tool Indicator component
 * Shows real-time status of MCP tool execution
 */
"use client";

import { motion } from "framer-motion";
import { Loader2, CheckCircle2, XCircle, Wrench } from "lucide-react";
import { cn } from "@/lib/utils";
import { useChatStore } from "@/lib/store/chat-store";

export function MCPToolIndicator() {
  const { activeToolCall } = useChatStore();

  if (!activeToolCall) return null;

  const { toolName, status, startTime, endTime } = activeToolCall;

  const duration = endTime
    ? Math.round((endTime.getTime() - startTime.getTime()) / 1000)
    : null;

  return (
    <motion.div
      initial={{ opacity: 0, y: -10 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0, y: -10 }}
      className={cn(
        "flex items-center gap-2 rounded-lg border p-3 text-sm",
        status === "pending" && "border-blue-500/50 bg-blue-500/10",
        status === "success" && "border-green-500/50 bg-green-500/10",
        status === "failed" && "border-red-500/50 bg-red-500/10",
        status === "cancelled" && "border-gray-500/50 bg-gray-500/10"
      )}
    >
      {/* Status icon */}
      <div className="shrink-0">
        {status === "pending" && (
          <Loader2 className="h-4 w-4 animate-spin text-blue-500" />
        )}
        {status === "success" && (
          <CheckCircle2 className="h-4 w-4 text-green-500" />
        )}
        {status === "failed" && <XCircle className="h-4 w-4 text-red-500" />}
        {status === "cancelled" && (
          <XCircle className="h-4 w-4 text-gray-500" />
        )}
      </div>

      {/* Tool info */}
      <div className="flex-1">
        <div className="flex items-center gap-2">
          <Wrench className="h-3 w-3" />
          <span className="font-medium">
            {status === "pending" && `Using ${toolName}...`}
            {status === "success" && `Used ${toolName}`}
            {status === "failed" && `Failed to use ${toolName}`}
            {status === "cancelled" && `Cancelled ${toolName}`}
          </span>
        </div>
        {duration !== null && (
          <p className="text-xs text-muted-foreground mt-1">
            Completed in {duration}s
          </p>
        )}
      </div>
    </motion.div>
  );
}
