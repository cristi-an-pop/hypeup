import { InfluencerEvent } from "@/components/influencer";

export default async function Page({ params }: { params: Promise<{ id: string }> }) {
  return <InfluencerEvent id={(await params).id} />;
}
