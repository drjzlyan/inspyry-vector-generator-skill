---
name: inspyry-vector-generator
description: Generate vector artwork (SVG) from a text prompt via the Inspyry API, then check and polish it before showing it. Use when the user wants a logo, app icon, mascot, character, illustration, badge, sticker, t-shirt or print design, vinyl decal, laser-cut or Cricut file, stencil, pattern or wordmark as a scalable SVG (not a photo or raster). Handles auth, the single-request generate flow, style controls, and saving the SVG. Also works over the Inspyry MCP server.
---

# Inspyry Vector Generator

Generate clean **vector (SVG)** artwork from a text prompt using the Inspyry API / MCP
server: intricate illustrations with layered light and shadow, or simple logos, icons and
cut files. Output is editable, scalable SVG made of solid colour shapes on a transparent
background.

## When to use this skill

Use it when the user asks to **create/generate/make** a vector, SVG, logo, icon,
mascot, character, illustration, emblem, badge, sticker, shirt design, cut file, pattern or
wordmark. Typical jobs: launching a product, printing and selling, game art, content, shop
signs, teaching material, party items, slides. Produce an `.svg` file.

Do **not** use it for: photos, 3D renders, paintings, raster images (PNG/JPG),
UI screenshots, or multi-paragraph text layouts — the engine only produces
vector art made of solid colour shapes.

## Prerequisites

1. **Signed in over MCP** (simplest, no key). The user adds `https://inspyry.com/mcp`
   to their agent and signs in through `connect_account`. Uses their credits (**commercial
   licence**) or their own free SVGs (personal use).
2. **API key** (`ik_…`). Buy credits, then create a key on the
   [API key page](https://inspyry.com/api-key). A new key replaces the old one. Provide it via the
   `INSPYRY_API_KEY` env var (the older `INSPYRY_API_TOKEN` is still read).
   A key uses credits and **includes the commercial licence**.
3. **Neither?** The website and the **MCP server** give a small free daily
   allowance (shared per network, **personal use only**). The REST API itself
   requires a key, and the web bot check blocks command-line tools.

Never hard-code or echo the key. If it isn't set, ask the user for it (or
suggest the keyless MCP server for a quick try).

## Two ways to use Inspyry

### A. MCP server (preferred if the host supports MCP)

Streamable HTTP at `https://inspyry.com/mcp`, tools `generate_vector`,
`get_balance` and `connect_account`. Claude Code, with a key (leave out the header to sign in
instead):

```bash
claude mcp add --transport http inspyry https://inspyry.com/mcp \
  --header "Authorization: Bearer ik_your_key"
```

Other clients: `{"mcpServers": {"inspyry": {"url": "https://inspyry.com/mcp",
"headers": {"Authorization": "Bearer ik_your_key"}}}}`. Omit the header for the
free personal-use allowance. Call `connect_account` when the user wants to sign in or use
their own credits: it opens a sign-in page, no key needed. They can disconnect the app at
https://inspyry.com/account. `generate_vector` returns the SVG **as text** — write it
to a `.svg` file yourself. When it is over 50 KB you get a link instead: download it, or give
the user the link. Errors come back as tool errors with the REST codes, except a wrong key, which is an
HTTP `401`.
Some hosts add a prefix to the tool names.

### B. Command-line helper (stdlib only, Python 3.8+)

`scripts/generate.py` comes with the
[GitHub repo](https://github.com/drjzlyan/inspyry-vector-generator-skill), not with
this file alone. Without it, use the REST API below.

```bash
export INSPYRY_API_KEY=ik_xxx
python3 scripts/generate.py "a sitting fox" fox.svg --style flat-sticker --colours 4 --palette earthy
python3 scripts/generate.py "a laser-cut mushroom" -o m.svg --style stencil --colours 1
python3 scripts/generate.py --balance
```

Prints the saved path (or `--json`: `{id,path,bytes,svg_url,license,credits_used,
credits_left,free_left}`). Retries 429/5xx with backoff; a timed-out
generation is **never replayed** (it could be charged twice).

| Flag                                                                                 | Purpose                                                             |
| ------------------------------------------------------------------------------------ | ------------------------------------------------------------------- |
| `-o, --output PATH`                                                                  | output path (also the 2nd positional arg)                           |
| `--balance`                                                                          | print credits / free uses left and exit                             |
| `--style --shape --composition --line-weight --shading --view --mood --detail`       | enum controls (below)                                               |
| `--colours N`                                                                        | 1–32 colours; `1` = single-colour stencil                           |
| `--palette P`                                                                        | preset name or comma-separated `#rrggbb`                            |
| `--background #hex`                                                                  | solid background (default transparent)                              |
| `--outline #hex [--outline-width N]`                                                 | outline-only artwork                                                |
| `--avoid TEXT` · `--aspect N` · `--margin N` · `--flip horizontal\|vertical`         | exclusions, canvas ratio (0.1–10), padding (0 to under 0.5), mirror |
| `--key KEY` · `--base-url URL` · `--timeout N` · `--max-retries N` · `-q` · `--json` | plumbing                                                            |

Exit codes: `0` ok · `2` usage · `3` auth (401) · `4` credits (402) · `5`
generation failed/filtered (422/502) · `6` timed out · `7` network · `1` other.

## Controls

All optional except `prompt`. Enums are validated server-side (`400` on bad value).

- **style** (leave it out for plain vector artwork with no style applied): flat-sticker, stencil, line-art, graffiti,
  tattoo, comic, manga, cartoon, esports-mascot, retro, art-deco, art-nouveau,
  vaporwave, cyberpunk, woodcut, engraving, stained-glass, papercut, halftone,
  doodle, ukiyoe, folk-art, tribal, celtic, filigree, pixel, low-poly, isometric,
  minimal-icon, monoline, geometric, kawaii, nautical, western, tiki
- **shape**: free, circle, rounded-square, shield, die-cut, wreath, hexagon,
  cameo, banner, speech-bubble, mandala
- **composition**: single, set, pattern, border · **lineWeight**: thin, medium,
  bold · **shading**: flat, cel, hatch, halftone · **view**: front, side,
  three-quarter · **mood**: playful, serious, elegant, aggressive ·
  **detail**: low, medium, high (intricate, layered light and shadow; the default, except medium for logos, icons, stencils, patterns, simple styles, `shading: flat` and up to 8 colours)
- **colours** 1–32 (default 24 for intricate artwork; 6 with `detail: low`, 12 with `detail: medium`, 1 with `style: stencil`; up to 8 keeps it simple, which is what cutting machines need) · **palette**: pastel, neon, earthy, duotone, retro-cmyk,
  monochrome, sunset, ocean, or `["#rrggbb", …]`
- **background** (default transparent) `{"kind":"transparent"}` | `{"kind":"solid","colour":"#rrggbb"}` ·
  **outline** `{"colour":"#rrggbb","width":n}` · **aspect** (0.1–10) · **margin** (0 to under 0.5) ·
  **flip**: horizontal, vertical · **avoid** (≤200 chars)

Quick picks: logo/icon → `minimal-icon`/`monoline`/`geometric`; mascot →
`esports-mascot`/`cartoon`; sticker → `flat-sticker` + `die-cut`; cut file →
`stencil` + `colours 1`; badge → `shield`/`cameo`/`wreath` shape.

## What it can generate

**Great for:** logos & brand marks · UI/app icons & glyphs · character & mascot
illustrations · badges, crests, emblems · stickers & poster-style art · bold
lettering / wordmarks.

**Also suited to:** laser/vinyl cut files (`--colours 1 --style stencil`) ·
stickers and print-on-demand art.

**Not supported:** photorealism / 3D · smooth gradients (flattened to solid
colors) · busy scenes with full backgrounds · photographic texture · long text.

## How to prompt (this strongly affects quality)

- **Lead with the subject.** One clear, centered subject first, then its pose, its most
  distinctive traits and its colours. A detailed prompt gives a much better picture. Avoid scenes/crowds/landscapes.
- **Prefer the controls over prose** for style, colour count, palette, shape,
  detail and background (see below); use the prompt for the subject. Exact
  colours in prose ("deep maroon and gold") still work.
- **For text, quote it exactly** and keep it short:
  `the word "INSPYRY" in a bold sans-serif font`. Use double quotes, for at most 3 texts of
  up to 40 characters each; more is refused with `400`. Without quotes, plain requests such as
  `a sign that says OPEN` usually work, but quotes are safer.
- **Ornate detail is fine** (embroidery, filigree, jewellery) — or set
  `detail: high`.
- **Don't fight the medium.** Omit "photorealistic", "3D", "gradient",
  "realistic lighting". Pick a `style` instead of describing one in the prompt.
  Use `avoid` for things to leave out.
- **Prompt is max 400 chars.** The rest is cut off without an error, so put quoted text early.

Good example prompts, with the controls to send beside them:

- `a fox head built from bold geometric shapes, symmetrical, pointed ears, bright orange, cream and charcoal` (`geometric`, 4 colours)
- `a coffee cup seen from the side with three curls of steam and a heart on the cup` (`minimal-icon`, 3 colours)
- `an elegant north indian bride, deep maroon and gold bridal lehenga, intricate zardozi embroidery` (`detail: high`)
- `the word "INSPYRY" in a clean bold sans-serif font` (1 colour)
- `a steampunk octopus with brass goggles, tentacles curling around gears` (`esports-mascot`)

## REST API reference

Base URL: `https://inspyry.com` (**no** `/api` prefix; the old async `/api/v1/generations`
flow is no longer used) · `Authorization: Bearer ik_…` ·
Spec: `GET /openapi.json`. Generation is **synchronous**: one request, one SVG.

### POST /v1/vectors — generate

Body: `{"prompt": "…", "style": "stencil", "colours": 1, …controls}`. Returns `200`:

```json
{
  "id": "gen_…",
  "svg": "<svg …>",
  "svg_url": "https://inspyry.com/v1/vectors/gen_…/svg",
  "prompt": "<the description that was drawn>",
  "credits_used": 1,
  "credits_left": 9,
  "free_left": 0,
  "license": "commercial"
}
```

`license` is `commercial` with a key, `personal` for free/anonymous use. `free_left` is
always 0 with a key. Nothing checks how the picture looks, so open the SVG before you
hand it over; asking again draws a new one and costs another credit.

### GET /v1/vectors/{id}/svg — re-download

Permanent link (`svg_url`) to the SVG file; `404 not_found` if unknown.

### GET /v1/balance

`{ "kind": "device|api_key", "credits": 42, "free_left": 2, "free_limit": 3 }`.
(Also: `GET /v1/prices`, `POST /v1/checkout` for a credit pack, `GET /v1/account`.)

### Errors

Envelope `{ "error": "message", "code": "machine_code" }`. Failed or filtered
generations are **never charged**, and neither is a picture that comes out empty.

| Status | `code`                  | Meaning / action                                                                                                                                |
| ------ | ----------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------- |
| 400    | `invalid_request`       | Bad control value or prompt — fix and resend                                                                                                    |
| 401    | `invalid_api_key`       | Key wrong or replaced — ask user for a new one                                                                                                  |
| 402    | `payment_required`      | No credits — buy a pack at inspyry.com/pricing                                                                                                  |
| 403    | `turnstile_failed`      | REST call without a key — send one, or use the MCP server                                                                                       |
| 422    | `blocked_prompt`        | Content rules or the image service filtered it — rephrase                                                                                       |
| 429    | `quota_exceeded`        | Free allowance used up — use a key, or wait (see below)                                                                                         |
| 429    | `attempt_limit`         | Too many free tries from this network today, failed ones included — use a key or come back tomorrow                                             |
| 429    | `failure_limit`         | Too many failed SVGs with this account today, none charged — stop, and retry tomorrow with a simpler prompt                                     |
| 429    | `rate_limited`          | Too many new devices on this network today (only without a key) — use a key or retry tomorrow                                                   |
| 502    | `generation_failed`     | Temporary problem or an empty picture — retry; if it repeats, simplify the prompt and check that quoted text is within the first 400 characters |
| 503    | `capacity_reached`      | Daily capacity used up for everyone — retry tomorrow                                                                                            |
| 503    | `free_capacity_reached` | Free capacity used up until 00:00 UTC — use a key or retry tomorrow                                                                             |
| 503    | `misconfigured`         | The service is not available — tell the user                                                                                                    |

`quota_exceeded` has a `Retry-After` header (seconds) when only the hourly free limit
was reached. Without it, the free allowance for the day is gone. MCP tool errors do not
carry the header.

### Raw curl (if not using the helper)

```bash
curl -s https://inspyry.com/v1/vectors \
  -H "Authorization: Bearer $INSPYRY_API_KEY" -H "Content-Type: application/json" \
  -d '{"prompt":"a laser-cut mushroom","style":"stencil","colours":1}' | jq -r .svg > out.svg
```

## Workflow for the agent

1. Prefer the Inspyry MCP tools if connected; when the free allowance is spent, offer
   `connect_account`. Otherwise confirm `INSPYRY_API_KEY`
   is set (ask for it if not).
2. Turn the user's idea into a single-subject prompt (≤400 chars) and choose
   `style`, `colours`, `palette`, `shape`, etc. from the controls above. Keep
   their intent.
3. Generate (`generate_vector`, `scripts/generate.py "<prompt>" out.svg …`, or
   the REST API) and save the `.svg`.
4. **Check and polish it before you show it** (next section).
5. Report the saved path, what you changed, the `license` and `credits_left`. On `402` point to
   pricing; on `422` rephrase and retry (not charged); on `429` say the free
   allowance is spent, when it is likely to return, and suggest a key.

## Check and polish before showing

Never hand over a picture you have not looked at, if you have any way to see it.

1. **Look.** Render the SVG to PNG about 1000 px wide on a mid-tone background such as
   `#f7b4c8`, where leftover white shows, and view the image. Use a browser, `rsvg-convert`, `magick` or
   `inkscape`, whichever is there. If you cannot render or view images, say that you have
   not seen the result.
2. **Compare it with the request.** Is everything they asked for there and recognisable? Is
   text spelled exactly? Are there stray shapes, leftover background, parts cut off at the
   edge, or colours they did not want?
3. **Fix small things in the file.** This is free. Keep the original and write a new file:

   ```bash
   python3 scripts/polish.py out.svg polished.svg --title "Samurai fox" --crop
   python3 scripts/polish.py out.svg polished.svg --recolour "#d6155a=#0f766e"
   ```

   It removes tiny shapes that float apart from the artwork and adds a title for screen readers.
   `--crop` trims empty space (not when they chose `aspect` or `margin`), `--recolour` swaps
   one exact colour for another, and `--list-colours` shows which colours are used most. Without the script,
   make the same edits by hand: each shape is one `<path>` with its own `fill`.

4. **Look again** after a change. If it is not better, use the original.
5. **Generate again only for big problems**: the wrong subject, a missing main part or
   misspelled text. Name the missing part first in the new prompt. Another picture costs a
   credit or a free use, so ask first unless the user already agreed to retries.
6. **Show the picture**, not just the path, and say briefly what you fixed and what is
   still imperfect.

Do not redraw paths by hand, round the numbers in path data or run aggressive optimisers:
the artwork is made of many shapes that fit together exactly.
