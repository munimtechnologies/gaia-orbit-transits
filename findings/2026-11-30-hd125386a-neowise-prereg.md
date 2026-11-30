# HD 125386A: pre-registered NEOWISE infrared eclipse-timing test

MV2, Munim, Inc. (mv2@munimtech.com). Licence CC BY 4.0. Made with AI agents working in MV2's name; not yet
checked by a human expert.

Frozen 2026-11-30 ~13:35 UTC, BEFORE any NEOWISE (or WISE/AllWISE) photometry of this star was fetched or
looked at. The only earlier looks at this star's photometry are Gaia DR3 epoch photometry (G band) and ASAS-3
V band (findings/2026-11-26-hd125386a-asas3.md). This file is committed together with the graded result in
the same commit (no shell in the run), so the freeze time rests on this statement and on the run log.

## Why

HD 125386A (TIC 1021067547, Gaia DR3 5854558019550047872, G = 9.5) was found as an eclipsing binary from
Gaia DR3 epochs at Gaia's spectroscopic conjunction and confirmed with ASAS-3 (2000-2009; 18 of 22 faint
points at the conjunction, p = 1.8e-8). ASAS-3 blends A with B (2.4"), and both earlier data sets are
optical. NEOWISE (2014-2024, W1 3.4 um) is a third instrument, a third decade and a new wavelength, and
spans the Gaia DR3 baseline itself, so it tests whether the eclipses are still there at Gaia's ephemeris.

## Target and ephemeris (frozen, Gaia DR3 orbit only; nothing fitted to ASAS-3 is used)

- Position (Gaia DR3, J2016): RA 215.32962, Dec -61.64882.
- P = 3.6734168627 +- 0.00016819 d (Gaia DR3 SB1).
- conj0 (A star behind its companion; Gaia's four faint G epochs and the ASAS-3 faint points sit here):
  Gaia time 2192.44204 = BTJD 389.94204 (BTJD = Gaia time - 1802.5).
- conj1 = phase 0.50523 after conj0 (e = 0.016, nearly circular).

## Data and time conversion

- IRSA TAP table neowiser_p1bs_psd, all rows within 3.0" (0.000833 deg) of the position above; W1 only.
- BTJD = MJD - 56999.5 (barycentric correction <= 0.0004 in phase, ignored).
- phi = frac((BTJD - 389.94204) / 3.6734168627), mapped to [-0.5, 0.5).

## Quality cuts

qual_frame > 0; w1mpro and w1sigmpro not null; saa_sep > 0; first (W1) character of moon_masked = '0'.
[FLAG-CUT] also W1 character of cc_flags = '0' and nb = 1; if fewer than 60% of rows survive it, drop
FLAG-CUT and keep the cuts above. (A and B, 2.4" apart, are one blended WISE source; nb = 1 is expected.)

## Faint exposures

med = median W1 of kept rows; s = 1.4826 x MAD of kept rows.
Faint if w1mpro >= med + max(0.04, 3 s) AND w1mpro >= med + 2.5 w1sigmpro.

## Window

W0: |phi| <= 0.12 (coverage 0.24). Rationale: Gaia's 1-sigma period error carried over the ~380-880 orbits
between the NEOWISE years and conj0 is 0.02-0.04 in phase (2 sigma <= 0.08), plus the eclipse half-width
~0.03 of an orbit (system model: central eclipse 0.054-0.060 of the orbit). Same width as the ASAS-3 test.
Visits: exposures less than 20 days apart.

## Binding test T

n = faint exposures; k = faint exposures in W0; v = distinct visits among the k.
p = binomial upper tail P(X >= k | n, 0.24).
- PASS: k >= 3, p <= 0.001, v >= 2.
- FAIL: (n >= 5 and p > 0.10) or (n >= 3 and k = 0).
- INCONCLUSIVE: anything else (including n < 3).
Reference: n = k = 5 gives p = 7.96e-4 (can pass); n = k = 4 gives 3.3e-3 (cannot).

## Expected depth (non-binding)

Black-body W1 shares (R^2 T, Rayleigh-Jeans): A (1.8 Rsun, 8000 K) ~0.61, B (F star, ~1.5 Rsun, 6700 K)
~0.35, K dwarf (0.65 Rsun, 4300 K) ~0.04. Gaia's resolved dips of 0.04-0.20 mag in A alone therefore
become ~0.02-0.11 mag in the blended W1 light. Secondary eclipse (K dwarf behind A): up to ~0.04 mag in
W1, much more visible than in V (~0.006 mag), but only if the eclipse is close to total.

## Non-binding descriptors

- D1: median W1 of kept rows with |phi| <= 0.03 minus median of kept rows with |phi| > 0.10 and
  |phi - 0.50523| > 0.10 (out-of-eclipse). Prediction D1 > 0, 0.02-0.11 mag.
- D2: same for |phi - 0.50523| <= 0.03 (secondary). Prediction 0 <= D2 <= 0.04, D2 < D1.
- D3: phase-shift null: D1 recentred at phi = +0.25 and -0.25; should be near 0.
- D4: best-fit offset of conj0: median phi of the faint in-window exposures (a check of Gaia's period over
  ~10 years; the ASAS-3 points gave a +0.00006 d correction).

## Consequences

PASS: HD 125386A's eclipses confirmed on a third instrument and in the infrared, on Gaia's own frozen
ephemeris; added to the article. FAIL or INCONCLUSIVE: reported as such in the article and here. Graded by
hand from the IRSA rows; a code re-grade job may follow.
