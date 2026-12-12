# Pillar III — Platform marketplace

> [2026-12-12 11:16] [@david] First iteration. Contains only what the handwritten P III sheet, the whiteboard and the pillar summary state; nothing added.
> [2026-12-12 11:49] [@david] Team decisions: tags come from one predefined list shared by influencers and events; target audience is optional.

The marketplace is where brands and influencers meet.

## Requirements

1. **Roles.** Sign in either as a Brand or as an Influencer.
2. **Influencer profiling.** Influencers are profiled and assigned tags from a predefined list. Check their audience, if possible.

   **Predefined tag list.** One small list (about 15–20 tags), agreed by the team and kept in `contracts/` so web, api and ai-worker use the same values. Influencers pick tags from it on their profile; events are tagged from the same list. Matching influencers to events compares these tags. A provisional list is in `contracts/` (`TAGS`); change it there.

3. **Suggested tags and profiles.** When a brand creates an event, it gets suggested tags (chosen from the predefined list, editable by the brand) and suggested influencer profiles.
4. **Payout.** Influencers get paid after uploading videos that respect the rules (verified by Pillar II).
5. **Rules, number of videos and budget.** The brand defines the rules, the number of videos and the price per video.
6. **Create an event.** A brand can create an event with:
   1. Logo
   2. Title
   3. Description
   4. Link to website or event
   5. Target audience (optional)
7. **Budget.** The brand sets the budget and the number of videos.
8. **Blind offers.** The brand sends offers to the possible influencers it wants to connect with.

## Influencer actions (whiteboard)

- Upload videos.
- Accept offers.
- Get paid.

## Sources

- Handwritten P III sheet (items 1–8).
- Whiteboard, Pillar III branch: Brands/Event, Influencers, Suggest profiles, Profiling, Sets rules, Price/video, Blind offers for influencers, Accept offers, Upload videos, Get paid.
- Pillar summary, Pillar III section.
