import { notFound } from "next/navigation";
import Page from "../page";
import { pages } from "@/lib/data";
export default async function Section({
  params,
}: {
  params: Promise<{ section: string }>;
}) {
  const { section } = await params;
  if (!Object.hasOwn(pages, section)) notFound();
  return <Page />;
}
