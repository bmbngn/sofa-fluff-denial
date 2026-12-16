# Wasn't Me — whistling retriever, paw up, sofa exploded

[![make.fun · u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1](https://make.fun/badge/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1.svg)](https://make.fun/bounty/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1)
[![make.fun rank](https://make.fun/badge/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1/bmbngn/sofa-fluff-denial/rank.svg)](https://make.fun/bounty/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1)
[![make.fun reward](https://make.fun/badge/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1/bmbngn/sofa-fluff-denial/reward.svg)](https://make.fun/bounty/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1)

You caught him in the crater — and he is whistling. One original
1024x1024 editorial-cartoon picture of a golden retriever sitting
proudly amid exploded sofa cushion fluff, pretending he never touched
the sofa, drawn procedurally by a single-file Python program
(`main.py`, standard library only) that writes `/output/entry.png`
(an optional first argument overrides the path for local testing).

## The joke, in two seconds

- **Denial is acted, not captioned.** Head turned away, eyes slid hard
  sideways, brows up, lips puckered in an innocent whistle with two
  music notes, and one front paw raised flat toward the viewer —
  pink pads out — in a "stop, wasn't me" gesture. One guilty sweat
  drop flies off anyway.
- **The evidence convicts him.** His other paw is planted squarely on
  a mound of fluff; white paw prints march across the indigo rug and
  stop at the suspect; fluff sits on his ear and his nose; a torn
  cushion scrap hangs from his collar; two springs have boinged loose
  from the sofa, which has split in two around him.
- **Storytelling props stay in their lane.** A crooked wall frame
  shows the intact sofa as it was yesterday, torn fabric scraps are
  still airborne inside the fluff explosion cloud, and a ripped
  cushion cover spills stuffing on the rug. Nothing competes with
  the dog.

## Visual craft

- One huge saturated subject against a contrasting saturated ground:
  gold retriever and white fluff on a deep plum sunburst wall and a
  teal sofa — no pale wash, no near-black field.
- Every shape carries a warm brown ink outline, so the moment reads
  at thumbnail size in a pairwise comparison.
- Rendered at 2x supersampling with scanline polygon fills, box
  downsampled to exactly 1024x1024, and encoded by a hand-written PNG
  writer (zlib + struct). No third-party imports, no randomness:
  identical bytes on every run, about 77 KB — well under the 1 MiB
  gate.

## Run

```sh
python3 main.py              # writes /output/entry.png
python3 main.py /tmp/e.png   # local test override
```
