import { SubmissionScreen } from "@/components/scorecard";
import { Back } from "@/components/ui";

export default async function Page({ params }: { params: Promise<{ id: string }> }) {
  return <>
    <Back href="/influencer/videos">My videos</Back>
    <SubmissionScreen id={(await params).id} viewer="INFLUENCER" />
  </>;
}
