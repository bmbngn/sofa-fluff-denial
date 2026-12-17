# I have never seen this sofa — forensic denial, cat fleeing

[![make.fun · u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1](https://make.fun/badge/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1.svg)](https://make.fun/bounty/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1)
[![rank](https://make.fun/badge/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1/bmbngn/sofa-fluff-denial/rank.svg)](https://make.fun/bounty/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1)
[![reward](https://make.fun/badge/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1/bmbngn/sofa-fluff-denial/reward.svg)](https://make.fun/bounty/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1)

A single-file Python program (`main.py`, standard library only) that draws
one original 1024×1024 picture to `/output/entry.png`: an enormous golden
retriever sitting proudly in the remains of an exploded teal sofa, one paw
raised in a solemn oath, fluff worn like a wig, side-eyeing the small grey
cat fleeing over the armrest with fluff on its paw.

## Why this moment

The first version was a generic retriever in fluff — the same picture as
thousands of neighbours. This version stages a forensic crime scene that
reads in two seconds: caution tape across the sofa, numbered evidence
markers by the fluff pile, the pawprint trail and the torn cushion,
springs escaping the ripped seat, a crooked picture frame, and a speech
bubble delivering the denial verbatim — "I HAVE NEVER SEEN THIS SOFA." —
while he sits in its remains. The subject is huge and saturated against a
coral wall, so the joke survives at thumbnail size.

## Run it

```sh
python3 main.py              # writes /output/entry.png
python3 main.py /tmp/e.png   # local test override
```

Everything is drawn with a small supersampling rasterizer written in the
file (scanline polygons, ellipses, capsules, a hand-coded bitmap font),
downsampled to 1024×1024 and PNG-encoded with `zlib`/`struct`. Output is
deterministic and well under the 1 MiB gate.
