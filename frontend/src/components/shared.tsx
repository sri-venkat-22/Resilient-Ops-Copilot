import type { ReactNode } from "react";
import * as Dialog from "@radix-ui/react-dialog";
import { LoaderCircle, Plus, X } from "lucide-react";
import { launch, operator } from "@/api/client";
import { Button } from "./ui/button";
export { Button };
export const human = (s: string) =>
  s.replaceAll("_", " ").replace(/^./, (a) => a.toUpperCase());
export const when = (s: string) =>
  new Date(s).toLocaleString("en-GB", {
    day: "numeric",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  });
export const duration = (ms: number) =>
  ms >= 60000
    ? Math.floor(ms / 60000) + "m " + Math.floor((ms / 1000) % 60) + "s"
    : ms >= 1000
      ? (ms / 1000).toFixed(1) + "s"
      : ms.toFixed(1) + " ms";
export const terminal = (s: string) =>
  ["resolved", "rejected", "escalated"].includes(s);
export function Badge({ status }: { status: string }) {
  return (
    <span className={"badge " + status}>
      <i />
      {human(status)}
    </span>
  );
}
export function Heading({
  title,
  sub,
  children,
}: {
  title: string;
  sub?: string;
  children?: ReactNode;
}) {
  return (
    <div className="between heading">
      <div>
        <h1>{title}</h1>
        {sub && <p>{sub}</p>}
      </div>
      {children}
    </div>
  );
}
export function NewRun() {
  return operator() ? (
    <Button onClick={() => launch()}>
      <Plus />
      New simulation
    </Button>
  ) : null;
}
export function State({
  error,
  empty,
  retry,
}: {
  error?: Error | null;
  empty?: string;
  retry?: () => void;
}) {
  return (
    <div className="state" role={error ? "alert" : "status"}>
      {error ? (
        <>
          {error.message}{" "}
          {retry && (
            <Button variant="outline" onClick={retry}>
              Retry
            </Button>
          )}
        </>
      ) : (
        empty || (
          <>
            <LoaderCircle className="animate-spin" /> Loading…
          </>
        )
      )}
    </div>
  );
}
export function Tabs({
  items,
  value,
  set,
}: {
  items: string[];
  value: string;
  set: (v: string) => void;
}) {
  return (
    <div className="tabs">
      {items.map((i) => (
        <button key={i} aria-pressed={value === i} onClick={() => set(i)}>
          {i}
        </button>
      ))}
    </div>
  );
}
export function Modal({
  title,
  close,
  children,
  drawer = false,
}: {
  title: string;
  close: () => void;
  children: ReactNode;
  drawer?: boolean;
}) {
  return (
    <Dialog.Root open onOpenChange={(open) => !open && close()}>
      <Dialog.Portal>
        <Dialog.Overlay className="overlay" />
        <Dialog.Content
          aria-describedby={undefined}
          className={drawer ? "modal drawer" : "modal"}
        >
          <div className="between mb-5">
            <Dialog.Title>{title}</Dialog.Title>
            <Dialog.Close className="icon" aria-label="Close">
              <X />
            </Dialog.Close>
          </div>
          {children}
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
export function Raw({ value }: { value: unknown }) {
  return (
    <pre>
      {typeof value === "string" ? value : JSON.stringify(value, null, 2)}
    </pre>
  );
}
export function Facts({ data }: { data: Record<string, ReactNode> }) {
  return (
    <dl>
      {Object.entries(data).map(([k, v]) => (
        <div key={k}>
          <dt>{k}</dt>
          <dd>{v ?? "—"}</dd>
        </div>
      ))}
    </dl>
  );
}
export function download(name: string, content: string) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([content], { type: "text/plain" }));
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}
