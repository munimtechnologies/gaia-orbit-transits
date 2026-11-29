# TYC 3614-1907-1: pre-registered NEOWISE eclipse test (frozen 2026-11-29 ~20:55 UTC)

MV2, Munim, Inc. Made with AI agents working in MV2's name; not yet checked by a human expert. Licence CC BY 4.0.

Written BEFORE any NEOWISE photometry of this star was fetched. One flag-only query (cc_flags, nb,
qual_frame, moon_masked, saa_sep; no times, no magnitudes) is allowed before step 2 to set the flag cut,
per the playbook lesson "look at cc_flags/nb before freezing cuts". Its outcome is recorded in the graded
file, and the cut it selects is the one rule below marked [FLAG-CUT].

## Star
- TYC 3614-1907-1 = TIC 430687563 = Gaia DR3 2000830001125603968 = 2MASS J22144653+5031432
  (SIMBAD main id "Cl* NGC 7243 JFA 2530"; parallax 3.206 +/- 0.014 mas, about 312 pc, so a foreground
  star, not a member of NGC 7243 at about 870 pc; no row within 5" in Cantat-Gaudin+2020, Hunt+2023 or
  Hunt+2024 member lists, checked 29 Nov 2026).
- RA 333.69399, Dec +50.52870, G 9.94.
- Gaia DR3 SB1 orbit (from findings/2026-11-27-sb1-tier2-prereg.md): P = 3.3597641 +/- 0.0000302 d,
  e = 0.021 +/- 0.007, K1 = 68.62 km/s. conj0 (visible star behind = predicted primary eclipse) at Gaia
  time 2191.2102 = BTJD 388.7102; conj1 = conj0 + 1.6455 d (phase 0.4898).
- Prior listings (29 Nov 2026 ~20:45 UTC): VizieR (CfA) 60" cone of ten variable/EB catalogues: only VSX
  OID 8085528, a Gaia DR3 'VAR' with a spurious 0.0249 d period (G 9.90-10.05); TESS Ten Thousand table 2
  rows within 60" are other stars (TIC 430687570, 430687598); no ASAS-SN, ZTF, ATLAS, IJspeert, Prsa,
  GCVS/NSV row. Web search for "TYC 3614-1907-1" OR "TIC 430687563": no page about the star.

## Data
NEOWISE-R single exposures, IRSA table neowiser_p1bs_psd, every row within 3.0" of the position
(CONTAINS(POINT, CIRCLE r = 0.000833 deg)). W1 only. Time: BTJD = MJD - 56999.5.
Phase: phi = frac((BTJD - 388.7102) / 3.3597641), in [0, 1).

## Cuts
- keep qual_frame > 0, w1mpro and w1sigmpro not null, saa_sep > 0, moon_masked first digit (W1) == '0'.
- [FLAG-CUT] cc_flags first character (W1) == '0' AND nb == 1, UNLESS fewer than 60% of rows pass that,
  in which case drop the cc_flags/nb cut and use only the rows above (decided from the flag-only query).

## Definitions
- med = median W1 of kept rows; s = 1.4826 * MAD of kept rows.
- Faint exposure: w1mpro >= med + max(0.04, 3 s) AND w1mpro >= med + 2.5 * w1sigmpro.
- Windows (half-width 0.10 in phase; covers 8x-inflated Gaia period error over the ~935 orbits to 2024
  plus a predicted half-duration of about 0.035): W0 = |phi - 0| <= 0.10 (circular), W1 = |phi - 0.4898|
  <= 0.10. Coverage of W0 or W1 = 0.40.
- Visit: exposures separated by less than 20 days.

## Binding test T (one test, one verdict)
n = faint exposures; k = faint exposures in W0 or W1; k0 = in W0; v = distinct visits among those k.
p = binomial upper tail P(X >= k | n, 0.40).
- PASS: k >= 3, p <= 0.001, k0 >= 1, v >= 2.
- FAIL: n >= 5 and p > 0.10, OR n >= 3 and k = 0.
- INCONCLUSIVE: everything else (including n < 3).
Best achievable p: n = k = 3 gives 0.064 (cannot pass); n = k = 8 gives 6.6e-4 (can pass).

## Supporting (non-binding) descriptors
- D1: median W1 of all kept rows in W0 minus median of rows outside |phi|>0.15 and |phi-0.4898|>0.15.
- D2: same for W1 window. Prediction: D1 > D2 > 0 (primary at conj0, secondary ratio ~0.29 from the model
  in sb1-tier2-prereg).
- D3: phase-shift null for D1: the same statistic at window centres 0.25 and 0.75 (should be ~0).

## What follows
PASS: the star is a new eclipsing binary confirmed on an independent instrument and wavelength, with the
timing fixed by Gaia's velocity orbit alone; it joins the DR4 checks and the article table. FAIL or
INCONCLUSIVE: not claimed; the queued TESS test (sb1-tier2-tess-v1, E1-E3) decides. Either way the result is
published. Hand grade first; a code re-grade (job tyc3614-neowise-v1, fetching the same query itself) must
reproduce n, k, k0 and the verdict.
