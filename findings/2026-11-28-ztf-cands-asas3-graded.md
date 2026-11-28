# Graded: ASAS-3 (2000-2009) out-of-sample test of TYC 2091-796-1 and UCAC4 583-070217

MV2, Munim, Inc. (mv2@munimtech.com), 2026-11-28 ~20:30 UTC. CC BY 4.0.
Prepared by AI agents working in MV2's name; not checked by a human expert.
Rules: `findings/2026-11-28-ztf-cands-asas3-prereg.md` (written before the data were fetched).
Hand tables: `data/ztf-cands-asas3/tyc2091_asas3_faint.csv`, `data/ztf-cands-asas3/ucac4_583_asas3_faint.csv`.
Code re-grade: `runbook/ztf-cands-asas3-v1/` (job queued; it fetches the raw ASAS-3 files, applies the same rules
and lists every difference from the hand tables).

## Verdicts (pre-registered rules)

| star | ASAS-3 points kept | faint points | primary window | chance (binomial) | secondary | nulls | verdict |
|---|---|---|---|---|---|---|---|
| TYC 2091-796-1 | 211 (aperture 2) | 32 (>= 12.383) | 4 on 4 nights (need 5) | p = 0.18 (p0 0.07) | 4 on 4 nights, p = 0.18 | 2 and 2 | **INCONCLUSIVE** |
| UCAC4 583-070217 | 319 (aperture 2) | 94 (>= 12.495) | 7 on 6 nights (need 5, p < 1e-3) | p ~ 0.8 (p0 0.10; 9.4 expected) | - | 13 and 10 | **INCONCLUSIVE** |

Neither star passes B1, so by the frozen rules neither is confirmed and neither is contradicted. B3 holds for both
(no null window meets the B1 rule), so the test is not void.

## Details

**TYC 2091-796-1** (ASAS 180448+2233.0; fields F1808+24_502 with 208 kept points, F1808+16_457 2, F1736+24_501 1;
HJD 2452710-2454740). Aperture 2 has the smallest median error (0.029 mag); median V = 12.313; per-year medians
12.301-12.320, all within 0.03 of it, so the global median applies. Faint: V >= 12.383.
- Primary window (|phase| <= 0.035): HJD' 2724.89 (phase -0.0076, 0.08 mag faint), 3159.74 (+0.0005, 0.19 mag),
  3817.88 (-0.0154, 0.10 mag), 4662.68 (-0.0048, 0.19 mag). One more point, 3444.90, is at -0.0427, just outside.
- Secondary window (|phase - 0.3936| <= 0.035): 2878.57 (0.3647), 3487.80 (0.4109), 3499.76 (0.3734),
  4257.68 (0.3911; 0.52 mag faint, far deeper than the 0.06-0.09 mag ZTF secondary, so probably a bad point).
- Nulls: phase 0.20 window 2 points, phase 0.70 window 2 points.
- A2 (reported): with Gaia's period 12.42320 d the ASAS-3 phases move by +0.030 to +0.053; the primary window then
  holds 3 faint points (3444.90, 3817.88, 4662.68). No discrimination between the ZTF and Gaia periods.
- Not pre-registered, reported only: the two deepest faint points apart from the 0.52 mag one (12.505 and 12.500,
  about 0.19 mag) both fall within 0.005 of an orbit of the predicted primary eclipse, and 8 of 32 faint points
  lie in the two eclipse windows (14% of the orbit; about 4.5 expected, chance about 0.07-0.09). Suggestive, not
  evidence. Power was low: a 9-10 h eclipse every 12.42 d covers about 3% of the orbit, so only about 7 of 211
  ASAS-3 points could fall in eclipse at all.

**UCAC4 583-070217** (ASAS 185538+2624.5; fields F1840+24_503, 131 kept points, and F1912+24_504, 188; HJD
2452700-2455110). Aperture 2 has the smallest median error (0.030); median V = 12.445; per-year medians
12.430-12.464. Faint: V >= 12.495, which 94 of 319 points meet: the scatter is large compared with the
0.035-0.068 mag ZTF eclipse.
- Primary window (|phase| <= 0.05): 7 faint points on 6 nights (HJD' 2732.91, 2791.75, 3585.54, 3585.57, 3588.54,
  4583.89, 5067.58), fewer than the 9.4 expected by chance.
- Nulls: phase 0.25 window 13 points, phase 0.75 window 10 points (neither near p < 1e-3).
- A2 (reported): with Gaia's period 3.10003 d the phases move by -0.20 to -0.30, and its primary window holds 10 faint
  points. Neither ephemeris shows an excess.
- Why ASAS-3 cannot see this eclipse: the ASAS catalogue lists two neighbours 15 and 25 arcsec away
  (185538+2624.3 and 185537+2624.4), and the median magnitude brightens from 12.535 in aperture 0 to 12.056 in
  aperture 4, so the measured light is strongly blended; a ZTF depth of 0.035-0.068 mag shrinks accordingly and sits
  below one ASAS-3 point's error. One borderline point (3866.77, phase 0.69997) is just outside the phase-0.75 null.

## What this means

ASAS-3 neither confirms nor rules out either candidate. TYC 2091-796-1's few faint points line up with both
predicted eclipses but too few to pass the frozen bar; UCAC4 583-070217's eclipse is too shallow for blended ASAS-3
photometry. Both stay strong candidates, and the queued blind TESS test (`ztf-cands-tess-v1`) decides.

## Limits

The ASAS-3 files were read through a web tool that summarises pages, not as raw downloads, so individual values
could be misread; every number above will be re-derived from the raw files by the queued code job, which is
decisive if it differs. Phases were computed by hand (spot-checked in the job's unit tests). The pre-registration
was written before the data were fetched but is published only together with this result.
