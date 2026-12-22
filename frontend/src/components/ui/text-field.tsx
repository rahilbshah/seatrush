import { useId, type ComponentProps } from "react";

export function TextField({ label, ...input }: ComponentProps<"input"> & { label: string }) {
  const id = useId();
  return (
    <div className="space-y-1">
      <label htmlFor={id} className="block text-sm font-medium">
        {label}
      </label>
      <input id={id} className="w-full rounded border border-gray-300 px-3 py-2" {...input} />
    </div>
  );
}
