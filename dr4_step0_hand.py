# dr4_step0_hand.py - release-day hand grade of tests D1-D3 (TYC 3384-347-1, TYC 1316-1554-1) (MV2, Munim, Inc.)
# SPDX-License-Identifier: Apache-2.0
# gaia-orbit-transits. Made with AI agents working in MV2's name; not checked by a human expert.
# Standard library only.
"""Gaia DR4 came out on 2 Dec 2026 at 11:00 UTC. The step-0 job (dr4-step0-v1) was still waiting in the
shared compute queue, so the inputs of the two pair stars were read by hand on 2 Dec ~12:00-12:40 UTC:

- gaiadr4.nss_two_body_orbit and gaiadr4.vari_eclipsing_binary rows from the ARI Heidelberg Gaia TAP
  service (https://gaia.ari.uni-heidelberg.de/tap; ESA's TAP and AIP's were overloaded at the time);
- G-band epoch photometry from ESA's DataLink service
  (https://gea.esac.esa.int/data-server/data?RETRIEVAL_TYPE=EPOCH_PHOTOMETRY&ID=<id>&FORMAT=CSV
  &RELEASE=Gaia%20DR4&DATA_STRUCTURE=DATAMODEL_STANDARD), which returned the Gaia data model
  (g_obs_time, g_mag, g_n_obs, g_flux, ...).

The values below were copied from those replies through a web-reading tool, so a transcription error is
possible; the queued job downloads them directly and its grade replaces this one if they differ (with a
dated changelog line). The grade itself is the FROZEN code: dr4_step0.grade_pair_star 0.1.0, unchanged
(findings/2026-11-29-neowise-pair-dr4-prereg.md binds). DR4 source ids equal the DR3 ids for both stars
(the DR4 gaia_source rows sit at the DR3 positions, RA 96.98320 Dec +49.95867 and RA 88.14926 Dec
+17.68857); the prereg's D1 text looks the ids up directly.
"""
import argparse
import json
import os
import sys

import dr4_step0 as s0

VERSION = "0.1.0"

ORBITS = [  # gaiadr4.nss_two_body_orbit (one row each)
    {"source_id": "968093290740779008", "solution_type": "SB1", "period": "4.00073317291767",
     "period_error": "6.501241E-5", "eccentricity": "0.012049103711141968", "t_periastron": "1.9804576175691329",
     "semi_amplitude_primary": "73.17802445229886", "significance": "64.62153", "gof": "1.2773818"},
    {"source_id": "3350075697770930304", "solution_type": "SB1", "period": "1.6261918947114054",
     "period_error": "1.551713E-5", "eccentricity": "0.04772949792186225", "t_periastron": "-0.5484119184653218",
     "semi_amplitude_primary": "95.98352073621832", "significance": "42.52348", "gof": "8.242227"},
]
EBS = [  # gaiadr4.vari_eclipsing_binary (one row each; selected columns)
    {"source_id": "968093290740779008", "frequency": "0.24995312542241957", "frequency_error": "2.9654832E-6",
     "reference_time": "2767.0882233288967", "model_type": "TWOGAUSSIANS",
     "derived_primary_ecl_phase": "0.23795904", "derived_primary_ecl_depth": "0.31366763",
     "derived_secondary_ecl_phase": "0.73458844", "derived_secondary_ecl_depth": "0.17068624",
     "frequency_rv_consistency_flag": "1", "global_ranking": "0.61017144"},
    {"source_id": "3350075697770930304", "frequency": "0.6149412974444503", "frequency_error": "4.217311E-6",
     "reference_time": "2683.5865187958816", "model_type": "TWOGAUSSIANS_WITH_ELLIPSOIDAL_ON_ECLIPSE1",
     "derived_primary_ecl_phase": "0.75482047", "derived_primary_ecl_depth": "0.12930831",
     "derived_secondary_ecl_phase": "0.2630348", "derived_secondary_ecl_depth": "0.055215456",
     "frequency_rv_consistency_flag": "1", "global_ranking": "0.49505126"},
]

HEADER = "g_obs_time,g_mag,g_n_obs,g_flux\n"
EPOCHS = {
    "968093290740779008": HEADER + """1710.8219961922237,11.479182,9,454792.44
1710.8960125489036,11.478928,9,454898.97
1745.9587549566681,11.483322,9,453061.72
1886.7789927305814,11.484241,9,452678.62
1886.8530063758192,11.483413,9,453023.9
1911.8438332346684,11.708274,8,368278.78
1939.5101489527997,11.488471,9,450918.16
1939.5841630203897,11.490562,8,450050.5
2068.2659181672475,11.487688,8,451243.47
2096.584097625335,11.48549,9,452157.84
2262.1487686879955,11.487609,9,451276.34
2291.882967642088,11.590209,7,410584.28
2315.308082828713,11.484823,9,452435.62
2315.3820754099406,11.485155,9,452297.28
2444.315650717251,11.485089,9,452324.88
2444.389656960147,11.48619,9,451866.47
2476.300966736178,11.488551,9,450885.0
2496.376164497607,11.489164,9,450630.3
2496.5523359941717,11.488321,9,450980.2
2590.6561610389163,11.480755,9,454134.1
2590.7301513049847,11.485061,9,452336.78
2599.0411519793156,11.480587,9,454204.28
2599.217308686593,11.486336,8,451805.94
2637.928847647468,11.528723,9,434507.28
2638.0028461992715,11.656247,9,386355.78
2672.981393376791,11.480481,9,454248.53
2673.1575571372873,11.478113,9,455240.38
2689.9124229125055,11.478279,9,455171.03
2689.9864250150245,11.620132,9,399423.12
2690.1625894532226,11.482132,9,453558.4
2690.236594935213,11.481133,9,453975.72
2774.2599908206157,11.4850025,9,452360.72
2774.5101700422765,11.487577,9,451289.53
2774.7603574914315,11.486088,9,451909.16
2820.422608359222,11.482434,9,453432.38
2820.49660413615,11.48399,9,452783.22
2855.898589785094,11.485673,9,452081.56
2855.972596296745,11.536359,9,431461.8
2870.653309520511,11.487131,9,451474.8
2870.727274644848,11.488981,8,450706.16
2963.753301249127,11.482735,9,453306.97
2963.8273117651106,11.48068,9,454165.16
3013.800089831016,11.4856,9,452111.7
3143.553222029374,11.485642,9,452094.2
3143.729354907422,11.485415,8,452188.97
3143.803398941293,11.48604,9,451928.66
3161.736578397645,11.481798,8,453698.06
3161.810610216883,11.480901,9,454073.28
3196.4718771351854,11.484684,9,452493.53
3235.9390457687814,11.486494,9,451739.9
3236.013057415159,11.481975,9,453624.25
3236.1892280355864,11.609334,9,403415.28
3236.2632390773165,11.487492,9,451325.12
3243.517584717211,11.47902,9,454860.4
3243.6937414195227,11.485331,8,452224.34
3243.76778157829,11.482692,9,453324.7
3338.045985277889,11.492981,8,449049.03
3338.1200156895816,11.642632,9,391231.03
3358.5433311612815,11.487944,9,451137.28
3358.6173362634363,11.488856,9,450758.12
3389.773828037187,11.482231,9,453516.97
3389.847818141276,11.484816,9,452438.66
3524.2793860233082,11.502028,9,445322.66
3545.8104527276273,11.484205,9,452693.12
3577.046270387838,11.4804325,9,454269.03
3577.1202767005207,11.483724,9,452893.97
""",
    "3350075697770930304": HEADER + """1715.668891747644,10.611459,9,1011352.3
1715.8450593407915,10.586132,9,1035221.9
1715.845059340784,10.584067,9,1037191.56
1749.806852730083,10.630615,8,993665.3
1880.5095469356238,10.583472,9,1037760.25
1907.4975526240653,10.696218,9,935403.3
1907.5715541779718,10.598929,9,1023091.06
1907.571554177973,10.598541,9,1023457.1
1931.4913535265853,10.586034,9,1035314.8
1931.5653278520767,10.588264,8,1033189.94
2073.3630850184913,10.702209,8,930255.44
2103.3525604221695,10.592239,9,1029414.2
2124.60503049812,10.634724,8,989911.7
2255.8068435637897,10.590644,9,1030928.8
2255.8808430506483,10.586389,9,1034976.56
2287.535492020438,10.585982,9,1035364.5
2287.6094922721436,10.586936,9,1034455.0
2306.0365930507805,10.602643,9,1019597.4
2306.110596636157,10.594029,9,1027719.0
2449.0885597278625,10.597738,9,1024214.44
2449.1625725698395,10.593485,9,1028234.5
2484.070614485117,10.589114,9,1032381.8
2497.900906291207,10.59698,9,1024929.94
2498.0770742745513,10.58197,9,1039197.7
2498.1510865266573,10.578709,9,1042323.56
2631.4117139127356,10.587185,9,1034217.6
2668.70595702269,10.594853,9,1026938.9
2668.8821221038975,10.578496,8,1042527.6
2668.956100682121,10.576581,9,1044368.2
2678.8863426269286,10.585692,8,1035640.8
2678.960344000511,10.586408,8,1034958.6
2679.136469631539,10.624238,9,999518.3
2679.210471117724,10.592973,9,1028719.4
2775.7100723220447,10.588526,9,1032941.4
2775.784084669012,10.5931425,9,1028558.44
2788.216431895839,10.586443,9,1034924.9
2788.2904658918837,10.581103,8,1040027.7
2824.9456574231813,10.578081,9,1042926.6
2825.0196712898146,10.575344,9,1045558.75
2958.229394007223,10.579403,9,1041657.6
2958.30339451731,10.574714,9,1046166.06
3006.959189701444,10.584988,9,1036313.06
3007.033165358447,10.574949,8,1045939.25
3149.254652057623,10.574845,8,1046039.06
3149.3286932958667,10.571128,9,1049626.8
3169.2582498531165,10.577386,9,1043594.7
3169.3322631270303,10.581372,9,1039770.0
3200.745415639065,10.568467,9,1052202.1
3331.8484145975403,10.570658,9,1050081.2
3354.0213815879865,10.610615,9,1012138.75
3382.5064151991787,10.598382,9,1023607.3
3382.580412005034,10.581235,9,1039900.9
3517.7924479645267,10.559471,9,1060956.5
3517.9686209659694,10.5571375,9,1063239.8
3569.804191922477,10.561973,9,1058515.2
3569.878206546219,10.563328,9,1057194.4
""",
}


def eb_timing(eb, star):
    """Reported only (not a frozen test): where Gaia DR4's own eclipse model puts the primary and secondary
    eclipse, as phases of the frozen NEOWISE and DR3 ephemerides. Assumes reference_time is in Gaia time
    (BJD TCB - 2455197.5), as in DR3's vari_eclipsing_binary."""
    f = float(eb["frequency"])
    p = 1.0 / f
    t_ref = float(eb["reference_time"])
    out = {"period": p}
    for lab in ("primary", "secondary"):
        btjd = t_ref + float(eb["derived_%s_ecl_phase" % lab]) * p - s0.GAIA_TIME_MINUS_BTJD
        out[lab] = {"btjd": btjd,
                    "phase_neowise": s0.phase(btjd, star["T0"], star["P"]),
                    "phase_dr3": s0.phase(btjd, star["gaia_T0"], star["gaia_P"])}
    return out


def grade():
    doc = {"version": VERSION, "grader": "dr4_step0.grade_pair_star %s (frozen)" % s0.VERSION,
           "rules": "findings/2026-11-29-neowise-pair-dr4-prereg.md", "pair": [], "reported_eb_timing": {}}
    for name, star in s0.STARS.items():
        sid = star["source_id"]
        mode, cols, rows = s0.parse_epochs(EPOCHS[sid])
        orb = [r for r in ORBITS if r["source_id"] == sid]
        ebs = [r for r in EBS if r["source_id"] == sid]
        res = s0.grade_pair_star(name, star, sid, orb, ebs, rows)
        res["epoch_mode"] = mode
        p4, s4 = res["D1"]["P4"], res["D1"]["s4"]
        res["D1"]["sigmas_from_neowise"] = abs(p4 - star["P"]) / s4
        res["D1"]["sigmas_from_dr3"] = abs(p4 - star["gaia_P"]) / s4
        res["D1"]["dr3_sigmas_dr4_minus_dr3"] = (p4 - star["gaia_P"]) / star["gaia_P_err"]
        res["D2"]["ppm_from_neowise"] = 1e6 * (res["D2"]["period"] / star["P"] - 1.0)
        doc["pair"].append(res)
        doc["reported_eb_timing"][name] = eb_timing(ebs[0], star)
    return doc


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default=".")
    a = ap.parse_args(argv)
    os.makedirs(a.out_dir, exist_ok=True)
    doc = grade()
    with open(os.path.join(a.out_dir, "step0_pair_graded.json"), "w") as fh:
        json.dump(doc, fh, indent=1, default=str)
    for r in doc["pair"]:
        print(r["name"], r["D1"]["verdict"], r["D2"]["verdict"], r["D3"]["verdict"], r["overall"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
