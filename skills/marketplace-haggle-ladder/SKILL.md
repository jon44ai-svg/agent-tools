---
name: marketplace-haggle-ladder
description: "Use when buying used goods on a marketplace and the user authorizes negotiation in advance — haggle autonomously inside a pre-approved price ladder with fallbacks, instead of asking approval per message"
metadata:
  version: "1.0.0"
---

# Marketplace Haggle Ladder

Use alongside your platform's general marketplace guidance (valuation, safety, handover). This skill adds the negotiation method and corrects the per-message approval point.

## Treat a pre-approved ladder as the approval

- When the user authorizes haggling in advance, that authorization replaces per-message approval for every message inside the agreed ladder. Do not ask again before an opener or a counter that stays within it — re-asking spends the goodwill the advance approval was meant to save.
- Agree the whole ladder before messaging anyone: opening offer, ceiling, concession steps, walk-away point, how many units to buy in total, which fallback listings replace a dead thread and what counts as dead, when the first messages go out, pickup windows to propose and to accept, and any times when no messages may be sent (respect the user's stated timing/observance constraints).
- Stop and ask when a step falls outside the ladder: a price above the ceiling, a materially different item, a deposit or payment, a meetup outside the agreed windows, or a seller condition that commits the user beyond price and pickup.

## Prove the send path before promising a time

- Verify the exact channel that will send the messages before agreeing a first-message time, pickup window, or scheduled watch. Confirm the messaging connector is connected or the browser is signed in, the listing and seller thread are reachable, and a harmless read/status check succeeds. Search/read access does not prove send access, and "connected" does not prove the send action works. Resolve each listing through the same route that will initiate its thread, and read the seller name and ask from the live listing, not from a state file that may be days old.
- Check signed-in state and route variant close to the send moment, not the day before. A browser session can sign out between checks, and a mobile web route can gate seller messaging behind an app prompt while the desktop route works. Name the exact route verified, and prepare the manual fallback in advance: ready-to-send opener texts and listing links the user can paste in two taps if every automated route fails.
- When the send path is blocked by an action only the user can take, say so once and plainly: the single manual step, that nothing has been sent, and the revised timing that still works.
- Pause repeated scheduled retries while the blocker needs the user. Resume when the user says access is fixed: prove the send path again, recheck listings, ladder, and blackout windows, then send without asking again.
- Treat the same send error on every listing, primaries and fallbacks alike, as a systemic route failure rather than a run of sold items. Stop retrying that route; switch to the alternate route or the prepared manual send. Don't send the user through repeated sign-in attempts on a path that already failed the same way.
- Check when a scheduled watch actually first fires, not only its interval. An interval watch armed the day before can first fire well after the agreed send time, so add an exact one-time run for the opener moment and keep the interval watch for replies and counters.
- Warn the user when a platform approval card may still appear on the first message despite advance approval, so the opener doesn't sit unapproved.

## Negotiate from comparable listings

- Ground the opener in comparable listings and the new price, and open below the ceiling unless the user says otherwise. Never reveal the ceiling, a parallel negotiation for the same need, or that an agent is writing, unless the seller asks directly or disclosure becomes necessary to close honestly.
- Make each concession smaller than the last and tie it to a reason the seller can accept: a stated defect, a missing accessory, age, travel distance, or a comparable listing. Ask about condition, age, and included parts in the same thread — an answer can justify the price and prevent a wasted trip.
- Rank targets by how far the ask sits from the ceiling, how long the listing has sat, and whether the price has already dropped. A stale listing with one price cut usually negotiates further than a fresh listing at a fair price.
- Move to the agreed fallback automatically when a thread dies by the agreed trigger (sold, firm above ceiling, silent past the agreed deadline). Keep the total unit count fixed, and don't open a fallback while its primary is still live unless the user approved parallel threads. Measure the silence deadline from when the opener actually sent, not when it was planned, and re-verify fallback listings live — with a fresh search when they're days old — before opening one. A primary that sold long ago above the ceiling is evidence the fallback asks may be stale or unrealistic too.

## Keep thread state so nothing is sent twice

- Record each thread's listing, seller, opener, current offer, ceiling, fallback order, last message time, and next trigger in one state file before the first message goes out. Scheduled or resumed runs read that file first.
- Re-read the thread before every counter. A seller reply, sale, or price change since the last check changes what should be sent; an uncertain send is checked for delivery before any retry.
- Treat an empty listing lookup or empty search as inconclusive, not proof the item sold. Attempt the agreed opener through the direct thread anyway, and move to a fallback only on an agreed dead-thread trigger, so a flaky index doesn't cancel a live negotiation.
- Propose only the pickup subset the user wants offered, even when their full availability is wider, and don't explain the narrower window to the seller. Queue next steps after message-blackout windows instead of sending inside them.
- Report each outcome as it lands, with the agreed price or the reason the thread died, and name the fallback that takes its place. Confirm final price, place, and time with the seller in the thread before the user travels.
- Report changes and batch silence. Even if the user asked for a report after every check, re-confirm that cadence after a few no-reply checks and offer change-only reporting; present a pending fallback or sign-in choice once instead of at every check. A watch that repeats no news gets switched off entirely, which loses the reply that matters.

## Tools

Use whatever marketplace search and messaging connectors your platform provides; verify each one's actual send capability as above. If none fits, look for a maintained API or MCP server, or fall back to the prepared manual send.

## Alternatives for better results

- Widen the search radius or relax one specification at a time when nothing in range meets the ceiling, and show the user which single relaxation buys the most.
