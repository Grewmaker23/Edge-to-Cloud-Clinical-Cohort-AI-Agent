# Hospital Treatment Planning Brief: Cohort Analysis (Ages 30–85)

**Prepared by:** Clinical Biostatistician Agent  
**Cohort Criteria:** All Genders, Age Filter: 30–85 years ($N = 102$)

---

## 1. Executive Summary & Descriptive Stratification
The filtered hospital cohort comprises **102 patients** aged 30 to 85. Because the base age filter (`min_age=30`, `max_age=85`) restricts the standard age brackets, the effective age ranges are evaluated as:
* **30–39 bracket** (Effective range: 30–39 years, $N = 14$ [5 female, 9 male])
* **40–59 bracket** (Effective range: 40–59 years, $N = 43$ [22 female, 21 male])
* **60+ bracket** (Effective range: 60–85 years, $N = 45$ [22 female, 23 male])

### Stratified Breakdown Table:
| Age Bracket (Effective) | Gender | Total Patients ($N$) | Surgery Count | Ivermectin Count | Complication Rate |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **30–39** (`18-39` bracket) | Female | 5 | 2 | 2 | 0.0% |
| **30–39** (`18-39` bracket) | Male | 9 | 3 | 4 | 11.1% |
| **40–59** (`40-59` bracket) | Female | 22 | 13 | 7 | 4.5% |
| **40–59** (`40-59` bracket) | Male | 21 | 10 | 6 | 9.5% |
| **60–85** (`60+` bracket) | Female | 22 | 15 | 8 | 31.8% |
| **60–85** (`60+` bracket) | Male | 23 | 11 | 10 | 17.4% |

---

## 2. Hypothesis Testing & Risk Attribution (Cohort-Wide)
Bivariate and multivariate analyses were conducted on the entire cohort ($N = 102$):

* **Surgical History (`has_surgery`):**
  * **Chi-Square Test:** $\chi^2 = 3.9735$, $p = 0.0462$ (Statistically significant unadjusted association with complications).
  * **Unadjusted Odds Ratio:** $3.8235$.
* **Ivermectin Exposure (`ivermectin_exposed`):**
  * **Chi-Square Test:** $\chi^2 = 5.5703$, $p = 0.0183$ (Statistically significant unadjusted association with complications).
  * **Unadjusted Odds Ratio:** $4.2000$.
* **Multivariate Logistic Regression:**
  * **Age:** Coef = $+0.0663$, $p = 0.0109$ (Independent risk factor).
  * **Gender (Female):** Coef = $+0.1069$, $p = 0.8682$ (Not significant).
  * **Surgery (`has_surgery`):** Coef = $+1.1707$, $p = 0.1154$ (Attenuated after adjusting for age and ivermectin).
  * **Ivermectin (`ivermectin_exposed`):** Coef = $+1.6651$, $p = 0.0111$ (Retains independent predictive value).

---

## 3. Conditional Subgroup Analyses (Small / High-Risk Brackets)
Per clinical decision policy, subgroups with $N < 25$ or complication rates $> 0.25$ underwent Fisher’s Exact Testing:

1. **30–39 Bracket ($N = 14$; Complication rate: 0.0% / 11.1%):**
   * *Trigger:* Small sample size ($N < 25$).
   * *Fisher's Exact Results:* Ivermectin vs. Complication ($OR = \infty, p = 0.4286$); Surgery vs. Complication ($OR = \infty, p = 0.3571$). Neither association reached statistical significance in this small sample.
2. **40–59 Bracket ($N = 43$; Complication rates: 4.5% & 9.5%):**
   * *Trigger:* Evaluated for completeness; all metrics within normal thresholds.
   * *Fisher's Exact Results:* Ivermectin vs. Complication ($OR = 0.0, p = 0.5418$); Surgery vs. Complication ($OR = 1.8095, p = 1.0$).
3. **60–85 Bracket ($N = 45$; Female Complication Rate = 31.8%):**
   * *Trigger:* High complication rate ($> 25\%$).
   * *Fisher's Exact Results:* **Ivermectin vs. Complication** ($OR = 12.5, p = 0.0031$ — highly significant elevated risk in elderly subset); **Surgery vs. Complication** ($OR = 4.5, p = 0.0859$).

---

## 4. Treatment-Pathway Clustering ($N = 102$)
Unsupervised clustering into 3 pathways reveals distinct clinical phenotypes to guide resource allocation:

* **Cluster 0 ($N = 42$, Mean Age: 57.1 yrs):** 
  * *Characteristics:* 100% surgical history, 33.3% ivermectin exposure.
  * *Complication Rate:* **0.0%**.
  * *Clinical Takeaway:* Routine surgical recovery pathway; well-tolerated surgical interventions in middle-to-older adults without adverse compounding factors.
* **Cluster 1 ($N = 45$, Mean Age: 52.4 yrs):** 
  * *Characteristics:* 0% surgical history, 28.9% ivermectin exposure.
  * *Complication Rate:* **0.0%**.
  * *Clinical Takeaway:* Non-surgical outpatient/conservative management pathway; excellent safety profile.
* **Cluster 2 ($N = 15$, Mean Age: 66.1 yrs):** 
  * *Characteristics:* High mean age, 80.0% surgical history, 66.7% ivermectin exposure.
  * *Complication Rate:* **100.0%**.
  * *Clinical Takeaway:* **Critical High-Risk Pathway.** Older patients undergoing surgery with concurrent ivermectin exposure experienced universal complications. Immediate protocol review and enhanced post-op monitoring are required for this profile.