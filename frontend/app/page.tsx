import Workspace from "@/components/workspace";
import { Suspense } from "react";
export default function Page() {
  return (
    <Suspense fallback={<p role="status">Opening workspace…</p>}>
      <Workspace />
    </Suspense>
  );
}
