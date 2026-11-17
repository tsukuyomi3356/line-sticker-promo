# LINE Threads Buffer API reduction — 2026-11-17
Keep approved daily LINE Threads **six posts/day** with parent/reply, two verified LINE sticker images, author and ownership checks.
Do not alter existing reservations, ledger, images or previously published text.

## Implementation
- Collect organization/channel IDs and complete paginated history exactly once at startup.
- After local plan and proof checks, each planned post uses a single createPost mutation and one direct post(id) exact readback.
- Append **only verified readbacks** to the local history to preserve sticker ID duplicate checks, 60-minute spacing and Buffer capacity guard for later posts.
- Remove N per-post complete history reads; do not weaken safe-stop on 429 or unknown mutation.
- Parse RateLimit remaining/reset counters from headers of already necessary Buffer calls; no additional API query solely for rate-limit counters.
- If observed remaining quota cannot fund planned create+readback pairs, stop before writes. Unavailable headers must not be interpreted as remaining quota.
- Only run the Buffer preflight and audit workflows manually; keep CI offline.

## Estimated reduction: one-page-per-channel, six-new-post illustration
- **Before:** 1 account + 1 channel + 1 history + (6 history + 6 create + 6 post-ID readback) = 21 calls.
- **After:** 1 account + 1 channel + 1 history + (6 create + 6 post-ID readback) = 15 calls.
- Estimated LINE reduction **6 of 21 calls, 28.6%** assuming one organization and one history page.
- Other account operations, concurrent writers or additional history pages change actual totals; these are not measurements.

## Safe release
- Review and run credential-free unit tests via PR into feature/safe-daily-promo-20261021.
- Main branch schedule explicitly checks out feature/safe-daily-promo-20261021, so changes require merge into that branch to affect production.
- Existing Buffer rate-limit cooldown prevents any live API validation today.
- Keep manual recheck of competing Buffer UI/third-party writes before using the optimized snapshot design.
