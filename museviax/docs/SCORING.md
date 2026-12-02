# How the styling score works

No randomness is involved. The same photo always gives the same score. The score is the sum of up to four rule-based components; each is returned with its points and explanation.

| Component | Weight | Rule |
|---|---|---|
| **Colour harmony** | 35 | Looks at the *main colours* (each covering at least 8% of the outfit). Neutrals (black, white, grey, beige/cream/tan, navy) always coordinate. Among the non-neutral colours: one accent on a neutral base = 0.95; analogous (hues within 35 degrees) = 0.90; complementary (about 180 degrees) = 0.85; contrasting pair (100-155 degrees) = 0.65; two colours that are close-but-not-matching = 0.35; 3+ saturated colours = 0.30 (muted = 0.55). Muted/pastel pairs get a small bonus. |
| **Palette control** | 25 | 1-3 main colours = 1.0; 4 = 0.7; 5+ = 0.4. |
| **Tonal contrast** | 20 | Lightness gap between lightest and darkest main colour: `0.45 + gap x 1.4`, capped at 1.0. A single dominant tone scores 0.6. |
| **Outfit completeness** | 20 | **Only when a clothing detector is active.** Top + bottom (or dress) 0.7, footwear +0.2, accessory/outerwear +0.1. |

Component value (0-1) x weight = points. If completeness cannot be assessed (no detector), it is shown as **Not assessed** and the other three are rescaled so the total is still out of 100 (weights 43.8 / 31.3 / 25).

Labels: 85+ Excellent, 70+ Good, 55+ Decent, below 55 Needs work.

## Style label (colour-based estimate)
Dark Minimal, Clean Minimal, Classic Neutral (mostly neutrals, by brightness); Bold Statement (saturated colour leads); Soft Pastel; Earthy Natural (warm browns/olives/greens); otherwise Contemporary Casual. Silhouettes and fabrics are not analysed.

## Recommendation match (0-100)
`65% colour compatibility + 35% category relevance`, only for products that are available and in stock in the chosen store; matches below 40 are dropped and at most 3 per category are shown.
- Colour: neutral product with a colourful outfit 0.78; accent colour for an all-neutral outfit 0.82 (muted) / 0.62 (loud); same family 0.90; complementary 0.85; contrasting 0.60; competing colour 0.25.
- Category (only when categories were detected): missing footwear/top/bottom 1.0; accessories/outerwear 0.9; categories already worn are reduced.
The reason text on each card is generated from exactly these facts.

All thresholds are in `ai-engine/museviax_ai/coordination.py` and `recommend.py`.
