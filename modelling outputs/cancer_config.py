"""Cancer sites used by the simulator, in one place.

Each site lists its codes in the three data sources the pipeline reads:
  icd10     ICD-10 3-character codes, as used in the WHO Mortality Database extraction
  ci5       cancer_code in the CI5plus detailed database (CI5plus_Detailed/cancer_dict.csv)
  globocan  cancer_code in GLOBOCAN 2024 (IARC Global Cancer Observatory; dict_cancer.csv from IARC for colon,
            rectum and anus). Codes for the other cancers follow the GCO numbering and must be checked against
            the GCO site or IARC before first use.
  sexes     sexes at risk (prostate: men only)

A "group" is a set of sites reported together. The colorectal model runs on the group "colorectum" (colon, rectum,
anus: GLOBOCAN's "colorectum", C18-21) and reports any combination of its sites with the site shares in
site_shares_GLOBOCAN2024.json (see site_shares.py). Commission default: colon and rectum (C18-20).

WHO deaths coded C26.0 (intestinal tract, part unspecified) are added to the colorectal group, as in national
statistics (AIHW) and Islami et al. 2019, and are shared out over the selected sites with the same shares.
"""

SITES = {
    # colorectal sites (in use)
    "colon":    {"label": "Colon",    "icd10": ["C18"],        "ci5": [21],     "globocan": [8],  "sexes": ("Male", "Female")},
    "rectum":   {"label": "Rectum",   "icd10": ["C19", "C20"], "ci5": [22],     "globocan": [9],  "sexes": ("Male", "Female")},
    "anus":     {"label": "Anus",     "icd10": ["C21"],        "ci5": [23],     "globocan": [10], "sexes": ("Male", "Female")},
    # other cancers (prepared, not yet run; GLOBOCAN codes to verify before first use)
    "lung":     {"label": "Lung",     "icd10": ["C33", "C34"], "ci5": [45, 46], "globocan": [15], "sexes": ("Male", "Female")},
    "breast":   {"label": "Breast",   "icd10": ["C50"],        "ci5": [67],     "globocan": [20], "sexes": ("Female",)},
    "prostate": {"label": "Prostate", "icd10": ["C61"],        "ci5": [101],    "globocan": [27], "sexes": ("Male",)},
}

GROUPS = {
    # key: (sites, extra WHO cause codes, short label, file tag used in existing file names)
    # ci5_sites: sites used for registry incidence trends (colorectum: colon and rectum, C18-20, as in Sung et al. 2025)
    "colorectum": {"sites": ["colon", "rectum", "anus"], "who_extra": ["C260"], "label": "Colorectal cancer", "tag": "crc",
                   "ci5_sites": ["colon", "rectum"]},
    "lung":       {"sites": ["lung"],     "who_extra": [], "label": "Lung cancer",     "tag": "lung"},
    "breast":     {"sites": ["breast"],   "who_extra": [], "label": "Breast cancer",   "tag": "breast"},
    "prostate":   {"sites": ["prostate"], "who_extra": [], "label": "Prostate cancer", "tag": "prostate"},
}

DEFAULT_SELECTION = {"colorectum": ["colon", "rectum"]}   # Commission base year: C18-20


def group_codes(group, source):
    """all codes of a group for one source ('icd10', 'ci5' or 'globocan')"""
    out = []
    for s in GROUPS[group]["sites"]: out += SITES[s][source]
    return out


def who_causes(group):
    """(3-character ICD-10 codes, full 4-character extra codes) for the WHO Mortality Database filter"""
    return group_codes(group, "icd10"), GROUPS[group]["who_extra"]


def parse_sites(text, group="colorectum"):
    """'colon,rectum' -> ['colon', 'rectum']; empty -> the group's default selection"""
    if not text: return list(DEFAULT_SELECTION.get(group, GROUPS[group]["sites"]))
    sel = [t.strip().lower() for t in text.split(",") if t.strip()]
    bad = [s for s in sel if s not in GROUPS[group]["sites"]]
    if bad: raise ValueError(f"not in group {group}: {bad}")
    return [s for s in GROUPS[group]["sites"] if s in sel]


def current_group():
    """cancer group for this run: CANCER environment variable (default colorectum)"""
    import os
    g = os.environ.get("CANCER", "colorectum").lower()
    if g not in GROUPS: raise ValueError(f"unknown cancer group {g}; choose from {list(GROUPS)}")
    return g


def files(group):
    """file names of the intermediate files per cancer group; the colorectal names are the original ones"""
    if group == "colorectum":
        return {"who_deaths": "who_crc_deaths_by_age_C18-C21_C260.csv", "who_sex_age": "who_deaths_sex_age.csv",
                "who_profile": "who_age_profile.json", "ci5_input": "CI5plus_colorectum_C18-C20.csv",
                "ci5_by_age": "ci5_crc_by_age.csv", "ci5_coverage": "ci5_coverage.json", "ci5_country": "ci5_country.json",
                "globocan_master": "CRC_epi_master_GLOBOCAN2024.json"}
    t = GROUPS[group]["tag"]
    return {"who_deaths": f"who_{t}_deaths_by_age.csv", "who_sex_age": f"who_{t}_deaths_sex_age.csv",
            "who_profile": f"who_age_profile_{t}.json", "ci5_input": f"CI5plus_{t}.csv",
            "ci5_by_age": f"ci5_{t}_by_age.csv", "ci5_coverage": f"ci5_coverage_{t}.json", "ci5_country": f"ci5_country_{t}.json",
            "globocan_master": f"{t.upper()}_epi_master_GLOBOCAN2024.json"}


def ci5_input(group, c5dir):
    """CI5plus cases and person-years for the group's trend sites, summed over sites (columns id_code, sex, age, year,
    cases, py). Extracted once from CI5plus_Detailed/data.csv if the file does not exist yet."""
    import pandas as pd, pathlib
    c5dir = pathlib.Path(c5dir); f = c5dir / files(group)["ci5_input"]
    if not f.exists():
        codes = []
        for s in GROUPS[group].get("ci5_sites", GROUPS[group]["sites"]): codes += SITES[s]["ci5"]
        parts = [ch[ch.cancer_code.isin(codes)] for ch in pd.read_csv(c5dir / "CI5plus_Detailed" / "data.csv", chunksize=2_000_000)]
        d = pd.concat(parts).groupby(["id_code", "sex", "age", "year"], as_index=False)[["cases", "py"]].agg({"cases": "sum", "py": "first"})
        d.to_csv(f, index=False)
    return pd.read_csv(f)
