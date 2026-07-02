# Rumor Mill — Art Spec

Direction: **cozy storybook flat illustration** (Messenger-adjacent warmth, not pixel art, not 3D).

## Shared style descriptor (prepend to every generation prompt)

> Cozy storybook flat illustration, warm palette of muted greens, ochre, terracotta and cream, soft rounded shapes, gentle textured shading, children's-book charm, clean silhouettes, no text, no watermark.

## Asset list

| File | Size/ratio | Content |
|---|---|---|
| `assets/village-day.png` | 16:9 wide | Main map: tiny hillside village, 6 distinct visitable spots in one view — bakery with chimney, blacksmith forge, inn with lanterns, small chapel, fishing dock on a pond, tiny stage/well in the square. Paths connecting them. Slight top-down storybook perspective. Empty of people (characters are separate clickable sprites). |
| `assets/night-tint` | CSS | No separate asset — night = CSS overlay (deep blue multiply + window glow accents). Saves budget. |
| `assets/portrait-marta.png` | 1:1 | Marta, the baker: plump warm middle-aged woman, flour-dusted apron, rosy cheeks, romantic dreamy smile, holding bread |
| `assets/portrait-grum.png` | 1:1 | Grum, the blacksmith: burly bearded man, leather apron, narrowed suspicious eyes, arms crossed, soot smudges |
| `assets/portrait-pip.png` | 1:1 | Pip, the bard: young lanky performer, feathered cap, lute on back, theatrical grin, mid-gesture |
| `assets/portrait-agnes.png` | 1:1 | Agnes, the innkeeper: sharp-eyed older woman, headscarf, knowing smirk, leaning on a tankard, ear turned as if listening |
| `assets/portrait-tom.png` | 1:1 | Old Tom, the fisherman: weathered old man, bucket hat with hooks, kind foggy faraway eyes, pipe |
| `assets/portrait-beatrice.png` | 1:1 | Beatrice, the chapel keeper: prim upright woman, modest dark dress with white collar, disapproving raised eyebrow, clutching a small book |

Portrait prompts end with: "bust portrait, centered, simple single-color circular background, consistent character illustration style".

## ✅ Generated assets (2026-07-02, nano_banana_2)

Download into `frontend/public/assets/` with the filenames from the table above:

| Asset | URL |
|---|---|
| village-day.png | https://d8j0ntlcm91z4.cloudfront.net/user_2vBcAImiRKU2TuLYbvPAClpbyHe/hf_20260702_141951_62682286-5482-4249-b849-d5743437505b.png |
| portrait-marta.png | https://d8j0ntlcm91z4.cloudfront.net/user_2vBcAImiRKU2TuLYbvPAClpbyHe/hf_20260702_141954_070581fe-5cf7-4b31-9f69-cbf61dfc8a71.png |
| portrait-grum.png | https://d8j0ntlcm91z4.cloudfront.net/user_2vBcAImiRKU2TuLYbvPAClpbyHe/hf_20260702_141956_9208ec17-cc1a-4fe0-9593-4810d11cec3c.png |
| portrait-pip.png | https://d8j0ntlcm91z4.cloudfront.net/user_2vBcAImiRKU2TuLYbvPAClpbyHe/hf_20260702_141959_02a0b23c-0478-4820-aaf0-71c24766bf55.png |
| portrait-agnes.png | https://d8j0ntlcm91z4.cloudfront.net/user_2vBcAImiRKU2TuLYbvPAClpbyHe/hf_20260702_142002_bc6ca65a-71e1-4b1c-844a-86ad8743fbcc.png |
| portrait-tom.png | https://d8j0ntlcm91z4.cloudfront.net/user_2vBcAImiRKU2TuLYbvPAClpbyHe/hf_20260702_142004_2d35f779-9f94-49d9-9c63-5f94ca4d9134.png |
| portrait-beatrice.png | https://d8j0ntlcm91z4.cloudfront.net/user_2vBcAImiRKU2TuLYbvPAClpbyHe/hf_20260702_142010_00b3595e-be64-4c42-8afd-a98a4bfbe1b4.png |

## Usage notes for the coding agent

- Portraits render in circular frames on the map + chat header; the map scene is the day-phase backdrop with 6 clickable hotspots positioned over the buildings.
- Until final assets land, use emoji placeholders (🥖🔨🍺⛪🎣📖) — the game must be playable art-free (plan §10 risk 5).
- Regeneration: any image tool works; keep the shared style descriptor verbatim for consistency.
