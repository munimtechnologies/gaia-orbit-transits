# Pre-registration: do TYC 3384-347-1 and TYC 1316-1554-1 dim in ZTF at the eclipse times frozen from NEOWISE? (2026-11-29)

MV2, Munim, Inc. Written 2026-11-29 ~05:05 UTC, before any ZTF data for either star were fetched or looked at
in any run. Made with AI agents working in MV2's name; not yet checked by a human expert. Licence: CC BY 4.0.

## Why
Both stars were flagged by the pre-registered blind search of Gaia DR3 single-lined orbits and are listed as
variable nowhere except as Gaia DR3 'VAR' entries with spurious minute-scale periods. Their pre-registered
NEOWISE test (findings/2026-11-29-sb1-flags-neowise-prereg.md) did not pass (TYC 1316-1554-1 FAIL, TYC 3384-347-1
INCONCLUSIVE), because the rule allowed for one eclipse only and for Gaia's stated period error. After the fact,
both show a primary and a secondary eclipse track in NEOWISE W1 (findings/2026-11-29-sb1-flags-neowise-graded.md).
Those post-hoc ephemerides are frozen below and tested here on ZTF, a different instrument, wavelength and
pipeline that was never used for anything about these stars. Nothing is fitted to ZTF.

## Ephemerides (frozen; NEOWISE W1 only)
BTJD = BJD - 2457000. A ZTF time is converted as BTJD = hjd - 2457000 (hjd column; the HJD-BJD difference,
under 0.001 d, is ignored). Phase f = ((t - T0)/P) mod 1, wrapped to (-0.5, 0.5].

| star | TIC | Gaia DR3 | P (d) | T0 primary (BTJD) | secondary phase |
|---|---|---|---|---|---|
| TYC 3384-347-1 | 470962307 | 968093290740779008 | 4.000757 | 389.4197 | 0.5007 |
| TYC 1316-1554-1 | 247947719 | 3350075697770930304 | 1.6261734 | 387.9711 | 0.488 |

TYC 1316-1554-1: P, T0 and secondary phase exactly as written in the graded NEOWISE file.
TYC 3384-347-1: the graded file froze P = 4.000755 d (drift -0.000101 orbit per orbit on Gaia's period) and the
secondary at phase 0.501, but not T0. T0 is derived here, by hand and before any ZTF fetch, from the deepest
faint W1 exposure per visit listed in data/sb1-flags-neowise/faint_exposures_hand.csv: primary track
(cycle, Gaia offset) = (-24, 0.0005), (198, -0.0129), (381, -0.0553), (472, -0.0576), (563, -0.0687);
secondary track (-115, 0.4933), (-72, 0.5010), (108, 0.4875), (341, 0.4535), (432, 0.4665), (524, 0.4332),
(615, 0.4474), (706, 0.4129). With the common slope -0.000101, the intercepts are -0.0067 (primary) and
0.4940 (secondary), so T0 = 389.4465 - 0.0067 x 4.00116087 = 389.4197, P = 4.00116087 x (1 - 0.000101) =
4.000757, secondary 0.5007.

## Windows (frozen)
- TYC 3384-347-1: |f| <= 0.035 (primary) and |f - 0.5007| <= 0.035 (secondary). Half-duration of a central
  eclipse ~0.024 orbit plus ~0.011 for the ephemeris scatter (NEOWISE residuals ~0.01). Union w = 0.14.
- TYC 1316-1554-1: |f| <= 0.060 and |f - 0.488| <= 0.060. Half-duration 0.042-0.053 orbit plus ~0.01.
  Union w = 0.24.

## Data (frozen)
IRSA ZTF light-curve service (nph_light_curves), cone 2.2 arcsec (0.0006 deg) around the Gaia DR3 position,
bands g and r, all public data releases the service returns. Keep catflags = 0 only. Every band with at least
20 kept points is graded separately; a band with fewer is reported as unusable (saturation is expected:
G = 11.47 and 10.58). Points from different ZTF object ids (oid) in the same band are pooled only if their
medians differ by less than 0.05 mag; otherwise the oid with the most points is used.

## Statistic and verdict (frozen, per star and band)
m0 = median mag of kept points, s = 1.4826 x MAD. FAINT if mag - m0 >= T, T = max(3 s, 0.04 mag).
Expected depths if the ephemeris is real: TYC 3384-347-1 ~0.2 mag at both eclipses (Gaia G 0.22, W1 0.23-0.24);
TYC 1316-1554-1 ~0.05-0.12 mag primary, secondary shallower in the optical.
n = faint points, k = faint points inside the union window, nights = distinct nights among them.
- CONFIRMED: P(K >= k | n, w) < 1e-3 AND the k points come from >= 3 nights.
- FAIL: n >= 5 and k/n <= 2w; or >= 10 kept points lie within |f| <= 0.015 of the primary (TYC 3384-347-1)
  / |f| <= 0.02 (TYC 1316-1554-1) and their median is less than 0.02 mag fainter than m0 (eclipse covered
  and absent).
- INCONCLUSIVE: anything else.
A star is CONFIRMED overall if any usable band is CONFIRMED and no usable band FAILS; a split result is
reported as such and is not a confirmation. A CONFIRMED star becomes a new eclipsing-binary claim only after a
fresh catalogue check on the day (VizieR CfA ten-catalogue cone, SIMBAD, web, arXiv, Eclipses by Appointment).

## Reported, not binding
- k split by primary and secondary window; median mag of points within |f| <= 0.015 of each eclipse minus m0.
- Empirical fraction of all kept points inside the union window, used in place of w.
- Points with catflags != 0, phased the same way, as a hint only.

## Order of work
Graded by hand in run 20261129T044218Z from the ZTF CSV fetched through a web reader (phases by hand), then by
code in a compete job whose verdicts must agree with the hand grade before anything is claimed.

## ZTF outcome (29 Nov ~05:15 UTC): no usable band, test void
The IRSA ZTF service returns no g or r points at all for either star within 2.2 arcsec (both are brighter than
ZTF's saturation limit), and for TYC 3384-347-1 only 15 i-band points, 3 of them with catflags = 0. Under the rule
above no band has 20 kept points, so the ZTF test is void for both stars. Nothing was learned about the
eclipses; no magnitude was looked at beyond the row counts and flags.

## Amendment 1 (29 Nov ~05:25 UTC, before any TESS or ASAS-SN data of either star were fetched)
Because ZTF is void, the same frozen ephemerides and windows are tested on two other independent data sets in one
compete job (neowise-pair-tess-v1). Neither data set has been used for anything about these stars. A queued TESS
check of them was believed to exist; it does not (no earlier job lists them), so this is their first TESS test.

### A. TESS (binding)
Pipeline: vpt_followup 0.1.0 at commit 0d8d4c5 (unchanged; SPOC 120 s > TESS-SPOC > QLP light curves, 30-min bins,
box least squares with centres at P, 2P and P/2), with the controls BN Scl and HD 157949 exactly as in earlier jobs.
Sectors expected from TESScut: TYC 3384-347-1 in 20, 60, 73; TYC 1316-1554-1 in 44, 45, 71, 72. The input period
and reference time are the NEOWISE ephemerides above (Gaia-time reference = BTJD + 1802.5).
- T1: label SURVIVES, EB_LIKE or SURVIVES_OTHER_P with S/N >= 7, and |P_TESS / (f P) - 1| <= 0.001 for f = 1 or
  f = 1/2 (both stars show two eclipses of similar W1 depth, so the search may fold them together).
- T2: the TESS eclipse mid-time t0 falls within 0.03 of an orbit (circular distance on the NEOWISE period) of the
  predicted primary (phase 0) or secondary (0.5007 / 0.488). 0.03 is about 3x the NEOWISE timing residuals.
- CONFIRMED (TESS) = controls pass AND T1 AND T2. Otherwise T1_ONLY or NOT_CONFIRMED; no TESS data = UNTESTED.
- Reported only: which eclipse t0 matched, TESS depth, odd/even and secondary depths, and the offset of t0 from
  Gaia DR3's own conjunctions (T0 389.4465 / 387.9941 BTJD, P 4.00116087 / 1.62628433 d, conj 1 at 0.4797 / 0.4558).
TESS pixels are 21 arcsec; neighbours lie 29-49 arcsec away, so TESS alone cannot place the eclipses on the
target. Gaia (resolved) and NEOWISE (6 arcsec) dips are on the target, so a T2 pass ties all three together.

### B. ASAS-SN Sky Patrol v2 (binding as a second, separate verdict)
Light curves from the public Sky Patrol v2 service (pyasassn client), cone 10 arcsec, nearest catalogue source.
Keep quality 'G' (if the column exists), finite mag with mag_err < 0.1 and mag brighter than the limit. Each band
(V, g) separately; within a band, each camera's median is subtracted (cameras with < 20 points dropped); a band
needs 20 kept points. Statistic, windows and verdicts exactly as the ZTF rule above, with m0 = median of the
camera-normalised magnitudes. If a star meets both a CONFIRMED and a FAIL condition in one band, that band is
SPLIT (not a confirmation). If the service or client fails, ASAS-SN is UNTESTED and nothing else changes.

### Overall
A star is claimed as a new eclipsing binary only if TESS is CONFIRMED and no usable ASAS-SN band FAILS, followed
by the fresh catalogue check above. ASAS-SN CONFIRMED with TESS UNTESTED is reported as a strong candidate only.
Graded by code only (grader pair_grade.py 0.1.0 and asassn_grade.py 0.1.0, unit-tested in the same job).
