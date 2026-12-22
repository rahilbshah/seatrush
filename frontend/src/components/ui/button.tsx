import type { ComponentProps } from "react";

export function Button({ type = "button", ...props }: ComponentProps<"button">) {
  return (
    <button
      type={type}
      className="rounded bg-indigo-600 px-4 py-2 font-medium text-white disabled:opacity-50"
      {...props}
    />
  );
}
