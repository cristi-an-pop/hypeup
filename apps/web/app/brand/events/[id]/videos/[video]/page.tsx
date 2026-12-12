import { SubmissionScreen } from "@/components/scorecard";
import { Back } from "@/components/ui";

export default async function Page({ params }: { params: Promise<{ id: string; video: string }> }) {
  const { id, video } = await params;
  return <>
    <Back href={`/brand/events/${id}`}>Back to the event</Back>
    <SubmissionScreen id={video} viewer="BRAND" />
  </>;
}
