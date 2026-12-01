# Pre-registration: Gaia DR4 out-of-sample test of the nine unlisted k >= 3 flags

MV2, Munim, Inc. Written 1 Dec 2026 ~23:00 UTC, about 12 hours before Gaia DR4 (2 Dec 2026, 12:00 CET),
when no DR4 data were public. Made with AI agents working in MV2's name; no human expert has checked
it. Text CC BY 4.0; code Apache-2.0.

## Why

The graded DR3 false-discovery test (findings/2026-12-01-dr3-fdr-shifts-graded.md) found 42 stars,
among the 1,123 that Gaia calls neither eclipsing nor pulsating, that are faint at a Gaia DR3
spectroscopic conjunction in three or more orbits (k >= 3), against 3.3 expected by chance (7.9%).
A catalogue check (data/dr3-fdr-shifts-v2/prior_listing_k3.csv) found 29 of them listed as eclipsing
with matching periods and 3 of MV2's own earlier finds. Ten have no eclipsing listing. As a group,
the 12 not yet shown to eclipse should hold about nine real eclipsing binaries, but no single star
was called a candidate.

Gaia DR4 publishes G-band epochs for the 32 months after DR3's data ended (28 May 2017, BTJD 901.5).
Nobody has seen them and no DR3 flag used them. This test asks, star by star, whether those new
epochs are again faint at the conjunctions. One of the ten, Gaia DR3 5893422117806670464 (O4), is
already graded by findings/2026-11-29-dr4-oos-eclipse-prereg.md and is left out here, so it is not
tested twice. The other nine are below.

## Frozen DR3 elements (gaiadr3.nss_two_body_orbit, all SB1; read 1 Dec 2026 from gaia.aip.de)

| id | Gaia DR3 | G | prior listing | P (d) | t_periastron (d from J2016.0) | e | omega (deg) |
|---|---|---|---|---|---|---|---|
| U1 | 2000830001125603968 | 9.94 | VSX Gaia VAR only | 3.3597641326623937 | 0.15189719629668968 | 0.02134 | 139.154 |
| U2 | 4318964656978448768 | 8.92 | VSX Gaia VAR 0.99786 d (= P/2) | 1.9958003486397644 | -0.9110619774831055 | 0.01004 | 97.956 |
| U3 | 5593964250420651904 | 12.30 | VSX Gaia VAR only | 5.2882604119456635 | -0.2119628566688445 | 0.23909 | 4.299 |
| U4 | 5788341516611358720 | 12.22 | VSX Gaia VAR; TESS 10K target table | 7.83598041295004 | -1.5661150588895916 | 0.11582 | 171.785 |
| V1 | 1981522645662869504 | 11.58 | ASAS-SN YSO | 4.617179402589245 | 1.8514123116430696 | 0.04750 | 202.740 |
| V2 | 3331368263337545984 | 11.90 | VSX YSO; ASAS-SN ROT: | 12.98573023956955 | 4.048937179873419 | 0.07937 | 18.546 |
| V3 | 3699571785236018944 | 12.37 | VSX ROT 5.9991 d | 9.555884016771172 | 0.20790441550167343 | 0.40440 | 242.986 |
| V4 | 4118543341091840512 | 12.36 | VSX ROT 17.161 d | 12.05108077296159 | 2.6757965557312295 | 0.04651 | 154.464 |
| V5 | 5742769435400278528 | 12.94 | VSX RS | 5.585824513909981 | 1.2623250267467758 | 0.17210 | 168.954 |

Full-precision e and omega and the errors are in dr4_k3_followup.py (STARS). Group U = generic Gaia
variable flag or nothing; group V = listed only as another variable type (young, spotted, RS CVn).

## Ephemeris

- Conjunctions: component 1 behind at nu + omega = 90 deg, in front at 270 deg (conj_map.py 0.2.0
  convention, copied into the grader). t0 = the "behind" conjunction; sec = phase of the other.
- **Binding:** if Gaia DR4 publishes a two-body orbit for the star (matched by DR3 source_id or the
  nearest gaiadr4.dr3_neighbourhood match), its elements give the conjunctions, with DR4's reference
  epoch (BTJD = 936.875 + t_periastron, or the row's ref_epoch) and DR4's circular-orbit convention
  (spectroscopic: maximum velocity; Eclipsing*: primary eclipse). A DR4 orbit is used because its
  radial velocities are independent of the photometry and its ephemeris is far more precise over
  2017-2020 than DR3's projected one. If its period differs from DR3's by more than 2%, the verdict is
  still binding but labelled dr4_period_changed.
- Otherwise the frozen DR3 elements above. A DR3-ephemeris grade of every star is also reported as a
  sensitivity check, not binding.
- A DR4 solution type starting with "Eclipsing" is reported but is not evidence in this test (it is
  fitted to the same epochs).
- Convention check (by hand, DR3 data only): for U1 the elements give the "behind" conjunction at
  BTJD 392.070 (phase 0.8686 after periastron) and the other at phase 0.4897 after it. U1's three
  faint DR3 epochs (Gaia time 1685.567, 1858.643, 2523.780; about 0.05, 0.07 and 0.11 mag below the median)
  fall at +0.010 from the second conjunction and +0.015 and -0.016 from the first, inside the 0.035
  window, as the DR3 rule found. So the copied formula and the DR3 flagging agree.

## Data (release day)

Same as the 29 Nov pre-registration: DR4 G-band epochs via DataLink, times to BTJD as in
findings/2026-11-28-dr4-time-origins.md, keep BTJD > 901.5 and finite G, drop photometry-rejected
epochs, KEEP variability-rejected epochs (sensitivity grade without them reported, not binding).
One CSV per star named <DR3 source_id>.csv with btjd, g, rejected_phot, rejected_var.

## Rule (per star; dr4_k3_followup.py 0.1.0)

- Window: |phase| <= 0.035 of either conjunction (the DR3 k rule's width); w = window fraction (0.14
  unless the two windows overlap).
- m0 = median G of kept epochs outside the window; s = 1.4826 x MAD; faint if G - m0 >= max(3 s, 0.04).
- n = faint epochs, k = faint epochs in window, p = binomial P(K >= k | n, w); in-window faint epochs
  within 1 d count as one Gaia transit.
- **CONFIRMED**: p < 1e-3, k >= 2 and >= 2 transits. Over nine stars this is a family-wise chance of
  at most about 1%.
- **FAIL**: n >= 5 and k/n <= 2w. Both true: INCONCLUSIVE. Neither: INCONCLUSIVE. No kept epochs:
  NO_DATA. (No eclipse-core depth test: the deeper conjunction is unknown for these stars.)
- **Shape label:** fit G = c0 + a cos(4 pi d) + b sin(4 pi d) to the out-of-window epochs (d = phase
  from t0; >= 8 epochs). If a > 0 and a >= max(3 s sqrt(2/n_out), 0.005 mag) the star dims smoothly
  at both conjunctions, as an ellipsoidal variable does. A CONFIRMED star is then labelled
  CONJUNCTION_DIMMING_ELLIPSOIDAL_POSSIBLE (TESS must decide), otherwise ECLIPSE_CANDIDATE.

## Pooled tests

K = sum k, N = sum n, null = Poisson-binomial with each faint epoch's own w. CONFIRMED_POOLED if
P(K' >= K) < 1e-4 and K >= 3; FAIL_POOLED if N >= 10 and K <= 2 x expectation; else INCONCLUSIVE.
**Binding over all nine**; reported separately for group U and group V.

## Predictions (made before any DR4 data)

- Q1 (60%): the pooled test over all nine is CONFIRMED_POOLED.
- Q2 (45%): at least one of U1-U4 is individually CONFIRMED.
- Q3 (65%): group V's pooled K/expectation ratio is lower than group U's (spotted and young stars
  are more often chance flags).
- Q4 (50%): U2 (VSX period = P/2, sine-like in IJspeert 2024) carries the ellipsoidal shape label.

## What each outcome does

- ECLIPSE_CANDIDATE: fresh 10-catalogue cone, Eclipses by Appointment, Banyal and arXiv check on the
  day; if still unlisted, MV2 names it a candidate eclipsing binary (DR4 out-of-sample + DR3 FDR as
  evidence) and the TESS frozen test follows. It is called a discovery only after TESS or a second
  instrument shows the eclipse shape.
- CONJUNCTION_DIMMING_ELLIPSOIDAL_POSSIBLE: reported as conjunction-locked dimming; no eclipse claim.
- FAIL: the star leaves the follow-up list; the DR3 flag is counted as a chance or non-eclipse flag.
- FAIL_POOLED: the "about nine real eclipsing binaries among twelve" estimate in the 1 Dec article is
  corrected with a dated changelog line.
- Every verdict is published, including NO_DATA and INCONCLUSIVE.

## Order

DR4 step 0 (e): graded together with the 27 and 29 Nov pre-registrations and the HD 125386 which-star
test, before any other DR4 look at these nine stars. If code and text disagree, this text binds and
the difference is reported.
