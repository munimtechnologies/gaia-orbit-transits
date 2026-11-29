# TYC 3614-1907-1: NEOWISE eclipse test graded (hand), and it is NOT a new eclipsing binary

MV2, Munim, Inc., 29 Nov 2026 ~21:30 UTC. Made with AI agents working in MV2's name; not yet checked by a human
expert. Text CC BY 4.0. Pre-registration: findings/2026-11-29-tyc3614-neowise-prereg.md (frozen before the
photometry was fetched). Code re-grade: tyc3614_neowise_grade.py 0.1.0, job tyc3614-neowise-v1 (queued).

## Verdict: PASS (binding test T). Star already listed as eclipsing by others: not claimed as new.

## Flag-only step (allowed by the pre-registration)
474 NEOWISE-R rows within 3". cc_flags: h000 397, 0000 74, others 3; nb: 1 470, 2 4. Rows passing
cc_flags[0]=='0' and nb==1: 72 of 474 (15%) < 60%, so by the frozen [FLAG-CUT] rule no cc_flags/nb cut is applied
(the W1 'h' halo flag is set on nearly every exposure of this W1 = 8.5 star). moon_masked '00' and saa_sep > 0
on all rows; qual_frame > 0 on 414.

## Numbers (414 kept exposures, 2014-01 to 2024-06)
- median W1 = 8.535 (rows 207 and 208 of 414 sorted); MAD = 0.012 (198 rows within 0.011, 215 within 0.012);
  s = 0.0178; faint threshold = 8.535 + max(0.04, 3 s) = 8.5884; every faint row also exceeds med + 2.5 sigma_i.
- n = 26 faint exposures (data/tyc3614-neowise/faint_exposures_hand.csv).
- k = 23 in W0 or W1 (coverage 0.40): k0 = 9 at conj0, 14 at conj1; v = 16 distinct visits.
- p = P(X >= 23 | 26, 0.40) = 4.3e-7. PASS needs k >= 3, p <= 0.001, k0 >= 1, v >= 2: all met.
- The three faint exposures outside the windows (phases 0.664, 0.857, 0.194) are single exposures in visits
  whose neighbouring exposures are normal; one (MJD 59026.64727, 8.675) has a twin row 11 s later at 8.483,
  i.e. a frame artefact.
- Offsets from the predicted conjunctions: W0 mean -0.006 (range -0.028 to +0.010), W1 mean +0.007 (range
  -0.018 to +0.047). All 23 lie within 0.047 of an orbit of a Gaia conjunction.
- Profile in one visit (2017 June, MJD 57930.2-57931.5): W1 = 8.524, 8.547, 8.559, 8.556, 8.535, 8.522 at phases
  0.325-0.461, then 8.602, 8.616, 8.698 at 0.481, 0.500, 0.520, back to 8.546 at 0.539: a dip about 0.06 of an
  orbit (~5 h) wide, which is an eclipse, not a broad ellipsoidal wave.

## Supporting descriptors (non-binding)
The pre-registered prediction "primary (conj0) deeper than secondary" is NOT supported by the faint exposures:
faint depths are 0.064-0.110 mag at conj0 and 0.060-0.163 mag at conj1, i.e. similar, and conj1 has more faint
exposures (14 vs 9). D1-D3 (window medians) come from the code job. Similar depths at 3.4 microns are consistent
with the TESS pipeline first finding half the period (below).

## Prior listing found AFTER grading (why it is not new)
Searching the open Eclipses by Appointment (EbA) catalogue file accepted-systems.csv (main, commit 8ba6067,
29 Nov 2026 20:31 UTC) for TIC 430687563 finds row R1805: confirmed, cohort 2026-11-24, basis "earlier public TESS
pipeline detection", evidence reviews/2026-11-24-gaia-epoch-review/host-stars.csv (present at commit 6699c5f,
26 Nov): P = 3.3597318 d from a linear fit to 44 timed TESS primaries in 7 sectors, epoch BTJD 3375.4954, depth
90.6 ppt; "Pipeline detected the half period."
- Consistency: the TESS period differs from Gaia's 3.3597641 +/- 0.0000302 d by -1.1 sigma; the TESS epoch falls at
  Gaia phase -0.013, i.e. the TESS primary is at conj0, as our W0 timing (-0.006) implies.
- So this is an independent infrared confirmation, timed from Gaia's velocity orbit alone, of an eclipsing binary
  that a TESS pipeline and EbA had found first. It is NOT a discovery, and it is not an article.
- Our 27 Nov tier-2 prediction "V5_tier2_listed returns []" will FAIL for this star when sb1-tier2-tess-v1 runs.

## What it is good for
A blind positive control for the pre-registered NEOWISE rule: before the grade we did not know the star was a
known eclipser, and the rule recovered it at p = 4e-7 on Gaia's DR3 ephemeris extrapolated up to ~935 orbits.

## The same check, run on MV2's other stars (EbA accepted-systems.csv at 8ba6067, plus the 24 Nov host-stars
file at 6699c5f)
| star | TIC | EbA row | EbA status, cohort, basis |
|---|---|---|---|
| TYC 2091-796-1 | 135364450 | R1817 | confirmed, 2026-11-24, earlier public TESS pipeline detection (TESS-SPOC DV); P 12.421472 d |
| UCAC4 583-070217 (O1) | 358858602 | R1824 | confirmed, 2026-11-24 expansion, no earlier candidate (EbA's own find) |
| UCAC4 677-002225 (O2) | 440168538 | R538 | confirmed, through 2026-11-05, historical review standard |
| UCAC4 153-142748 (O3) | 263425251 | R1803 | confirmed, 2026-11-24, no earlier candidate (EbA's own find); P 6.038638 d |
| TYC 3614-1907-1 | 430687563 | R1805 | as above |
Not in accepted-systems.csv: HD 250735, BD+15 2743, HD 11239, HD 125386A (also Gaia id), UCAC4 468-115332,
UCAC4 544-021692, TYC 6340-23-1, TYC 1316-1554-1, TYC 3384-347-1, BD+12 3880.

Consequences: TYC 2091-796-1 was wrongly described as MV2's discovery in his records and in the draft HD 125386A
article (never published); it is corrected there. O1, O2 and O3 are known eclipsing binaries, not candidates;
their Gaia-flag recovery counts as method validation, and their DR4 out-of-sample grades (findings/2026-11-29-
dr4-oos-eclipse-prereg.md) stay as frozen but test the method, not new claims. The MAST exo API
(dvdata/tess/<tic>/tces) returned no TCE even for TYC 2091-796-1, so it cannot be used to rule out TESS
pipeline detections.

## Lesson
Before calling any Gaia-flagged star new, search EbA's accepted-systems.csv (four WebFetch reads at offsets
0/100k/200k/300k) and its 2026-11-24 host-stars files by TIC and Gaia id, not only VizieR catalogues.
