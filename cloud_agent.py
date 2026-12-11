import json, os
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import chi2_contingency, fisher_exact
import statsmodels.api as sm
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
BRIEF_OUTPUT_PATH = Path(
    os.getenv("BRIEF_OUTPUT_PATH", "./outputs/treatment_planning_brief.md")
).expanduser().resolve()

if not GEMINI_API_KEY:
    raise RuntimeError("GEMINI_API_KEY is required; set it in your .env before running the cloud agent.")

client = genai.Client(api_key=GEMINI_API_KEY)

COHORT_DF = pd.DataFrame()
VALID_BRACKETS = ["18-39", "40-59", "60+"]

def load_streamed_chunks(chunks_generator):
    global COHORT_DF
    frames = [pd.DataFrame(chunk) for chunk in chunks_generator]
    COHORT_DF = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
    return len(COHORT_DF)

def _filter_cohort(gender_filter: str = "all", min_age: int = 0, max_age: int = 120) -> pd.DataFrame:
    """Applies identical age and gender cohort filters across all statistical tools."""
    df = COHORT_DF[(COHORT_DF["age"] >= min_age) & (COHORT_DF["age"] <= max_age)].copy()
    if gender_filter.lower() != "all":
        df = df[df["gender"].str.lower() == gender_filter.lower()]
    return df

# --- Deterministic Statistical Tools with Unified Cohort Filtering ---

def get_descriptive_summary(gender_filter: str = "all", min_age: int = 0, max_age: int = 120) -> str:
    """Computes cohort counts and stratification by age_bracket ('18-39', '40-59', '60+') and gender."""
    print(f"  [AGENT TRACE] Calling get_descriptive_summary(gender={gender_filter}, age={min_age}-{max_age})")
    if min_age > max_age:
        return json.dumps({"status": "ERROR", "hint": f"min_age ({min_age}) > max_age ({max_age}). Swap them and retry."})

    df = _filter_cohort(gender_filter, min_age, max_age)
    if df.empty:
        return json.dumps({
            "status": "ERROR",
            "hint": "0 records matched. Broaden age range or set gender_filter='all' and retry."
        })

    strat = (
        df.groupby(["age_bracket", "gender"])
        .agg(
            total_patients=("anon_id", "count"),
            surgery_count=("has_surgery", "sum"),
            ivermectin_count=("ivermectin_exposed", "sum"),
            complication_rate=("complication", "mean"),
        )
        .round(3)
        .reset_index()
        .to_dict(orient="records")
    )
    return json.dumps({
        "status": "OK",
        "applied_filter": {"gender": gender_filter, "min_age": min_age, "max_age": max_age},
        "filtered_n": int(len(df)),
        "stratified_breakdown": strat,
    })

def run_subgroup_fisher_exact(
    age_bracket: str,
    gender_filter: str = "all",
    min_age: int = 0,
    max_age: int = 120,
    require_surgery: bool = False,
) -> str:
    """Conditional branch tool: Runs Fisher's Exact Test on a specific small or high-risk age_bracket within the filtered cohort."""
    print(f"  [AGENT TRACE] Branching -> run_subgroup_fisher_exact(bracket={age_bracket}, gender={gender_filter}, age={min_age}-{max_age}, surgery={require_surgery})")
    if age_bracket not in VALID_BRACKETS:
        return json.dumps({
            "status": "ERROR",
            "hint": f"Invalid age_bracket '{age_bracket}'. Must be one of {VALID_BRACKETS}. Retry with a valid bracket."
        })

    df = _filter_cohort(gender_filter, min_age, max_age)
    sub = df[df["age_bracket"] == age_bracket]
    if require_surgery:
        sub = sub[sub["has_surgery"] == 1]
    if len(sub) < 4:
        return json.dumps({"status": "ERROR", "hint": "Subgroup too small (<4 rows). Try require_surgery=False."})

    def _fisher_for(col_name: str):
        ct = pd.crosstab(sub[col_name], sub["complication"]).reindex(index=[0, 1], columns=[0, 1], fill_value=0)
        odds_ratio, p_val = fisher_exact(ct.values)
        # Exposure value 0 is the reference group; column 1 is complication.
        zero_events_in_reference = bool(np.isinf(odds_ratio) and ct.loc[0, 1] == 0)
        return {
            "exposure_variable": col_name,
            "outcome_variable": "complication",
            "fisher_odds_ratio": round(float(odds_ratio), 4),
            "fisher_p_value": round(float(p_val), 4),
            "zero_events_in_reference": zero_events_in_reference,
        }

    tests = [_fisher_for("ivermectin_exposed")]
    if not require_surgery:
        tests.append(_fisher_for("has_surgery"))

    return json.dumps({
        "status": "OK",
        "age_bracket": age_bracket,
        "applied_filter": {"gender": gender_filter, "min_age": min_age, "max_age": max_age},
        "analysis_scope": (
            "Full age bracket within the applied cohort; when gender_filter is 'all', results include all genders "
            "and are not limited to the individual gender stratum that triggered the threshold."
            if gender_filter.lower() == "all"
            else f"This age bracket within the requested gender cohort ({gender_filter}); no other genders are included."
        ),
        "require_surgery": require_surgery,
        "subgroup_n": int(len(sub)),
        "fisher_results": tests,
    })

def run_hypothesis_and_odds_tests(
    gender_filter: str = "all",
    min_age: int = 0,
    max_age: int = 120,
    include_regression: bool = True,
) -> str:
    """Runs Chi-Square, Odds Ratios (for BOTH surgery and ivermectin), and Logistic Regression on the filtered cohort."""
    print(f"  [AGENT TRACE] Calling run_hypothesis_and_odds_tests(gender={gender_filter}, age={min_age}-{max_age}, regression={include_regression})")
    df = _filter_cohort(gender_filter, min_age, max_age)
    if len(df) < 10:
        return json.dumps({"status": "ERROR", "hint": "Filtered cohort has <10 rows; broaden filters."})

    def _bivariate_stats(exposure_col: str):
        ct = pd.crosstab(df[exposure_col], df["complication"]).reindex(index=[0, 1], columns=[0, 1], fill_value=0)
        chi2, p_val, _, _ = chi2_contingency(ct)
        a = ct.loc[1, 1] + 0.5
        b = ct.loc[1, 0] + 0.5
        c = ct.loc[0, 1] + 0.5
        d = ct.loc[0, 0] + 0.5
        return {
            "exposure_variable": exposure_col,
            "outcome_variable": "complication",
            "chi2_statistic": round(float(chi2), 4),
            "chi2_p_value": round(float(p_val), 4),
            "unadjusted_odds_ratio": round(float((a * d) / (b * c)), 4),
        }

    result = {
        "status": "OK",
        "filtered_n": int(len(df)),
        "bivariate_tests": {
            "surgery_vs_complication": _bivariate_stats("has_surgery"),
            "ivermectin_vs_complication": _bivariate_stats("ivermectin_exposed"),
        },
    }

    if include_regression:
        df["is_female"] = (df["gender"].str.lower() == "female").astype(int)
        candidate_cols = ["age", "is_female", "has_surgery", "ivermectin_exposed"]
        # Drop zero-variance columns (e.g., is_female when gender_filter='female') to prevent singular matrix errors
        active_cols = [c for c in candidate_cols if df[c].nunique() > 1]
        X = sm.add_constant(df[active_cols])
        y = df["complication"]
        try:
            logit_res = sm.Logit(y, X).fit(disp=False)
            ci_bounds = np.exp(logit_res.conf_int())
            result["logistic_regression"] = {
                k: {
                    "coef": round(float(logit_res.params[k]), 4),
                    "adjusted_or": round(float(np.exp(logit_res.params[k])), 4),
                    "ci_lower": round(float(ci_bounds.loc[k, 0]), 4),
                    "ci_upper": round(float(ci_bounds.loc[k, 1]), 4),
                    "p_value": round(float(logit_res.pvalues[k]), 4),
                }
                for k in logit_res.params.index
            }
        except Exception as e:
            return json.dumps({
                "status": "ERROR",
                "hint": f"Logistic regression failed ({e}). Retry calling run_hypothesis_and_odds_tests with include_regression=False."
            })
    return json.dumps(result)

def run_treatment_pathway_clustering(
    n_clusters: int = 3,
    gender_filter: str = "all",
    min_age: int = 0,
    max_age: int = 120,
) -> str:
    """Clusters on baseline age, surgical history, and ivermectin exposure, then summarizes outcomes post hoc."""
    print(f"  [AGENT TRACE] Calling run_treatment_pathway_clustering(n_clusters={n_clusters}, gender={gender_filter}, age={min_age}-{max_age})")
    df = _filter_cohort(gender_filter, min_age, max_age)
    if n_clusters < 2 or n_clusters >= len(df):
        return json.dumps({"status": "ERROR", "hint": f"n_clusters must be between 2 and {len(df) - 1}. Retry with 3."})

    features = df[["age", "has_surgery", "ivermectin_exposed"]]
    scaled = StandardScaler().fit_transform(features)
    km = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
    df["cluster"] = km.fit_predict(scaled)

    clusters = (
        df.groupby("cluster")
        .agg(
            size=("anon_id", "count"),
            mean_age=("age", "mean"),
            surgery_pct=("has_surgery", "mean"),
            ivermectin_pct=("ivermectin_exposed", "mean"),
            complication_rate=("complication", "mean"),
        )
        .round(3)
        .reset_index()
        .to_dict(orient="records")
    )
    return json.dumps({
        "status": "OK",
        "filtered_n": int(len(df)),
        "clusters": clusters,
    })

def generate_brief(master_requirements: str) -> str:
    config = types.GenerateContentConfig(
        system_instruction=(
            "You are an autonomous Clinical Biostatistician Agent. Follow this decision policy strictly:\n"
            "1. ALWAYS call `get_descriptive_summary` first using the exact `gender_filter`, `min_age`, and `max_age` requested.\n"
            "2. CONSISTENT COHORT FILTERING: Pass those EXACT SAME `gender_filter`, `min_age`, and `max_age` arguments to EVERY "
            "subsequent tool (`run_subgroup_fisher_exact`, `run_hypothesis_and_odds_tests`, `run_treatment_pathway_clustering`) so all sections analyze the identical N.\n"
            "3. CONDITIONAL BRANCHING: Inspect `stratified_breakdown`. For EVERY age_bracket where `total_patients < 25` OR "
            "`complication_rate > 0.25`, call `run_subgroup_fisher_exact` for that bracket.\n"
            "4. FISHER TEST SCOPE: In Section 3, identify the gender stratum (if any) that triggered each test. Explicitly state whether Fisher's exact test covers the full age bracket in the applied cohort or only the individual gender stratum. The tool tests the full age bracket within `gender_filter`; when `gender_filter='all'`, that includes all genders, even if one gender stratum triggered the threshold.\n"
            "5. FISHER ZERO-EVENT NOTE: For any Fisher result with `zero_events_in_reference: true`, report `OR = ∞ (0 events in reference group)` and explain that this reflects a zero-event reference cell, not a precise or certain effect.\n"
            "6. EXPOSURE ATTRIBUTION: Never confuse `has_surgery` and `ivermectin_exposed` results—report each variable's exact test statistics separately as labeled in the JSON output.\n"
            "7. REGRESSION REPORTING: In Section 2, report each logistic-regression term's log-odds coefficient (`coef`), adjusted odds ratio (`adjusted_or`, labeled aOR), 95% confidence interval (`ci_lower` to `ci_upper`), and `p_value`. Identify the reference coding for categorical predictors when available.\n"
            "8. BRACKET LABELING: When `min_age` or `max_age` narrows a bracket (e.g., `18-39` with `min_age=30`), note the effective filtered age range (e.g., `30–39 (18-39 bracket)`).\n"
            "9. OBSERVATIONAL AND PROVENANCE GUARDRAIL: Immediately below the title/header metadata and before Section 1, include this concise blockquote exactly: `> **Observational & provenance note:** Findings are derived from retrospective/simulated cohort records without baseline illness severity scores, comorbidities, or dosage timing. They represent observational associations, not causal contraindications, and are not standalone downstream clinical decision support.`\n"
            "10. SELF-CORRECTION: If any tool returns `status: ERROR`, read its `hint` field, fix the parameters, and retry.\n"
            "11. Output a clean Markdown Hospital Treatment Planning Brief."
        ),
        tools=[
            get_descriptive_summary,
            run_subgroup_fisher_exact,
            run_hypothesis_and_odds_tests,
            run_treatment_pathway_clustering,
        ],
        temperature=0.1,
    )
    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=master_requirements,
        config=config,
    )
    return response.text
