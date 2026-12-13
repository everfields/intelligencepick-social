# 1 Billion Models: "Ask it again"

The social video format of 1billionmodels.com. Two AIs split on a buyer's question, a third judges blind several times, and each answer is a stamp that shoves the border between two worlds. Carlos approved the idea, the look, the voice, the pacing and the end card on the juicers video (2026-12-12 and 13). From now on only the subject changes.

## Render a piece

```
C:\dev\social-pc\venv\Scripts\python.exe C:\dev\social-samples-2026-12-13\format\make.py C:\dev\social-samples-2026-12-13\format\pieces\<slug>\piece.json C:\dev\social-samples-2026-12-13\out\<slug>
```

About 2.5 minutes. It writes `video.mp4` (1080x1920, 30 fps, H.264 + AAC), `phone.mp4` (720x1280), `sheet.jpg` (14 frames), `piece.json`, `copy.json`, `sources.json` and, last, `DONE.json`. `DONE.json` lists under `under_an_interface` anything that ended up under a network's buttons: it must be `{}`.

Needs: that Python (Kokoro, numpy, Pillow), Node, Chrome, and ffmpeg at `C:\dev\bot-for-president\design\node_modules\ffmpeg-static\ffmpeg.exe`. No GPU model, no service, no money.

| File | What it holds |
|---|---|
| `pieces/<slug>/piece.json` | Everything that changes: the words on screen, the words spoken, the votes, the copy, the sources. Next to it, the two makers' photos as transparent cut-outs. |
| `cutout.py` | Cuts a maker's photo out of its ground and crops it to the product (alpha only): `python cutout.py <photo> <out.png> [--tol 18] [--floor 0]`. Look at the result on orange before using it. |
| `make.py` | The voices and sounds, the timeline, the encode, the sheet, the publisher's checks. |
| `scene.html` | The look and every move. Drawn frame by frame by `render.mjs` in headless Chrome. |
| `fonts/` | Inter (SIL OFL 1.1). |
| `work/` | Frames and sound per piece. Can be deleted. |

## The fixed look: do not change it with the subject

**Palette, three colours and no other.** Paper `#f1f0ec`, orange `#ff4f17`, ink `#14110f`. No colour per category. A fine grain over everything (10 %, multiply).

**Type.** Inter. Headlines weight 900, tracking -0.045em, line height 0.92. Labels and chips weight 800, capitals, tracking 0.14em. Notes weight 600, 27 px. The three quotes (Claude, GPT, Gemini) in Georgia italic. Type shrinks to fit its line; it never grows past the sizes in `scene.html`.

**The two worlds.** The white world is on top and is Claude's pick, with ink type. The orange world is below and is GPT's pick, with paper type for the big words and ink for the rest. The border between them is the device: it rests at y 850, each world takes the screen while its case is made, and each answer of the judge shoves it 86 px towards the loser. The winner's world ends up owning the screen. The judge is an ink band, 350 px tall, that rides the border.

**The stamp.** The brand in capitals with a full stop ("BREVILLE."), weight 900, a 9 px border, corners of 22 px, a worn-ink mask, tilted -6, 5, -4, 7, -5 degrees in turn. Paper on the orange world, orange on the white one (ink would vanish over a black product). It slams from 2.4x to 1x in 0.16 s with a thud.

**Chips.** "Claude" (ink pill) and "GPT" (paper pill); they flip to "A" and "B" when the judge goes blind and flip again when the labels are swapped. "AI-made" outlined pill at the top right, until the end card says it in words.

**Photos.** The makers' real photos, cut out of their ground (alpha only), resized, never redrawn. "Photo: <maker>" sits under each photo for as long as it is on screen.

**Voice and sound.** Kokoro-82M on CPU. Narrator `af_heart` at 1.14x. Judge `bf_emma` at 1.3x: one clip of the name, repeated unchanged at every ask. Every line at the same loudness. No music. One thud per stamp, a soft whoosh before beats 3, 4 and 5, one bell on the pick.

**The beats** (seconds are the juicers video, 28.6 s in all; the voice sets the times, the picture follows it):

| # | Beat | Spoken | Juicers |
|---|---|---|---|
| 1 | The buyer's question, split over the two worlds, both photos | `n1` | 0.0 to 2.1 |
| 2 | "We asked two AIs." on the border; the two chips appear | `n2` | 2.3 to 3.4 |
| 3 | Claude's case, white takes the screen: "picked ...", the name, about $ and its date, two facts, its own words | `n3` | 3.6 to 7.0 |
| 4 | GPT's case, orange takes the screen: the same, with three facts | `n4` | 7.3 to 11.7 |
| 5 | The band grows: "So a third AI, Gemini, judged them blind. Five times." | `n5` | 12.1 to 15.3 |
| 6 | One stamp per ask, 0.8 s apart; the tally counts in the band; the swap note | the judge | 15.6 to 19.5 |
| 7 | The reason: lead line, the reason huge, Gemini's own words, what it did not judge | `n6` | 19.9 to 22.7 |
| 8 | The pick: bell, the brand huge, the photo, about $ and its date | `n7` | 23.1 to 24.8 |
| 9 | The end card, then 1.5 s still | `n8` | 25.1 to 28.6 |

Silence after each line: 0.30, 0.22, 0.30, 0.38, 0.30, (the stamps) 0.42, 0.38, 0.28. A `|` in a spoken line marks the word at which the next thing appears on screen.

**The end card.** The pick stays on top, smaller. An ink panel rises to y 905: "SEARCH:" in orange capitals, a paper search pill in which "1 Billion Models" is typed, `1billionmodels.com` in orange, "product picks by AI", then three small lines: "AI-made. Synthetic voices." / "No <thing> was <verb>." (the piece's `disclosure`) / "We may earn a commission when you buy through our site." (fixed).

**Safe on YouTube Shorts and TikTok, one master.** No type and no photo above y 220 (top bar), below y 1480 (caption area) or right of x 900 from y 800 down (the column of buttons). Colour runs to the edges. `make.py` checks every frame.

## What a piece must respect

- Opens on the buyer's question, in the buyer's words, short enough for one line per world; the half that is Claude's pick goes on the white world, the other on the orange. What is spoken (`n1`) is what is shown. Ends on the pick, "1 Billion Models" and the address.
- Keep the spoken lines as short as the juicers ones: the voice sets the length (juicers 28.6 s; the others 29 to 33 s).
- Every word and number comes from the subject file: picks, specs, prices as "about $X" with the date, each model's quote in its own words, Gemini's real tally and its first reason. A tally that is not unanimous is told as it is: `votes` carries the real order, the band then counts "2 to 1", and the lines `n5` to `n7` say it truthfully.
- If Gemini sides with Claude's pick, the white world wins: nothing to set, it follows from `votes`.
- A sale price says so in its small line, with the regular price; an old price carries its real date ("as archived Sep 13, 2026"). The reason shows the prices the judge saw.
- A quote is a fragment of the model's own sentence, and never one that states as fact something the maker does not claim.
- No logos of Anthropic, OpenAI or Google, no invented buyer, no music.
- `copy`: `youtube_title` up to 70 characters, opening on the question; all three texts contain `1billionmodels.com`; description and caption contain the affiliate sentence; a tally is written "4 of 5", never with a slash; at most 5 hashtags; no links.
- `sources`: each photo with its maker, URL and credit, each price with its source and date; no Amazon address.

## The piece file

`question` (two lines: white world, orange world) · `claude` and `gpt` (`photo`, `credit`, `picked`, `name`, `price`, `price_note`, `facts`, `quote`, `stamp`, `say` for the judge's clip; `dial_rpm` only when a speed is the fact) · `judge` (`votes` in order, `a_is` which pick was labelled A at each ask, `blind_note`, `swap_note`) · `reason` (`lead`, `big`, `quote`, `note`, and `compare` when the reason is a price) · `pick` · `disclosure` · `say` (`n1` to `n8`) · `copy` · `sources`. `pieces/juicers/piece.json` is the model.
