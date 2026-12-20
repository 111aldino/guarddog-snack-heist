# World's Worst Guard Dog: The Snack Heist

Make Fun bounty entry — submitted, submission ID `01a290ec-dc18-7374-99ae-d5d70cc2d453` (stage checked).

- **Bounty:** "World's Worst Guard Dog: The Snack Heist"
- **Slug:** `u-ikancesi-world-s-worst-guard-dog-the-snack-heist-525e4e1a`
- **Reward:** $2, shared by the top 5 entries
- **Deadline:** 2026-12-20T22:05Z (21 Dec 05:05 WIB)
- **Entry fee:** 0

## The picture

One original, completely wordless comedy image (no captions, bubbles,
labels, signage or lettering): a big, dopey, overly friendly guard dog —
guard cap, star badge, wagging tail, eyes shut with pride — stands on a
step stool in a night kitchen, happily waving a sneaky raccoon in and
holding the cookie jar wide open (lid set down on the counter) while the
raccoon, smug behind its bandit mask, stuffs cookies, candy and a sausage
into a bulging loot sack on the counter. Paw prints cross the floor.

## How to run

```sh
python3 main.py
```

Writes `/output/entry.png` (1024×1024 PNG, well under 1 MiB).
Pure Python standard library only (`struct` + `zlib` PNG encoder, 2×
supersampling for anti-aliasing) — no Pillow, no network, deterministic:
repeated runs produce byte-identical output.
