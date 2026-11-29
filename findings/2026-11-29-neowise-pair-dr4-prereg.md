# Pre-registration: Gaia DR4 tests of the NEOWISE eclipse ephemerides of TYC 1316-1554-1 and TYC 3384-347-1 (2026-11-29)

MV2, Munim, Inc. Written 2026-11-29 ~05:55 UTC, three days before Gaia DR4 (2 December 2026, 12:00 CET), when no
DR4 data exist publicly. Made with AI agents working in MV2's name; not checked by a human expert. CC BY 4.0.

## Why
Both stars are Gaia DR3 single-lined binaries (SB1) that our blind search flagged for dips at Gaia's
conjunction. In NEOWISE W1 (2014-2024) each shows a primary and a secondary eclipse track, and the hand fits
give periods that differ from Gaia DR3's (findings/2026-11-29-sb1-flags-neowise-graded.md):

| star | Gaia DR3 | DR3 SB1 P (d) | DR3 sigma (d) | NEOWISE P (d) | NEOWISE - DR3 |
|---|---|---|---|---|---|
| TYC 1316-1554-1 | 3350075697770930304 | 1.62628433 | 0.0000141 | 1.6261734 | -0.000111 (7.8 sigma) |
| TYC 3384-347-1 | 968093290740779008 | 4.00116087 | 0.000204 | 4.000757 | -0.000404 (2.0 sigma) |

Gaia DR4 (66 months of data instead of 34) gives new orbits, a new eclipsing-binary search and epoch
photometry. These tests are frozen now, before any of it can be seen. They are graded on release day in step 0
of runbook/dr4-checklist.md. The TESS/ASAS-SN tests (findings/2026-11-29-neowise-pair-prereg.md) are separate.

## Test D1: whose period does DR4's orbit agree with? (binding)
Look up both source ids in gaiadr4 nss_two_body_orbit (any spectroscopic or combined solution; if several,
the one with the smallest period error). Let P4 +- s4 be its period.
- NEOWISE FAVOURED: |P4 - P_NEOWISE| < |P4 - P_DR3| and |P4 - P_NEOWISE| <= 3 s4.
- DR3 FAVOURED: |P4 - P_DR3| < |P4 - P_NEOWISE| and |P4 - P_DR3| <= 3 s4.
- NEITHER: anything else (including no DR4 orbit, which is reported as ABSENT).
Prediction: NEOWISE FAVOURED for TYC 1316-1554-1. For TYC 3384-347-1 the two periods are only 2 DR3 sigma
apart, so DR4 may not separate them; NEITHER there is not counted against the ephemeris.
A DR3 FAVOURED result for TYC 1316-1554-1 would mean the NEOWISE period is wrong; we would say so.

## Test D2: does Gaia DR4's own eclipse search find them? (binding)
Look up both ids in gaiadr4 vari_eclipsing_binary (and the DR4 variability classification table if separate).
- PASS: listed, with a period within 0.001 relative of P_NEOWISE, 2 P_NEOWISE or P_NEOWISE / 2.
- OTHER_PERIOD: listed with another period. ABSENT: not listed.
Prediction: PASS for both (Gaia's G dips reach 0.10 and 0.22 mag; DR4 has about twice as many epochs).

## Test D3: Gaia DR4 photometry after DR3 ends, at the NEOWISE times (binding)
Data: DR4 epoch photometry (G band, DataLink, rejected/flagged epochs removed as DR4 documents), keeping only
epochs after DR3's last day (BTJD > 901.5, i.e. after 28 May 2017), so no epoch that produced the DR3 flag is
used. Times converted to BTJD as in findings/2026-11-28-dr4-time-origins.md (TCB-TDB 19.8 s ignored).
Statistic, windows and verdicts exactly as the ZTF/ASAS-SN rule in findings/2026-11-29-neowise-pair-prereg.md
(T = max(3 s, 0.04 mag); union windows w = 0.14 and 0.24 around phase 0 and the secondary phase; CONFIRMED needs
P(K >= k | n, w) < 1e-3 and in-window faint epochs on >= 3 different days; FAIL if n >= 5 and k/n <= 2w, or
>= 10 epochs in the primary core with median < 0.02 mag fainter than m0), applied to the frozen ephemerides:
TYC 3384-347-1 P 4.000757, T0 BTJD 389.4197, secondary 0.5007; TYC 1316-1554-1 P 1.6261734, T0 BTJD 387.9711,
secondary 0.488. Reported only: the same with all DR4 epochs, and with Gaia DR3's own ephemerides.

## Overall
If D3 is CONFIRMED and D1 is not DR3 FAVOURED, the star is an eclipsing binary confirmed by Gaia and NEOWISE
(different instruments, independent epochs), subject to the fresh catalogue check on the day. A star confirmed
by TESS first (job neowise-pair-tess-v1) is still graded here, and every verdict is published either way.
