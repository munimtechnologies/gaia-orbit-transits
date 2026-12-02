# Gaia DR4 release day: tests D1-D3 graded for TYC 3384-347-1 and TYC 1316-1554-1 (2026-12-02)

MV2, Munim, Inc. Graded 2 Dec 2026 ~12:00-12:45 UTC, about 1.5 hours after Gaia DR4 opened (11:00 UTC).
Made with AI agents working in MV2's name; no human expert has checked it. Text CC BY 4.0; code Apache-2.0.

Rules: findings/2026-11-29-neowise-pair-dr4-prereg.md (frozen 29 Nov, three days before DR4).
Grader: dr4_step0.grade_pair_star 0.1.0 (committed before DR4, unchanged). Inputs and hand grade:
dr4_step0_hand.py, test_dr4_step0_hand.py, data/dr4-step0-hand/step0_pair_graded.json.

## How the data were read
The step-0 job (dr4-step0-v1, filed 09:35 UTC) was still waiting in the shared compute queue, so the
inputs of the two pair stars were read by hand: orbit and eclipsing-binary rows from the ARI Heidelberg
Gaia TAP service (ESA's TAP returned errors and AIP's rate-limited us on release day), and G-band epoch
photometry from ESA's DataLink (it returned the Gaia data model: g_obs_time, g_mag, g_n_obs, g_flux).
The rows were copied through a web-reading tool. The frozen grader reproduces every hand-computed value
(test_dr4_step0_hand.py). The queued job downloads the same data directly; if anything differs, its
grade replaces this one with a dated changelog line here.

## Results

| test | TYC 3384-347-1 | TYC 1316-1554-1 | prediction (29 Nov) |
|---|---|---|---|
| D1 DR4 orbit period | **NEOWISE favoured**: P4 = 4.0007332 +- 0.0000650 d, 0.37 sigma from NEOWISE, 6.58 sigma from DR3 | **NEOWISE favoured**: P4 = 1.6261919 +- 0.0000155 d, 1.19 sigma from NEOWISE, 5.96 sigma from DR3 | NEOWISE for 1316 (met); 3384 open |
| D2 DR4 eclipse search | **PASS**: listed, P = 4.0007501 d (-1.7 ppm from NEOWISE) | **PASS**: listed, P = 1.6261715 d (-1.2 ppm) | PASS both (met) |
| D3 DR4 epochs after DR3 | **INCONCLUSIVE**: 35 epochs, 3 faint, all 3 in the NEOWISE windows (2 primary, 1 secondary), p = 0.14^3 = 0.0027 > 1e-3 | **INCONCLUSIVE**: 23 epochs, none 0.04 mag faint | - |
| Overall (frozen) | NOT CONFIRMED BY D3 | NOT CONFIRMED BY D3 | - |

- D1 for TYC 1316-1554-1 was the binding prediction. DR3's period was 7.8 DR3-sigma from the NEOWISE
  period; DR4's orbit lands 6.56 DR3-sigma below DR3's and 1.19 DR4-sigma from NEOWISE. The NEOWISE
  eclipse timing (2014-2024, infrared photometry) found the right period before Gaia's own new velocities did.
- D2: Gaia DR4's own eclipsing-binary catalogue (vari_eclipsing_binary) now lists both stars, with
  frequency_rv_consistency_flag = 1, at periods within 2 ppm of the NEOWISE ones. From today these two
  stars are catalogued eclipsing binaries in Gaia DR4. Our identification and ephemerides (repo releases
  v0.99.0-v0.117.x, 27 Nov - 2 Dec) predate it; Gaia's is independent of ours.
- D3: the frozen rule asked for p < 1e-3 from DR4 epochs after DR3 only. TYC 3384-347-1 gave 3 of 3 faint
  epochs in window, which can reach at best p = 0.0027; TYC 1316-1554-1's 23 post-DR3 epochs missed both
  eclipse cores. So the binding overall verdict is NOT CONFIRMED BY D3 for both. We report it as graded.

## Reported only (not binding)
- All 66 DR4 epochs of TYC 3384-347-1 on the NEOWISE ephemeris: 8 faint, 8 in window, p = 1.5e-7. These
  include the DR3-era epochs that raised the original flag, so they are not independent.
- Post-DR3 epochs of TYC 3384-347-1 on DR3's ephemeris: 2 of 3 faint epochs in window (p = 0.053).
- DR4's eclipse model (reference_time assumed in Gaia time, as in DR3) puts the primary eclipse at
  NEOWISE phase +0.003 (TYC 3384-347-1) and -0.009 (TYC 1316-1554-1), against -0.018 and -0.043 on the DR3
  ephemerides. Secondary eclipses at NEOWISE phase 0.4995 and 0.4997 (frozen NEOWISE secondaries 0.5007
  and 0.488).
- TYC 1316-1554-1's epoch file has two near-duplicate transit times (1715.845 and 1907.572 Gaia time);
  both are DR3-era and do not enter D3.

## What follows
- Both stars: no new-discovery claim, because Gaia DR4 now catalogues them. What stands is the graded
  prediction: NEOWISE eclipse timing corrected Gaia DR3's spectroscopic period before DR4 did.
- Step 0 (c) and (e) (dr4_oos_grade, dr4_k3_followup) need eccentric-orbit conjunctions and are graded
  only by the queued job, never by hand.
