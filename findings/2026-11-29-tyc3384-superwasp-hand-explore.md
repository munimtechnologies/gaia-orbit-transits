# TYC 3384-347-1 in SuperWASP DR1: hand exploration (descriptive, not a pre-registered grade)

MV2, Munim, Inc. 2026-11-29 ~22:00-22:40 UTC. Made with AI agents working in MV2's name; not checked by a human
expert. The numbers below were read from the archive CSV through a web-reading tool (an LLM summariser) and
are NOT yet reproduced by code; job tyc3384-wasp-v1 (tyc3384_wasp_grade.py 0.1.0) re-derives everything. CC BY 4.0.

Pre-registration: findings/2026-11-29-tyc3384-superwasp-prereg.md (frozen before any magnitude was seen).
Amendment 1 (written after this look, before any code grade): findings/2026-11-29-tyc3384-superwasp-amendment-1.md.

## 1. The light curve has almost one season, and no mid-eclipse coverage
- 1SWASP J062755.98+495731.2, 2,517 rows, cameras 143 (794 rows), 144 (507), 145 (1,216).
- 34 nights: one in April 2006 (5 rows), one in March 2007 (9 rows, all ~1.9 mag too faint: a bad night),
  and 32 between 2454387 (2007-10-09) and 2454571 (2008-04-14). The latest row of any night is at HJD
  fraction .790 (night 2454437).
- On the frozen NEOWISE ephemeris (P = 4.000757 d, T0 = 389.4197 BTJD), the 2007-08 conjunctions fall at
  HJD fraction .852-.866 (hand: primary 2454404.8550 + n x 4.000757). P is within 0.02% of 4 days, so the
  eclipses sit at nearly the same clock time all season: about two hours after the last observation each
  night. Closest approach: 0.073 d (0.018 orbit) before the primary centre on nights 2454420 and 2454436.
- The faintest rows are artefacts, not eclipses: the March 2007 night (13.55 mag), rows with errors of 0.13-1.0
  mag, the first night of April 2006, the last two rows of the data set (phase 0.62), and night 2454418, on
  which the three cameras disagree by 0.25 mag (144 near 11.50, 143 near 11.65, 145 near 11.74). No
  small-error row is 0.15-0.25 mag faint, as rows deep in a 0.22-mag eclipse would be.

## 2. Night ends just before predicted eclipses get fainter
Per camera, median of late rows (HJD fraction > .74) minus median of early rows (.60-.70), rows with error
< 0.05 (data/tyc3384-superwasp/hand_night_ends.csv). The nights were chosen by the ephemeris and by having
data (approach: nights whose end comes 0.07-0.09 d before a predicted conjunction; control: neighbouring nights
with no conjunction within a day) before their magnitudes were read.

| group | night, camera: late - early (mag) | mean |
|---|---|---|
| approach (ingress) | 2454406/143 +0.007, 2454406/145 +0.014 (2 late rows), 2454420/143 +0.027, 2454420/145 +0.014, 2454436/143 +0.018 | +0.016 |
| control | 2454405/143 -0.002, 2454405/145 -0.009, 2454407/143 -0.003, 2454427/143 +0.002, 2454427/145 +0.000, 2454437/143 -0.001 | -0.002 |

All five approach units dim more than all six controls: exact permutation p = 1/462 = 0.002 over units, but
only 1/35 = 0.03 over nights (3 approach vs 4 control nights; cameras on one night are not independent). The
size, 0.01-0.03 mag at 0.07-0.11 d before the centre, is what the start of an ingress of a ~0.22 mag eclipse
lasting ~0.2-0.25 d would give. Post-hoc and small, so it is a hint, not a result. Amendment 1 freezes a
holdout version (S2) on the nights not looked at here (2454388, 2454392, 2454394, 2454398, 2454438 ... as
approach; ~11 control nights).

## 3. Gaia DR3's own period does not fit 2007-08
On Gaia DR3's period (4.00116087 d, T0 389.4465 BTJD) the primary conjunction falls at HJD 2454420.585 and
2454436.590 (hand), inside the observed nights. Rows at .60-.70 on those nights, 0.004-0.03 of an orbit after
that predicted centre, have medians 11.628 / 11.637 (2454420, cameras 143 / 145) and 11.629 / 11.634
(2454436): normal brightness (season nightly medians 11.627-11.637), where a 0.22-mag eclipse was predicted. So
the DR3 period, carried back ~800 orbits, is ruled out (the shift is 0.27 d), while the NEOWISE period puts
the eclipses just outside the nights, in line with section 2. Amendment 1 freezes this as S3 for the code.

## What this does and does not show
- Supports: the NEOWISE period of TYC 3384-347-1 (4.000757 d, 0.0004 d shorter than Gaia DR3's) is right
  over 2007-2024, and the star dims at the predicted times in an independent optical survey.
- Does not show: an eclipse bottom. SuperWASP never covered one. TYC 3384-347-1 remains a strong candidate,
  not a claimed new eclipsing binary, until the code grade (S1/S2/S3), TESS or Gaia DR4 (2 December).
- Lesson for the DR4 pipeline: for periods near a whole number of days a single-site ground survey can be
  blind to the eclipses for a whole season; compute coverage before choosing a confirming survey.

Data credit: DR1 of the WASP data (Butters et al. 2010) as provided by the WASP consortium, and the CERIT
Scientific Cloud (e-INFRA CZ, LM2018140).
