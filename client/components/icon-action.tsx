"use client";

import { Children, isValidElement, type ComponentProps, type ReactNode } from "react";
import { Button } from "@/components/ui/button";
import { Tooltip, TooltipTrigger } from "@/components/ui/tooltip";

function actionText(node: ReactNode): string {
  return Children.toArray(node).map((child): string => {
    if (typeof child === "string" || typeof child === "number") return String(child);
    if (isValidElement<{ children?: ReactNode }>(child)) return actionText(child.props.children);
    return "";
  }).join(" ").trim();
}

export function IconAction({ children, className, ...props }: Omit<ComponentProps<typeof Button>, "children"> & { children: ReactNode }) {
  const label = props["aria-label"] || actionText(children);
  return <TooltipTrigger>
    <Button {...props} aria-label={label} className={`size-10 shrink-0 p-0 ${className ?? ""}`}>
      {Children.toArray(children).filter((child) => isValidElement(child))}
    </Button>
    <Tooltip>{label}</Tooltip>
  </TooltipTrigger>;
}
