import { notFound } from "next/navigation";
import { Suspense } from "react";

import { ModuleArticle } from "@/components/ModuleArticle";
import { isModuleId, MODULE_IDS } from "@/lib/types";

type Params = PageProps<"/module/[id]">["params"];

// Pre-render a shell for each of the 9 known modules; unknown ids hit notFound() below.
export function generateStaticParams() {
  return MODULE_IDS.map((id) => ({ id }));
}

// The page itself stays synchronous so its shell renders instantly.
// Awaiting `params` happens inside a <Suspense> boundary (Next.js 16 instant navigation).
export default function ModulePage({ params }: PageProps<"/module/[id]">) {
  return (
    <Suspense fallback={<p style={{ padding: "2rem" }}>Loading…</p>}>
      <ModuleFromParams params={params} />
    </Suspense>
  );
}

async function ModuleFromParams({ params }: { params: Params }) {
  const { id } = await params;
  // Type guard: narrows `string` to `ModuleId`, so the client component receives a valid id.
  if (!isModuleId(id)) notFound();
  return <ModuleArticle moduleId={id} />;
}
