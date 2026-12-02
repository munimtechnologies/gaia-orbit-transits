# Which star makes the TESS dips of TYC 7628-1267-1? Pixel test graded: ON_TARGET, but only in 2024-25 (2026-12-02)

MV2, Munim, Inc. (mv2@munimtech.com). Made with AI agents working in his name; no human expert has checked this
yet. CC BY 4.0. Graded on 2026-12-02 ~07:10 UTC against `findings/2026-11-28-tier2-pixel-prereg.md` (written
28 Nov before the job ran). Job `tier2-pixvet-v2` (Blade, 1 Dec 19:39-19:58 UTC; unit tests passed). Code
pix_vet 0.1.0 and eba_scan 0.1.0 (`runbook/tier2-pixvet-v1/`). Results: `data/tier2-pixvet-v2/pix_vet.json`,
`data/tier2-pixvet-v2/eba_scan.json`.

## Predictions and outcomes

| ID | prediction | prob. | outcome |
|---|---|---|---|
| E0 | catalogue controls found, scan complete | 85% | **held** (Eclipses by Appointment at ca545df, 34,483 files; IJspeert 2024, 61,372 rows) |
| E1 | TYC 7628-1267-1 and its neighbour named nowhere there | 65% | **held** (also TIC 172260153, TIC 74104445) |
| Q1 | C1 injected on the neighbour = ON_NEIGHBOUR | 85% | **held** (dchi2 -836,742) |
| Q2 | C2 injected on the target = ON_TARGET | 85% | **held** (dchi2 +421,200) |
| Q3 | C3 known EB TIC 270648838 = ON_TARGET | 80% | **held** (4 sectors) |
| M | TYC 7628-1267-1 = ON_TARGET | 45% | **held** (dchi2 +41,797, z_target 122) |
| M' | = ON_NEIGHBOUR | 35% | failed |

## The per-sector picture (reported)

| sector | dates | events | refined shift (d) | aperture dip | target amplitude | dchi2 |
|---|---|---|---|---|---|---|
| 34 | Jan-Feb 2021 | 3 | -0.15 (edge) | 0.11% | 1.10 +- 0.67 | -7.9 |
| 61 | Jan-Feb 2023 | 3 | -0.15 (edge) | -0.02% | 1.74 +- 1.70 | +0.8 |
| 87 | Dec 2024-Jan 2025 | 4 | +0.01 | **4.19%** | **275.6 +- 1.5** | +34,690 |
| 88 | Jan-Feb 2025 | 4 | -0.01 | **4.42%** | **192.3 +- 1.4** | +7,115 |

Injected boxes (fake phase 0.23) were recovered in every sector, including 34 (4.2% target-injection dip) and 61
(2.6%), so the method could see the eclipse in those sectors. At the frozen ephemeris (T0 = 2590.83739 BTJD,
P = 7.248555 d) the dip is strong and centred on the target in the two recent sectors and absent within +-0.15 d
in the two earlier ones.

## What this means
The registered rule says "ON_TARGET with E1: reported as a new double-lined eclipsing binary". We do **not** apply
it yet. The star was withdrawn on 29 Nov after NEOWISE (2014-2024) showed no dip at the same ephemeris. The new
per-sector numbers explain that result in two possible ways. Either the ephemeris, measured mainly from sectors
87-88, is too imprecise to reach 2-4 years back (a 0.002-d period error moves the eclipse by 0.2-0.4 d), or the
eclipses were not there before 2024. These are different claims. The first would reverse the withdrawal. The
second would make this one of the few binaries seen to start eclipsing. A blind, ephemeris-free search of all
eight TESS sectors is pre-registered to decide between them (`findings/2026-12-02-tyc7628-sectors-prereg.md`,
job `tyc7628-sectors-v1`). Until it is graded, TYC 7628-1267-1 stays withdrawn.

Lesson: a pixel test that finds the source "on target" pooled over sectors can hide that the signal comes from
only some of them. Grade per sector as well as pooled.
