# Gaia DR4 step 0, graded: three pre-registered out-of-sample eclipse tests (2026-12-04)

MV2, Munim, Inc. (mv2@munimtech.com). Made with AI agents working in MV2's name; no human expert has checked it.
Text CC BY 4.0; code Apache-2.0.

## What ran

Job `dr4-step0-v1` ran on 4 Dec 2026 from 02:26 to 04:05 UTC in a sealed python:3.12 container (1 CPU) on MV2's
own machine. It ran the frozen code unchanged: `dr4_step0.py`, then `dr4_oos_grade.py` 0.1.0 and `dr4_k3_followup.py`
0.1.0, both downloaded from this repository's main branch at run time. Their SHA-256 hashes are in
`data/dr4-step0/job_stdout.txt`. Every unit test passed and every step exited 0. Gaia's DataLink server returned
HTTP 500 for the `DATAMODEL_STANDARD` epoch-photometry format, so the script used its frozen fallback,
`DATAMODEL_GAIA`, for all 22 stars. The outputs are unedited in `data/dr4-step0/`.

Three pre-registrations were graded. All three were frozen before Gaia DR4 opened on 2 Dec 2026. Each uses only
Gaia DR4 G-band epochs taken after Gaia DR3's data ended (BTJD > 901.5, i.e. after 28 May 2017), so no epoch behind
any of MV2's flags is reused.

## 1. Out-of-sample test of MV2's claimed and open eclipse flags (`findings/2026-11-29-dr4-oos-eclipse-prereg.md`)

| ID | Star | Faint epochs in window (k / n) | Separate transits | p (binomial) | Verdict |
|---|---|---|---|---|---|
| A1 | HD 125386A | 6 / 6 | 5 | 2.6e-7 | **CONFIRMED** |
| A2 | TYC 2091-796-1 | 0 / 0 | 0 | 1 | INCONCLUSIVE |
| A3 | UCAC4 468-115332 | 1 / 1 | 1 | 0.12 | INCONCLUSIVE |
| A4 | UCAC4 544-021692 | 4 / 4 | 2 | 2.1e-4 | **CONFIRMED** (independent in photometry only: ZTF overlaps) |
| O1 | UCAC4 583-070217 | 2 / 2 | 2 | 0.0036 | INCONCLUSIVE |
| O2 | UCAC4 677-002225 | 0 / 0 | 0 | 1 | INCONCLUSIVE |
| O3 | UCAC4 153-142748 | 0 / 2 | 0 | 1 | INCONCLUSIVE |
| O4 | UCAC4 174-122012 (withdrawn) | 2 / 2 | 2 | 0.026 | INCONCLUSIVE |
| O5 | UCAC4 162-129072 (withdrawn) | 0 / 2 | 0 | 1 | INCONCLUSIVE |

Pooled over the four claimed stars (binding): K = 11 of N = 11 faint epochs fall in eclipse windows, against 1.08
expected by chance. Poisson-binomial P = 6.5e-12, so the verdict is **CONFIRMED_POOLED**. No star met either FAIL
condition. The non-binding sensitivity run, which drops epochs rejected only by variability processing, gives the
same result.

Predictions (made 29 Nov): PA, none of A1-A4 FAIL (80%): **held**. PB, pooled CONFIRMED (55%): **held**. PC, at least
one of A1-A4 CONFIRMED (60%): **held** (two). PD, neither O4 nor O5 CONFIRMED (80%): **held**. PE, O3 CONFIRMED (35%):
**failed**. PF, O1 or O2 CONFIRMED (40%): **failed**. O1 came closest: two faint epochs, 450 days apart, both within
0.0005 in phase of the predicted primary eclipse, but p = 0.0036 is above the 1e-3 bar.

What follows, as promised: all four non-TESS claims stand, and HD 125386A and UCAC4 544-021692 now have out-of-sample
confirmation from a second instrument. No open star is promoted.

## 2. Follow-up of the nine k >= 3 conjunction-dimming stars (`findings/2026-12-01-dr4-k3-followup-prereg.md`)

| ID | Gaia DR3 | Ephemeris | k / n | Transits | p | Verdict | Label |
|---|---|---|---|---|---|---|---|
| U1 | 2000830001125603968 | DR3 | 5 / 5 | 4 | 5.4e-5 | **CONFIRMED** | CONJUNCTION_DIMMING_ELLIPSOIDAL_POSSIBLE |
| U2 | 4318964656978448768 | DR4 | 1 / 1 | 1 | 0.14 | INCONCLUSIVE | - |
| U3 | 5593964250420651904 | DR4 | 0 / 0 | 0 | 1 | INCONCLUSIVE | - |
| U4 | 5788341516611358720 | DR4 | 0 / 0 | 0 | 1 | INCONCLUSIVE | - |
| V1 | 1981522645662869504 | DR3 | 4 / 4 | 3 | 3.8e-4 | **CONFIRMED** | ECLIPSE_CANDIDATE |
| V2 | 3331368263337545984 | DR4 | 2 / 2 | 1 | 0.020 | INCONCLUSIVE | - |
| V3 | 3699571785236018944 | DR4, period changed | 1 / 1 | 1 | 0.14 | INCONCLUSIVE | - |
| V4 | 4118543341091840512 | DR3 | 0 / 0 | 0 | 1 | INCONCLUSIVE | - |
| V5 | 5742769435400278528 | DR3 | 0 / 0 | 0 | 1 | INCONCLUSIVE | - |

Pooled over all nine (binding): K = 13 of N = 13, against 1.82 expected; P = 7.9e-12, **CONFIRMED_POOLED**. Group U
alone: 6 of 6, against 0.84 expected (P = 7.5e-6). Group V alone: 7 of 7, against 0.98 expected (P = 1.1e-6).

Predictions (made 1 Dec): Q1, pooled CONFIRMED (60%): **held**. Q2, at least one of U1-U4 CONFIRMED (45%): **held**
(U1). Q3, group V's observed/expected ratio lower than group U's (65%): **failed**. Both are exactly 1/w = 7.14,
because every faint epoch in both groups fell in a window. Q4, U2 gets the ellipsoidal label (50%): **failed**. U2 has
a strong cos(4πφ) term (0.034 ± 0.005 mag), but the label is given only to CONFIRMED stars, and U2 is INCONCLUSIVE.

What follows, as promised:
- **U1** is reported as conjunction-locked dimming, with no eclipse claim, because its out-of-window epochs carry a
  significant ellipsoidal term (0.0058 ± 0.0008 mag). Non-binding note: its two deepest faint epochs (0.115 and 0.116
  mag, at phases -0.006 and -0.005) are about 20 times the ellipsoidal amplitude, which ellipsoidal variation alone
  cannot produce.
- **V1** has the ECLIPSE_CANDIDATE label, so it got the promised catalogue check on 4 Dec. VSX lists it as
  ASASSN-V J215733.02+532636.5, type YSO, with no period. It has no row in the TESS eclipsing-binary catalogue
  (Prša et al. 2022) or in the ASAS-SN g-band variables within 30 arcsec, and a web search finds nothing. However,
  Gaia DR4's own `vari_eclipsing_binary` table, published on 2 Dec, one day after this pre-registration, lists it
  as an eclipsing binary at P = 4.6177 d. Our period is 4.6172 d. So V1 is not unlisted, and MV2 does not claim it as
  a discovery. What MV2 can say is narrower: his DR3-based flag predicted it a day before Gaia's catalogue appeared,
  and Gaia's post-DR3 epochs confirm it.
- The pooled test passed, so the earlier estimate of "about nine real eclipsing binaries" among the k >= 3 flags
  stands.

## 3. The NEOWISE pair (`findings/2026-11-29-neowise-pair-dr4-prereg.md`)

| Test | TYC 3384-347-1 | TYC 1316-1554-1 |
|---|---|---|
| D1: which earlier period does the DR4 orbit match? | NEOWISE_FAVOURED: DR4 P = 4.000733 ± 0.000065 d, 0.4σ from NEOWISE (4.000757), 6.6σ from DR3 (4.001161) | NEOWISE_FAVOURED: DR4 P = 1.6261919 ± 0.0000155 d, 1.2σ from NEOWISE (1.6261734), 6.0σ from DR3 (1.6262843) |
| D2: Gaia DR4 eclipsing-binary table | PASS: P = 4.000750 d (2 ppm from NEOWISE) | PASS: P = 1.626171 d (1 ppm from NEOWISE) |
| D3: post-DR3 Gaia photometry at the NEOWISE ephemeris | INCONCLUSIVE: 3 of 3 faint epochs in window on 3 nights, p = 0.0027 (bar 1e-3) | INCONCLUSIVE: 0 faint of 23 epochs |
| Overall | not confirmed by D3 | not confirmed by D3 |

The prediction for TYC 1316-1554-1 (NEOWISE favoured on D1) held, and D2 PASS held for both stars. The job's machine
grade matches the hand grade from release day (`data/dr4-step0-hand/`). By the frozen overall rule, neither star counts
as a Gaia+NEOWISE-confirmed eclipsing binary, because D3 did not confirm either one. Both were already confirmed in
TESS before DR4. Non-binding, using all DR4 epochs: TYC 3384-347-1 8 of 8 (p = 1.5e-7); TYC 1316-1554-1 4 of 4
(p = 0.0033).

## Non-binding cross-check: Gaia DR4's own eclipsing-binary table

`data/dr4-step0/dr4_eb_catalogue_crosscheck.json`. Of the 20 stars MV2 flagged before DR4 and graded above, Gaia DR4's
`vari_eclipsing_binary` lists:
- 11 at our period or twice it, within 0.1%: A4, O1, O3, O4, U1-U4, V1 and the NEOWISE pair;
- 3 at a different period: A3 (3.399 d against our 5.358 d), O5 (28.97 d against 5.40 d) and V2 (11.89 d against 12.98 d);
- 6 not at all: A1, A2, O2 and V3-V5.

Two of these matter:
- **O4**, which MV2 withdrew after NEOWISE, is listed at exactly twice our period. The binding test was inconclusive
  (2 of 2 in window, p = 0.026), so the withdrawal is not formally reversed, but it now looks premature.
- **A3**, a claimed star, is listed at a period that is not a harmonic of ours (ratio 0.634). Our binding test of A3
  is inconclusive (one epoch). A3's period needs a fresh look before anything more is said about it.

## Caveats

- A1 has one faint epoch 1.98 mag below normal at BTJD 1565.497, 0.07 d after an ordinary 0.19 mag faint epoch. A
  drop that deep is more likely a photometry glitch, perhaps from the companion HD 125386 B, than an eclipse. It
  falls in the same transit as its neighbour, so dropping it leaves A1 at 5 of 5 and CONFIRMED.
- A4, A3 and O1 are independent of MV2's flags only in photometry, because the ZTF data behind their ephemerides
  overlap the DR4 epochs in time.
- Gaia samples each star only a few dozen times after May 2017, so most open stars had too few epochs in eclipse to
  decide. INCONCLUSIVE means "not enough data", not "no eclipse".

## Still running or queued

- `dr4-eclipsing-bd`: the search for brown dwarfs that eclipse their stars, weighed by Gaia DR4 alone. v1 was stopped
  by the host after 3.5 h with no output (exit 143). v2 re-runs the same frozen code (VERSION 0.1.1) from this repository.
- `toi-dr4-orbits-v1` and `dr4-transit-rv-v1` are still queued.
