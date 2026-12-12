import type { AccountRole } from "@contracts/types";

// Accounts offered on the landing page. The ids come from contracts/fixtures/users.json, which the api seeds.
export const ACCOUNTS: { userId: string; role: AccountRole; name: string; detail: string }[] = [
  { userId: "usr_brand_volt", role: "BRAND", name: "VOLT Energy", detail: "Demo brand" },
  { userId: "usr_inf_andrei", role: "INFLUENCER", name: "Andrei", detail: "@andrei.vibes · TikTok" },
  { userId: "usr_inf_ioana", role: "INFLUENCER", name: "Ioana", detail: "@ioana.on.tour · Instagram" },
];
