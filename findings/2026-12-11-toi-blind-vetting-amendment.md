# Amendment: vetting tests for brown-dwarf-mass companions in the blind Gaia DR4 search (toi-blind-rvfit-v2)

Written and frozen 2026-12-11, about 22:00 UTC, while the pre-registered search `toi-blind-rvfit-v2` (VERSION 0.1.1,
`findings/2026-12-10-toi-blind-rvfit-prereg.md` and `findings/2026-12-11-toi-blind-rvfit-v2-amendment.md`) was still
running on MV2's Dell: its progress log had reached 575 of 1,276 TOIs, and the final results file and grades did not
exist yet. Code: `runbook/toi-blind-vet-v1/vet_d1.py` (VERSION 0.1.0) and `test_vet_d1.py`. Made with AI agents
working in MV2's name; no human expert has checked it. Licence Apache-2.0 (code), CC BY 4.0 (text).

## What this changes and what it does not

**Unchanged:** the sample, the frozen fit and decision rule (`toi_bd_rvfit.assess()` 0.1.0), and the five graded
predictions C1, C2, N1, D1 and D2. They are graded only by `toi_blind_rvfit.grade()` on the finished run, exactly as
pre-registered. A D1 PASS or FAIL stands as coded.

**Added:** five vetting tests, applied after grading to every verified row with a frozen mass of 13-80 Jupiter masses,
before any such object is called a brown-dwarf candidate in public. The pre-registration already promised "a
literature and ExoFOP check, ... the neighbour list within 5 arcsec, RUWE, the binned velocity curve" for any D1
object; this amendment turns those words into fixed numbers and adds two time-domain tests, so the vetting cannot be
tuned to the answer.

## Why now (what was seen, stated plainly)

The progress log prints one line per verified fit. Among the first 575 TOIs it listed one open candidate in the
brown-dwarf range, **TOI-2597.01** (TIC 220139435, Gaia DR4 3326132419027232768, PC, P = 3.604 d, K = 2.95 km/s,
m2 about 30.6 MJup). We looked at it by hand (exploratory, not a graded result):

- Its 22 Gaia epoch velocities sit near 4.8 km/s from 2021 to early 2022 (Gaia times 2129-2828) and near 9.3 km/s
  afterwards (2877-3537). The early epochs all fall at TESS phases 0.14-0.42 and most later ones at 0.6-1.05, so a
  slow change in velocity, sampled this way, looks like a wobble at the TESS period. The later epochs alone show a
  much smaller phase signal.
- Gaia DR4 gives RUWE 8.18 and rv_renormalised_gof 8.0 for the star; it has no DR4 orbit solution.
- ExoFOP lists speckle images (SOAR 2021, Gemini 'Alopeke 2022 and 2025) that resolve a near-equal companion star
  about 0.09 arcsec away (about 30 au at the Gaia distance), so Gaia's spectrum is a blend of two stars.
- TRES spectra (13, April 2021) give vsini about 24 km/s and Teff about 6,800 K.

So the frozen rule, which has no time term, can verify a drift or a blend as a brown dwarf. The same log also shows
the method working where the answer is known: TOI-2330.01 (KP; WASP-128 b, 37.2 MJup in Hodzic et al. 2018,
arXiv:1807.07557) came out at 32.1 MJup, TOI-503.01 (54 MJup, Subjak et al. 2020) at 59.0, and TOI-1406.01 at 55.8,
while the known planets TOI-1148.01, TOI-1431.01 and TOI-2145.01 came out at 5.2, 3.3 and 7.6 MJup.

## The tests (frozen numbers)

- **V1 trend.** Refit v = gamma + c (t - tmean) + a sin(2 pi phi) + b cos(2 pi phi). Pass if K = -a is at least
  5 sigma (errors scaled by sqrt of the reduced chi-square when above 1) and at least half of the frozen K.
- **V2 halves.** Split the epochs in time order into two halves; fit each with the frozen `toi2836_rvfit.fit()`.
  Pass if both K are at least 2 sigma (scaled) and differ by at most 3 sigma combined. A half with fewer than
  5 epochs, or a singular fit: not testable (counts as not passed).
- **V3 coverage.** At least 2 epochs within 0.125 in phase of each quadrature (0.25 and 0.75).
- **V4 RUWE.** Gaia DR4 ruwe below 1.4.
- **V5 blend.** No other Gaia DR4 source within 5 arcsec less than 3 magnitudes fainter in G than the target.

`vetted_rv` = V1, V2 and V3 pass; `vetted` = all five pass.

## Predictions for the vetting (graded by `grade_vet()` as coded)

- **VC (calibration).** Rows in the brown-dwarf range whose TFOPWG disposition is CP or KP (known transiting
  companions): at least two thirds pass all five tests. Needs at least 3 such rows, else not gradable. If VC fails,
  the tests are too strict and a vetting failure of an open TOI says little.
- **VD (report, no threshold).** The list of open TOIs (PC/APC) that pass all five tests. Only these are called
  brown-dwarf candidates in public, and only after an ExoFOP and literature check. Expectation, stated before the
  data: TOI-2597.01 fails (V4 for certain; V2 likely); 0 to 3 open TOIs pass.

## Also run (exploratory, labelled as such)

The same code is run once on the 8 December fixed-ephemeris results (`data/toi-bd-rvfit/`, 16 stars, graded and
published) to see whether the published masses (TOI-4775.01 about 36 MJup and seven others) survive V1-V3. Those rows
have no stored RUWE or neighbour list, so only `vetted_rv` is meaningful for them. This is a check of published work
after the fact, not a pre-registered test, and will be reported whatever it shows, including corrections.
