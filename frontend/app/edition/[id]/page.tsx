import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { editionById, readerFromToken } from "../../../lib/db";
import { EditionView, longDate } from "../../components/edition";

export const revalidate = 3600;

export async function generateMetadata({ params }: { params: Promise<{ id: string }> }): Promise<Metadata> {
  const brief = await editionById((await params).id);
  if (!brief) return {};
  return { title: `${brief.edition.title}, ${longDate(brief.edition.date)}`, description: brief.edition.day_line || undefined };
}

export default async function EditionPage({ params, searchParams }: { params: Promise<{ id: string }>; searchParams: Promise<{ r?: string }> }) {
  const [{ id }, { r }] = await Promise.all([params, searchParams]);
  const [brief, reader] = await Promise.all([editionById(id), readerFromToken(r)]);
  if (!brief) notFound();
  return <EditionView brief={brief} reader={reader} token={reader ? r : undefined} showSwitch={false} />;
}
