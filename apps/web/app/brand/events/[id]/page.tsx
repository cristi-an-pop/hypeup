import { BrandEvent } from "@/components/brand-event";

export default async function Page({ params }: { params: Promise<{ id: string }> }) {
  return <BrandEvent id={(await params).id} />;
}
