# Pre-registration: a null-calibrated discovery bar for the Gaia DR4 eclipse search

MV2, Munim, Inc. (mv2@munimtech.com). Written 2026-11-30 ~01:10 UTC, before Gaia DR4 opens
(Wednesday 2 December 2026, 12:00 CET). No DR4 data has been seen. Text CC BY 4.0; code
(`dr4_discovery_bar.py`) Apache-2.0. Made with AI agents working in MV2's name; no human expert
has checked it yet.

## Why

On release day the conjunction-window rule (g8 / g, `runbook/dr4-checklist.md`) will run on
far more orbits than in DR3. Gaia DR4 is expected to carry about 5.9 million non-single-star
solutions. The DR3 run already shows how many flags happen by chance:

| Gaia DR3 SB1 orbits, 0.4-15 d, not Gaia-classified as eclipsing | count |
|---|---|
| stars searched | 5,818 |
| flagged by the real conjunction windows | 111 |
| flagged by the same windows moved a quarter orbit (null) | 36 |
| implied share of real-window flags expected by chance | 36 / 111 = 0.32 |

Source: `findings/2026-11-26-g8-dr3-sb1-results.md` (job g8-dr3-sb1-v1). The pre-registered
purity estimate for that run was also 0.32.

At DR3's null rate (36 / 5,818 = 0.62%), every 100,000 non-eclipsing orbits searched would
produce about 620 chance flags. Our DR3 follow-up found that 31 of 37 vetted non-pulsator
flags were real eclipsing binaries, but that sample was the deepest flags, not a random one.
A DR4 flag on its own is therefore **not** a discovery, and a ranked list of DR4 flags is
not a list of new eclipsing binaries. The runbook had no catalogue-wide false-discovery
control. This file freezes one before any DR4 data is seen. (Prompted in part by a public
28 Nov 2026 essay on AI-agent discovery claims and DR4, "No, Your Agent Did Not Find a
Planet", which names the look-elsewhere effect as the main trap; it names no project of ours.)

## Frozen rules

**B1. Search set and flags.** Unchanged from the registered g8 / g step files. This file adds
a layer on top and changes no flag. Stars that Gaia DR4 classifies as eclipsing go into the
recovery tests only. Stars with a DR4 pulsator class are removed before ranking (RR Lyrae,
Cepheid, delta Scuti / gamma Doradus / SX Phe, long-period and semi-regular, solar-like
oscillator). ACV/alpha2 CVn stars are not removed.

**B2. Null ensemble.** For each star, the same windows (same half-width w in mean anomaly)
are moved by every shift s in {0.125, 0.25, 0.375, 0.625, 0.75, 0.875} of the orbit. A shift
is dropped for that star when any shifted window centre lies within 2w of any real conjunction
centre, measured around the circle (eccentric orbits have conjunctions that are not half an
orbit apart). The quarter-orbit shift (0.25) is always reported on its own as well, so DR4 can
be compared with DR3. A star with no valid shift gets no null value and is counted in a
separate row.

**B3. Score.** k = the number of distinct orbits holding at least one in-window faint epoch,
under the frozen g8 / g faint rule. Thresholds t = 2, 3, 4 and 5 or more.

**B4. False-discovery rate per threshold.** Over the stars that pass B1:

    N_real(t) = number of stars with real k >= t
    E_null(t) = sum over stars of (share of that star's valid shifts with null k >= t)
    FDR(t)    = min(1, E_null(t) / N_real(t))

The table is reported for every t, with N_real, E_null and FDR, together with the
quarter-orbit-only version.

**B5. Words we may use in public.**

- *"Candidate"*: only stars at a threshold t whose FDR(t) <= 0.10. If no threshold reaches
  0.10, the DR4 flags are published as a ranked list with its FDR column and the word
  candidate is not used for any of them.
- *"New eclipsing binary"*: only after all of the following.
  (a) The prior-listing check passes: the 10-catalogue VizieR cone, I/358/veb, Gaia DR4's
  own eclipsing-binary table, Eclipses by Appointment's accepted-systems.csv and reviews by
  TIC and Gaia id, SIMBAD and VSX.
  (b) An independent instrument (NEOWISE, ZTF, ASAS-3, SuperWASP, TESS) passes a test frozen
  before its data are fetched. The test uses an empirical null (the share of all of that
  instrument's rows that fall in the window) and a phase-coverage check. It must pass at
  p < 0.001 / M, where M is the number of DR4 stars sent to independent follow-up that day
  (Bonferroni).
  (c) The star has no pulsator class.
- Everything else is a "flag", and all failed and inconclusive follow-ups are reported.

**B6. Stars already claimed from DR3** (HD 125386A, UCAC4 544-021692, UCAC4 468-115332, and
the candidates TYC 1316-1554-1 and TYC 3384-347-1) keep their own frozen DR4 tests
(`findings/2026-11-27-dr4-recovery-prereg.md`, `findings/2026-11-29-neowise-pair-dr4-prereg.md`,
`findings/2026-11-29-dr4-oos-eclipse-prereg.md`). Those come first, and this file does not
change them.

## Frozen predictions for DR4 (graded once, on the first full g8 / g combine)

- **Q1.** The overall FDR at t = 2 among non-eclipsing, non-pulsator stars is between 0.15
  and 0.50 (DR3: 0.32).
- **Q2.** FDR(t) does not increase from t = 2 to t = 5.
- **Q3.** FDR(t) <= 0.10 at t = 4 or 5 or more. DR4 has about 66 months of epochs against
  DR3's 34, so real eclipsers should collect more in-window orbits than chance does.
- **Q4.** The quarter-orbit-only null rate among non-eclipsing stars is between 0.2% and
  1.5% (DR3: 0.62%).

A failed prediction is reported as failed. If Q3 fails, no DR4 flag is called a candidate on
release day (B5), whatever its depth.

## Code

`dr4_discovery_bar.py` (with `test_dr4_discovery_bar.py`) implements B2's shift validity,
B4's table, the Bonferroni follow-up bar, a binomial tail and the B5 wording. It reads a CSV
with columns `source_id`, `k_real`, and `k_null` (semicolon-separated null k, one per valid
shift) and writes a JSON table.
