# Pre-registration: ASAS-3 (2000-2009) out-of-sample test of two ZTF eclipse candidates

MV2, Munim, Inc. (mv2@munimtech.com), 2026-11-28 ~19:45 UTC. CC BY 4.0.
Prepared by AI agents working in MV2's name; not checked by a human expert.
Written BEFORE any ASAS-3 data for these two stars were fetched by anyone working for MV2. It is committed
together with the result (the publish lane runs after the run), so the timestamp above is our statement,
not an external proof; the job `runbook/ztf-cands-asas3-v1/` re-applies these frozen rules in code.

## Why

`findings/2026-11-28-ztf-shallow-flags-graded.md` found, after the fact, eclipses in ZTF g (2018-2025) of two
Gaia DR3 single-lined binaries listed nowhere as eclipsing, and froze ephemerides from ZTF alone. A blind TESS
test (`ztf-cands-tess-v1`) is queued. ASAS-3 (V band, 2000-2009) is an independent instrument and decade, so
an eclipse found at the frozen ZTF ephemeris carried 300-2,600 orbits back is an out-of-sample test that no
fit has seen. UCAC4 468-115332 was confirmed this way on 28 Nov. The third ZTF candidate, UCAC4 677-002225
(Dec +45), is north of ASAS-3 and is not tested here.

## Stars and frozen ephemerides (BTJD = BJD - 2457000; ASAS gives HJD - 2450000, so BTJD = HJD' - 7000)

| star | Gaia DR3 | RA, Dec (deg) | ASAS-3 id tried first | T0 (BTJD) | P (d) | eclipses at phase |
|---|---|---|---|---|---|---|
| TYC 2091-796-1 (TIC 135364450) | 4576721896566803072 | 271.20177, +22.54913 | 180448+2232.9 | 395.4568 | 12.421463 | 0 (primary), 0.3936 (secondary) |
| UCAC4 583-070217 (TIC 358858602) | 4535010166315168640 | 283.91020, +26.40807 | 185538+2624.5 | 2929.0475 | 3.100431 | 0 (primary) |

If an id fails, use the nearest ASAS-3 source within 30 arcsec of the Gaia position (also try the id with the
last digit of the declination minutes changed by 1, as ASAS ids are truncated).

Alternative period for discrimination (reported test A2 only): Gaia's own P = 3.10003 d (UCAC4 583-070217) and
12.42320 d (TYC 2091-796-1), same T0.

## Data cuts

- ASAS-3 V, grade A and B only; drop magnitudes >= 29 (missing).
- Aperture: the one with the smallest median error over the kept points (report which).
- median V = median of all kept points. Per-calendar-year medians are reported; if any year with >= 20 points
  differs from the global median by more than 0.03 mag, the code re-grade with per-year medians decides.
- Faint point: V >= median + 0.07 mag (TYC 2091-796-1; ZTF primary up to 0.127 mag, secondary 0.06-0.09 mag)
  and V >= median + 0.05 mag (UCAC4 583-070217; ZTF depth 0.035-0.068 mag).

## Windows and chance rate

phase = ((BTJD - T0) / P) mod 1, wrapped to (-0.5, 0.5].
- TYC 2091-796-1: primary window |phase| <= 0.035; secondary window |phase - 0.3936| <= 0.035;
  null windows |phase - 0.20| <= 0.035 and |phase - 0.70| <= 0.035. Half-width = half the expected 9-10 h
  eclipse (0.017 of an orbit) + 0.018 for ephemeris drift over ~300-430 orbits.
- UCAC4 583-070217: primary window |phase| <= 0.05; null windows |phase - 0.25| <= 0.05 and
  |phase - 0.75| <= 0.05. Half-width = half the expected ~4.4 h eclipse (0.03) + 0.02 drift (the period error
  0.000024 d over ~2,100 orbits is 0.016 of an orbit).
- Chance rate p0 = full width of the window as a fraction of the orbit (0.07 and 0.10). Neither period is near
  a simple fraction of a day, so 10 years of nightly sampling covers phase evenly; the code re-grade also
  reports p0 as the fraction of ALL kept points that fall in the window, and if that is larger it is used.
- Test statistic: k = number of faint points in the window, out of n = all faint points; probability
  p = P(X >= k), X ~ Binomial(n, p0).

## Tests

- B1 (primary): k >= 5 faint points on >= 4 different nights in the primary window, and p < 1e-3.
- B2 (secondary, TYC 2091-796-1 only): k >= 3 on >= 3 nights in the secondary window, and p < 1e-2.
- B3 (nulls): neither null window meets the B1 rule.
- A2 (reported, both stars): faint count in the primary window under the Gaia period vs under the ZTF period.

## Outcomes

- UCAC4 583-070217: B1 and B3 pass -> eclipsing binary confirmed out of sample in ASAS-3.
- TYC 2091-796-1: B1, B2 and B3 pass -> eclipsing binary with its eccentric secondary eclipse confirmed out
  of sample; B1 and B3 only -> primary confirmed, secondary not seen.
- B1 fails -> INCONCLUSIVE (ASAS-3 too noisy for these depths at V ~ 12.4-12.6), not evidence against.
- B3 fails -> the test is void (faint points are not phase-specific).
This test cannot give depths or masses; the TESS job remains the test for those.
