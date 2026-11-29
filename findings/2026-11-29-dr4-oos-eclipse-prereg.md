# Pre-registration: Gaia DR4 out-of-sample test of nine eclipse ephemerides

MV2, Munim, Inc. Written 29 Nov 2026 ~20:00 UTC, about 2.5 days before Gaia DR4 (2 Dec 2026, 12:00 CET),
when no DR4 data were public. Made with AI agents working in MV2's name; no human expert has checked
it. Text CC BY 4.0; code Apache-2.0.

## Why

Four stars from MV2's blind Gaia DR3 eclipse search are claimed as new eclipsing binaries on
non-TESS evidence only (ASAS-3, ZTF, NEOWISE). Five more flags are open: two passed ZTF but were
inconclusive in NEOWISE, one southern flag was inconclusive and two failed a NEOWISE time-split test
(findings/2026-11-29-south-neowise-split-graded.md). Gaia DR4 publishes G-band epoch photometry for
every source over 66 months. The epochs after DR3's data end (28 May 2017, BTJD 901.5) were never
seen by anyone and were used in no fit. They test every ephemeris below with an independent
instrument. For HD 125386A, TYC 2091-796-1, UCAC4 677-002225 and the three southern stars they are
also out of sample in TIME (the ephemerides come from Gaia DR3's orbit or are anchored before 2017).
For the three ZTF-fitted ephemerides (UCAC4 468, 544, 583) the DR4 epochs fall inside ZTF's
2018-2020 span, so only the photometry is independent, not the timing. We say so in every verdict.

TYC 1316-1554-1 and TYC 3384-347-1 already have their own DR4 test (D3 in
findings/2026-11-29-neowise-pair-dr4-prereg.md) and are not repeated here. Stars confirmed in TESS
(HD 250735, BD+15 2743, HD 11239, TYC 6340-23-1) are covered by findings/2026-11-27-dr4-recovery-prereg.md.

## Frozen ephemerides (BTJD = BJD - 2457000)

| id | star | Gaia DR3 | P (d) | T0 (BTJD) | secondary phase | half-width | w | group | ephemeris source |
|---|---|---|---|---|---|---|---|---|---|
| A1 | HD 125386A | 5854558019550047872 | 3.6734169 | 389.94204 | none (invisible) | 0.04 | 0.08 | claimed | Gaia DR3 SB1 conjunction (Gaia time 2192.44204); ASAS-3 2000-09 confirms |
| A2 | TYC 2091-796-1 | 4576721896566803072 | 12.421463 | 395.4568 | 0.3936 | 0.02 | 0.08 | claimed | ZTF fit, frozen 28 Nov; NEOWISE 2016-23 confirms |
| A3 | UCAC4 468-115332 | 4289848214689460736 | 5.358483 | 2820.4166 | 0.7112 | 0.03 | 0.12 | claimed | ZTF g fit (HJD-2457000), secondary from Gaia e, omega |
| A4 | UCAC4 544-021692 | 3350386649103238016 | 7.245074 | 3094.8414 | 0.4993 | 0.03 | 0.12 | claimed | ZTF r fit (HJD-2457000) |
| O1 | UCAC4 583-070217 | 4535010166315168640 | 3.100431 | 2929.0475 | none | 0.03 | 0.06 | open | ZTF fit; NEOWISE inconclusive |
| O2 | UCAC4 677-002225 | 391817260687992960 | 11.363060 | 395.2982 | none | 0.03 | 0.06 | open | ZTF fit; NEOWISE inconclusive |
| O3 | UCAC4 153-142748 | 5890772462234597504 | 6.03788306 | 394.7187 | 0.5845 | 0.04 | 0.16 | open | NEOWISE stage-1 freeze (Amendment 2) |
| O4 | UCAC4 174-122012 | 5893422117806670464 | 7.33982423 | 388.6061 | 0.5733 | 0.04 | 0.16 | open (withdrawn) | NEOWISE stage-1 freeze (Amendment 2) |
| O5 | UCAC4 162-129072 | 5891565832921994240 | 5.40044161 | 388.6289 | 0.6628 | 0.04 | 0.16 | open (withdrawn) | NEOWISE stage-1 freeze (Amendment 2) |

Phase d = ((t - T0)/P) wrapped to (-0.5, 0.5]. An epoch is in window if |d| <= half-width or
|wrap(d - secondary)| <= half-width. w = total window fraction of the orbit. HJD vs BJD (< 0.001 d)
is ignored; it is below 0.0003 of every orbit.

## Data (release day)

- Match by DR3 source_id if DR4 keeps it, else the nearest gaiadr4.dr3_neighbourhood match (report it).
- DR4 G-band epoch photometry through DataLink (dr4_datalink.py; header recorded first, as the
  DR4 checklist says). Times converted to BTJD as in findings/2026-11-28-dr4-time-origins.md
  (TCB-TDB 19.8 s ignored). Keep only epochs with BTJD > 901.5 and a finite G.
- Drop epochs rejected by photometry processing. KEEP epochs rejected only by variability
  processing (an eclipse can be rejected as an outlier); a sensitivity grade without them is
  reported, not binding. If DR4 names these flags differently, map them by their documented meaning
  and state the mapping.

## Rule (per star)

- m0 = median G of the kept epochs OUTSIDE the windows; s = 1.4826 x MAD of the same; faint threshold
  T = max(3 s, 0.04 mag). An epoch is faint if G - m0 >= T.
- n = faint epochs, k = faint epochs in window, p = P(K >= k | n, w) (binomial).
- Transits: in-window faint epochs closer than 1 d count as one Gaia transit (the two fields of view
  see a star 106.5 min apart).
- **CONFIRMED**: p < 1e-3, k >= 2 and the in-window faint epochs come from >= 2 transits.
- **FAIL**: (i) n >= 5 and k/n <= 2w; or (ii) for A1-A4, O1, O2 only: >= 3 kept epochs in the primary
  core |d| <= 0.01 whose median G - m0 is below 0.02 mag (an eclipse of >= 0.04 mag must show there).
  Not applied to O3-O5, whose Gaia/NEOWISE-only ephemerides are too uncertain for a core.
- Both CONFIRMED and FAIL conditions true: **INCONCLUSIVE** (conflict, reported as such).
- Anything else: **INCONCLUSIVE**. No kept epochs: NO_DATA.

## Pooled test of the four claimed stars (binding)

K = sum of k over A1-A4, N = sum of n; null = Poisson-binomial with each faint epoch's own w.
**CONFIRMED_POOLED** if P(K' >= K) < 1e-4 and K >= 3. **FAIL_POOLED** if N >= 10 and K <= 2 x the
null expectation (sum n_i w_i). Otherwise INCONCLUSIVE.

## Predictions (made before any DR4 data)

- PA (80%): none of A1-A4 is FAIL.
- PB (55%): the pooled test of A1-A4 is CONFIRMED_POOLED. (Gaia sees each star ~30-40 times after
  May 2017; with eclipses lasting 3-6% of an orbit only ~1-3 epochs per star should land in eclipse,
  so per-star CONFIRMED needs luck.)
- PC (60%): at least one of A1-A4 is individually CONFIRMED.
- PD (80%): neither O4 nor O5 is CONFIRMED, as NEOWISE's FAIL implies.
- PE (35%): O3 is CONFIRMED.
- PF (40%): at least one of O1, O2 is CONFIRMED.

## What each outcome does

- A claimed star that FAILs: claim suspended at once, the published article and the repository table
  are updated to say so, and the reason (timing or depth) is investigated in the open.
- FAIL_POOLED: all four non-TESS claims are suspended pending TESS.
- An open star that is CONFIRMED: fresh 10-catalogue cone + Eclipses by Appointment + arXiv check on
  the day, then claimed with the DR4 result as the confirming evidence.
- O4 or O5 CONFIRMED: we report that the NEOWISE time-split withdrawal was wrong for that star.
- Every verdict is published, including NO_DATA and INCONCLUSIVE.

## Order and code

Graded in DR4 step 0, together with the two earlier DR4 pre-registrations, before any other DR4 look at
these stars. Grader: dr4_oos_grade.py 0.1.0 (standard library; unit tests in test_dr4_oos_grade.py).
If the code and this text disagree, this text binds and the difference is reported.
