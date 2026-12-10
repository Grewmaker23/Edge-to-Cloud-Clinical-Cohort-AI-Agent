import json, os
import pandas as pd
from scipy.stats import chi2_contingency, fisher_exact
import statsmodels.api as sm
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

COHORT_DF = pd.DataFrame()
VALID_BRACKETS = ["18-39", "40-59", "60+"]

def load_streamed_chunks(chunks_generator):
    global COHORT_DF
    frames = [pd.DataFrame(chunk) for chunk in chunks_generator]
    COHORT_DF = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
    return len(COHORT_DF)

# --- Deterministic Statistical Tools with Self-Correction Hints ---

def get_descriptive_summary(gender_filter: str = "all", min_age: int = 0, max_age: int = 120) -> str:
    """Computes cohort counts and stratification by age_bracket ('18-39', '40-59', '60+') and gender."""
    print(f"  [AGENT TRACE] Calling get_descriptive_summary(gender={gender_filter}, age={min_age}-{max_age})")
    if min_age > max_age:
        return json.dumps({"status": "ERROR", "hint": f"min_age ({min_age}) > max_age ({max_age}). Swap them and retry."})

    df = COHORT_DF[(COHORT_DF["age"] >= min_age) & (COHORT_DF["age"] <= max_age)]
    if gender_filter.lower() != "all":
        df = df[df["gender"].str.lower() == gender_filter.lower()]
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
        "filtered_n": int(len(df)),
        "stratified_breakdown": strat,
    })

def run_subgroup_fisher_exact(age_bracket: str, require_surgery: bool = True) -> str:
    """Conditional branch tool: Runs Fisher's Exact Test on a specific small or high-risk age_bracket."""
    print(f"  [AGENT TRACE] Branching -> run_subgroup_fisher_exact(bracket={age_bracket}, surgery={require_surgery})")
    if age_bracket not in VALID_BRACKETS:
        return json.dumps({
            "status": "ERROR",
            "hint": f"Invalid age_bracket '{age_bracket}'. Must be one of {VALID_BRACKETS}. Retry with a valid bracket."
        })

    sub = COHORT_DF[COHORT_DF["age_bracket"] == age_bracket]
    if require_surgery:
        sub = sub[sub["has_surgery"] == 1]
    if len(sub) < 4:
        return json.dumps({"status": "ERROR", "hint": "Subgroup too small (<4 rows). Try require_surgery=False."})

    ct = pd.crosstab(sub["ivermectin_exposed"], sub["complication"]).reindex(index=[0, 1], columns=[0, 1], fill_value=0)
    odds_ratio, p_val = fisher_exact(ct.values)
    return json.dumps({
        "status": "OK",
        "age_bracket": age_bracket,
        "require_surgery": require_surgery,
        "subgroup_n": int(len(sub)),
        "fisher_odds_ratio": round(float(odds_ratio), 4),
        "fisher_p_value": round(float(p_val), 4),
    })

def run_hypothesis_and_odds_tests(include_regression: bool = True) -> str:
    """Runs Chi-Square test, Odds Ratio, and optional multivariable Logistic Regression across the full cohort."""
    print(f"  [AGENT TRACE] Calling run_hypothesis_and_odds_tests(include_regression={include_regression})")
    df = COHORT_DF.copy()
    ct = pd.crosstab(df["ivermectin_exposed"], df["complication"])
    chi2, p_val, _, _ = chi2_contingency(ct)

    a = ct.loc[1, 1] + 0.5 if (1 in ct.index and 1 in ct.columns) else 0.5
    b = ct.loc[1, 0] + 0.5 if (1 in ct.index and 0 in ct.columns) else 0.5
    c = ct.loc[0, 1] + 0.5 if (0 in ct.index and 1 in ct.columns) else 0.5
    d = ct.loc[0, 0] + 0.5 if (0 in ct.index and 0 in ct.columns) else 0.5
    odds_ratio = (a * d) / (b * c)

    result = {
        "status": "OK",
        "chi2_statistic": round(float(chi2), 4),
        "chi2_p_value": round(float(p_val), 4),
        "unadjusted_odds_ratio": round(float(odds_ratio), 4),
    }

    if include_regression:
        df["is_female"] = (df["gender"].str.lower() == "female").astype(int)
        X = sm.add_constant(df[["age", "is_female", "has_surgery", "ivermectin_exposed"]])
        y = df["complication"]
        try:
            logit_res = sm.Logit(y, X).fit(disp=False)
            result["logistic_regression"] = {
                k: {"coef": round(float(logit_res.params[k]), 4), "p_value": round(float(logit_res.pvalues[k]), 4)}
                for k in logit_res.params.index
            }
        except Exception as e:
            return json.dumps({
                "status": "ERROR",
                "hint": f"Logistic regression failed ({e}). Retry calling run_hypothesis_and_odds_tests(include_regression=False)."
            })
    return json.dumps(result)

def run_treatment_pathway_clustering(n_clusters: int = 3) -> str:
    """Clusters patients by age, surgical history, ivermectin exposure, and outcome into treatment pathways."""
    print(f"  [AGENT TRACE] Calling run_treatment_pathway_clustering(n_clusters={n_clusters})")
    df = COHORT_DF.copy()
    if n_clusters < 2 or n_clusters > len(df):
        return json.dumps({"status": "ERROR", "hint": f"n_clusters must be between 2 and {len(df)}. Retry with 3."})

    features = df[["age", "has_surgery", "ivermectin_exposed", "complication"]]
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
            complication_pct=("complication", "mean"),
        )
        .round(3)
        .reset_index()
        .to_dict(orient="records")
    )
    return json.dumps({"status": "OK", "clusters": clusters})

def generate_brief(master_requirements: str) -> str:
    config = types.GenerateContentConfig(
        system_instruction=(
            "You are an autonomous Clinical Biostatistician Agent. Follow this decision policy strictly:\n"
            "1. ALWAYS call `get_descriptive_summary` first.\n"
            "2. CONDITIONAL BRANCHING: Inspect the returned `stratified_breakdown`. For EVERY age_bracket where "
            "`total_patients < 25` OR `complication_rate > 0.25`, you MUST call `run_subgroup_fisher_exact` on that "
            "specific bracket to test small-sample/high-risk significance.\n"
            "3. Run `run_hypothesis_and_odds_tests` and `run_treatment_pathway_clustering` for cohort-wide modeling.\n"
            "4. SELF-CORRECTION: If any tool returns `status: ERROR`, read its `hint` field, correct your parameters, "
            "and re-invoke the tool before writing the report.\n"
            "5. Output a clean Markdown Hospital Treatment Planning Brief explaining which conditional branches were triggered."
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
        model="gemini-3.5-flash-lite",
        contents=master_requirements,
        config=config,
    )
    return response.text
