# P01 · Output gap and Taylor rule for Mexico

MX Macro Series · Project 01 · Isaac Tienda, Senior Economist · isaac.tienda01@gmail.com
Brief (Spanish): [BRIEF.md](BRIEF.md) · LinkedIn publication: Thursday, Dec 3, 2026

## Question

Is Banco de México's (Banxico) policy rate where its own reaction function since 2005 says it should be? The answer is a distance in basis points between the observed target rate and the rate implied by an estimated inertial Taylor rule. It is not a forecast.

## Results (data as of Dec 1, 2026)

| | Q3 2026 |
| :--- | ---: |
| Output gap, HP (λ = 1,600) | +0.4% of potential GDP |
| Output gap, Hamilton (h = 8, p = 4) | +2.3% of potential GDP |
| Observed policy rate (quarterly average) | 6.50% |
| Rule-implied rate (baseline: HP gap, headline inflation) | 6.36% |
| Distance, observed − implied | +14 bp |
| Quarters inside ±50 bp since 2005 | 82% |
| Distance across 8 specifications | −43 to +18 bp |
| Ex post real rate (Nov 2026 rate − Oct 2026 CPI y/y), rank vs. BR, CL, CO, PE | 2.50%, third of five |

Baseline coefficients (OLS, Newey-West, 2005Q1–2026Q3, 87 quarters): ρ = 0.92 (s.e. 0.03), bπ = 0.22 (0.06), by = 0.09 (0.03); long-run responses β = 2.81 (1.32) to inflation and γ = 1.14 (0.45) to the gap; R² = 0.97. Full output in `output/tables/`.

## Method

1. **Potential GDP.** `y = 100 · ln(GDP)`, INEGI quarterly GDP, seasonally adjusted, MXN million at 2018 prices, 1993Q1 onward.
   * Hodrick-Prescott filter, λ = 1,600 (two-sided).
   * Hamilton (2018) regression filter: `y(t)` on a constant and `y(t−8) … y(t−11)`; the gap is the residual.
2. **Inertial Taylor rule**, quarterly averages, 2005Q1 to the latest quarter:
   `i(t) = c + ρ·i(t−1) + bπ·(π(t) − 3) + by·gap(t) + e(t)`
   OLS with Newey-West (HAC, 4 lags) standard errors. Long-run responses: `α = c/(1−ρ)`, `β = bπ/(1−ρ)`, `γ = by/(1−ρ)`, standard errors by the delta method.
3. **Implied rate.** The one-step fitted value of the rule (it keeps the observed lag). Observed vs. implied, ±50 bp band. The unsmoothed "prescribed" rate `α + β·π gap + γ·gap` is also saved, but its intercept is imprecise (see Limitations).
4. **Robustness.** Gap: HP or Hamilton. Inflation: headline (INPC), core, or 12-month expected inflation (median, Banxico's Survey of Professional Forecasters). Pandemic: impulse dummies for 2020Q2–2021Q1.
5. **Peers.** Ex post real policy rate = latest policy rate − latest annual CPI inflation, BIS data, for Mexico, Brazil, Chile, Colombia and Peru.

## Assumptions

* Inflation target 3% (Banxico). The rate is a quarterly average of daily observations; inflation is a quarterly average of monthly annual rates.
* Policy rate: Banxico's target rate (SIE SF61745) from Jan 21, 2008; before that, the bank funding rate as compiled by the BIS (WS_CBPOL; source: Banco de México).
* Neutral real rate reference: Banco de México (2024), *Informe Trimestral abril–junio 2024*, Recuadro 7: 1.8%–3.6%. The ex ante real rate (6.25% minus the mean of 12-month expectations, 3.91% in the Nov 2026 survey) is 2.34%.

## Limitations

* HP end-point bias: the latest quarters of the HP gap will be revised as new data arrive.
* Hamilton's filter reproduces the 2020 trough eight quarters later (2022), a known feature of the h = 8 regression.
* With a lagged dependent variable and serially correlated residuals (Durbin-Watson 0.85), OLS can be biased toward more inertia; GMM/IV estimation is the natural extension.
* The long-run intercept is imprecise (α = 2.23%, s.e. 1.87), so the rule is not used to infer a neutral rate.
* The SIE series of 12-month expectations has no December observation since 2020; those fourth quarters average October and November.
* Real-time data: the estimation uses the current vintage of GDP, not the data Banxico saw at each decision.

## Sources

* INEGI, *Producto Interno Bruto Trimestral*, series desestacionalizadas, millones de pesos a precios de 2018 (`pibt_cte_valor.xlsx`).
* Banco de México, Sistema de Información Económica (SIE): SF61745 (target rate), SP30578 (INPC, annual change), SP74662 (core inflation, annual change), SR14195 and SR14194 (12-month expected inflation, median and mean).
* Bank for International Settlements (BIS): WS_CBPOL (central bank policy rates), WS_LONG_CPI (consumer prices, annual change).

## References

* Taylor, J. B. (1993). Discretion versus policy rules in practice. *Carnegie-Rochester Conference Series on Public Policy*, 39, 195–214.
* Hodrick, R. J., and Prescott, E. C. (1997). Postwar U.S. business cycles: An empirical investigation. *Journal of Money, Credit and Banking*, 29(1), 1–16.
* Clarida, R., Galí, J., and Gertler, M. (2000). Monetary policy rules and macroeconomic stability: Evidence and some theory. *Quarterly Journal of Economics*, 115(1), 147–180.
* Hamilton, J. D. (2018). Why you should never use the Hodrick-Prescott filter. *Review of Economics and Statistics*, 100(5), 831–843.
* Banco de México (2024). Actualización de la estimación de la tasa neutral en México. *Informe Trimestral abril–junio 2024*, Recuadro 7.

## How to run

```bash
cd projects/P01-taylor-rule
pip install -r requirements.txt
python src/fetch_data.py   # downloads INEGI, Banxico SIE and BIS data into data/
python src/model.py        # filters, Taylor rule, robustness, peers -> output/results.json, output/tables/
python src/carousel.py     # 8-page carousel -> output/carousel_en.pdf, output/slides/
```

No API token is needed: Banxico series come from the SIE public CSV export and GDP from INEGI's published table. If `BANXICO_TOKEN` and `INEGI_TOKEN` are set in the environment (`.env`), `fetch_data.py` uses the SIE REST API and INEGI's BIE API (indicator 736181) instead; both routes return identical figures. Tokens are never printed or written to disk. The carousel reuses the repository's typesetting engine and brand tokens (`src/magazine.py`, `src/brand.py`, `assets/fonts`).

## Files

```
src/fetch_data.py        data download (official sources)
src/model.py             output gap, Taylor rule, robustness, peers
src/carousel.py          LinkedIn carousel (4:5)
data/                    downloaded inputs (CSV)
output/results.json      key figures
output/tables/           output_gap.csv, taylor_rule_baseline.csv, robustness.csv, peers_real_rate.csv, baseline_regression.txt
output/carousel_en.pdf   carousel; output/slides/ one PNG per page
output/linkedin_post.md  post (EN), comment (ES), alt text, author's note (DRAFT)
output/linkedin_ficha.md LinkedIn Projects entry (EN/ES)
```
