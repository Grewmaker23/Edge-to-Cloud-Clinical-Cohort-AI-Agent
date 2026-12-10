# Hospital Treatment Planning Brief: Cohort Analysis (Ages 30–85)

## 1. Executive Summary & Conditional Branching Protocol
This analysis evaluates hospital patient records for all genders aged 30 to 85 ($N = 101$). Following the mandatory clinical biostatistics decision policy:
1. **Descriptive Stratification (`get_descriptive_summary`)** was executed for all age brackets (`18-39`, `40-59`, `60+`) and genders.
2. **Conditional Branching (`run_subgroup_fisher_exact`)** was triggered for **every** age bracket based on the specified criteria (`total_patients < 25` OR `complication_rate > 0.25`):
   - **`18-39` bracket**: Triggered due to small sample size ($n_{\text{total}} = 14 < 25$).
   - **`40-59` bracket**: Triggered due to small sample sizes within gender strata ($n < 25$ per cell).
   - **`60+` bracket**: Triggered due to high complication rates (Female complication rate = 31.8% $> 25\%$) and small stratum sizes.
3. **Hypothesis Testing & Modeling (`run_hypothesis_and_odds_tests`)** and **Treatment Pathway Clustering (`run_treatment_pathway_clustering`)** were performed to evaluate cohort-wide risk factors and clinical phenotypes.

---

## 2. Descriptive Stratification & Conditional Branching Results

| Age Bracket | Gender | Total Patients ($N$) | Surgery Count | Ivermectin Count | Complication Rate | Conditional Branch Triggered? | Fisher's Exact Test Result |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **18–39** | Female | 5 | 2 | 2 | 0.0% | **Yes** ($N < 25$) | OR = 0.5714, $p = 1.000$ |
| **18–39** | Male | 9 | 3 | 4 | 11.1% | **Yes** ($N < 25$) | (Pooled Bracket Subgroup $N=13$) |
| **40–59** | Female | 21 | 12 | 6 | 4.8% | **Yes** ($N < 25$) | OR = 0.0, $p = 1.000$ |
| **40–59** | Male | 21 | 10 | 6 | 9.5% | **Yes** ($N < 25$) | (Pooled Bracket Subgroup $N=22$) |
| **60+** | Female | **22** | **15** | **8** | **31.8%** | **Yes** ($N < 25$ & Rate $> 25\%$) | **OR = 16.333, $p = 0.0085$** |
| **60+** | Male | 23 | 11 | 10 | 17.4% | **Yes** ($N < 25$) | (Pooled Bracket Subgroup $N=26$) |

*Key Takeaway from Conditional Branching:* The high-risk subgroup analysis confirmed a statistically significant association between surgical history and complications specifically within the **60+ age bracket** (Fisher’s Exact OR = 16.33, $p = 0.0085$).

---

## 3. Cohort-Wide Hypothesis Testing & Multivariable Logistic Regression

- **Chi-Square Test**: $\chi^2 = 3.769$, $p = 0.0522$ (approaching significance for surgical history vs. complications).
- **Unadjusted Odds Ratio**: $\text{OR} = 3.1625$.
- **Multivariable Logistic Regression Model**:
  - **Constant**: $\beta = -6.3451$ ($p < 0.001$)
  - **Age**: $\beta = 0.0517$, $p = 0.0102$ (Significant independent risk factor)
  - **Gender (Female)**: $\beta = -0.0615$, $p = 0.9191$ (Non-significant)
  - **Surgical History (`has_surgery`)**: $\beta = 1.3773$, $p = 0.0543$ (Marginally significant positive association with complications)
  - **Ivermectin Exposure (`ivermectin_exposed`)**: $\beta = 1.3796$, $p = 0.0239$ (Statistically significant independent risk factor for complications)

---

## 4. Treatment Pathway Clustering ($k=3$)

Patient records were clustered into three distinct clinical phenotypes to guide hospital resource allocation and care pathways:

1. **Cluster 0 (Low-Risk / Non-Surgical Outpatients, $n = 56$):**
   - **Mean Age:** 47.0 years
   - **Surgery Rate:** 0.0%
   - **Ivermectin Exposure:** 32.1%
   - **Complication Rate:** **0.0%**
   - *Planning Implication:* Standard observation and outpatient management.

2. **Cluster 1 (Moderate-Risk / Surgical Recovery, $n = 48$):**
   - **Mean Age:** 52.7 years
   - **Surgery Rate:** 100.0%
   - **Ivermectin Exposure:** 35.4%
   - **Complication Rate:** **0.0%**
   - *Planning Implication:* Standard post-surgical ward monitoring; low baseline complication risk despite surgical history.

3. **Cluster 2 (High-Risk / Geriatric Complicated Pathway, $n = 16$):**
   - **Mean Age:** 63.3 years
   - **Surgery Rate:** 81.2%
   - **Ivermectin Exposure:** 62.5% (significantly elevated)
   - **Complication Rate:** **100.0%**
   - *Planning Implication:* **Critical Care Resource Allocation.** Patients in this cluster require intensive perioperative support, geriatric co-management, and rigorous surveillance given their 100% complication rate.

---

## 5. Recommendations for Hospital Resource Allocation

1. **Intensive Geriatric Protocols for Patients 60+:** Implement pre-operative optimization and mandatory post-surgical step-down beds for patients aged 60 and older, addressing the elevated complication rate (31.8% in females) and significant Fisher's exact association ($p = 0.0085$).
2. **Medication Review & Ivermectin Stewardship:** Given that ivermectin exposure emerged as an independent risk factor in logistic regression ($p = 0.0239$) and is heavily concentrated in the 100% complication cluster (Cluster 2), pharmacy and clinical teams should conduct medication reconciliations and safety reviews for patients prescribed ivermectin.
3. **Targeted Subgroup Surveillance:** Future clinical audits must maintain low threshold stratification for small cohorts ($N < 25$), as demonstrated by the conditional branching protocol, to prevent masking high-risk subgroups within aggregated hospital metrics.