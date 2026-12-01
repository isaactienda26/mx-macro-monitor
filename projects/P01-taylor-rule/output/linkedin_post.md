# P01 · Output gap and Taylor rule for Mexico — LinkedIn package (DRAFT for Isaac's review)

Suggested publication: **Thursday, Dec 3, 2026, 8:00–9:30 (Mexico City)** — 9:00–10:30 Washington, 15:00–16:30 Basel. Attach `carousel_en.pdf` as a document titled "Inside the band · Project 01". Paste the Spanish comment within the first minutes. No GitHub link (author's decision).

---

## (a) Post — English

<!-- POST START -->
Banxico’s policy rate averaged 6.50% in Q3 2026: 14 bp above what its own inertial Taylor rule implies.

Project 01 of the MX Macro Series asks one question: is the rate where Banxico’s 2005–2026 reaction function says it should be?

→ Output gap, Q3 2026: +0.4% of potential GDP with HP, +2.3% with Hamilton. Same sign, different size.
→ Rule-implied rate 6.36% vs. 6.50% observed. Inside a ±50 bp band in 82% of quarters since 2005.
→ In 2025 Banxico cut faster than the rule implied (−65 bp in Q2); by Q3 2026 the distance was +14 bp.
→ Ex post real rate 2.50%: third of five, behind Brazil (9.12%) and Colombia (5.95%), ahead of Chile (−0.02%) and Peru (−0.75%).

How I calculate it
Potential GDP from INEGI’s seasonally adjusted quarterly GDP (1993Q1–2026Q3): Hodrick-Prescott filter (λ = 1,600) and Hamilton’s regression filter (h = 8, p = 4). Inertial rule on quarterly averages, 2005Q1–2026Q3, OLS with Newey-West errors:
i(t) = c + ρ·i(t−1) + bπ·(π(t) − 3) + by·gap(t)
Baseline (HP gap, headline inflation): ρ = 0.92, bπ = 0.22, by = 0.09; long-run responses of 2.81 to inflation and 1.14 to the gap. The implied rate is the rule’s one-step fitted value.

Robustness
Eight specifications (HP or Hamilton gap; headline, core or 12-month expected inflation from Banxico’s survey; with and without pandemic dummies): the distance runs from −43 to +18 bp, all inside the band. Expectations-based rules give the highest implied rates (6.88%–6.93%).

Limitations
HP has end-point bias; Hamilton’s gap echoes the 2020 trough in 2022. With a lagged dependent variable and serially correlated residuals (DW 0.85), OLS can overstate inertia; GMM is the next step. The long-run intercept is imprecise (2.23%, s.e. 1.87), so I do not read a neutral rate off it. For reference, Banxico’s neutral real range is 1.8%–3.6%; the ex ante real rate (Nov 2026 survey) stands at 2.34%.

Policy takeaway
On Q3 2026 data, the observed rate sits 14 bp above the rule-implied rate, inside ±50 bp. The target has since moved to 6.25% (Nov 6). This is a distance, not a forecast.

References
Taylor (1993), Carnegie-Rochester Conference Series on Public Policy 39. Hodrick & Prescott (1997), Journal of Money, Credit and Banking 29(1). Clarida, Galí & Gertler (2000), Quarterly Journal of Economics 115(1). Hamilton (2018), Review of Economics and Statistics 100(5). Banco de México (2024), Quarterly Report Apr–Jun, Box 7.
Data: INEGI, Banco de México (Banxico) and the Bank for International Settlements (BIS).

Next project: Minimum wage 2027 and cash flow, Thursday, Dec 10.

Versión en español en el primer comentario.

isaac.tienda01@gmail.com
#MonetaryPolicy #Mexico #Banxico
<!-- POST END -->

---

## (b) First comment — Spanish (≤1,250 caracteres)

<!-- COMMENT START -->
Versión en español · Proyecto 01: brecha del producto y regla de Taylor para México.

La tasa de Banxico promedió 6.50% en el tercer trimestre de 2026, 14 pb por encima de la que implica su propia regla de Taylor inercial (6.36%).

→ Brecha del producto en el 3T-2026: +0.4% del PIB potencial con Hodrick-Prescott y +2.3% con Hamilton.
→ La tasa observada quedó dentro de una banda de ±50 pb alrededor de la implícita en 82% de los trimestres desde 2005.
→ En 2025 Banxico recortó más rápido de lo que indicaba la regla (−65 pb en el 2T); en el 3T-2026 la distancia volvió a +14 pb.
→ Tasa real ex post de 2.50%: tercera de cinco frente a Brasil, Colombia, Chile y Perú (BIS).

Cómo lo calculo: PIB trimestral desestacionalizado del INEGI; regla inercial con MCO y errores de Newey-West, 2005-2026. En ocho especificaciones (dos filtros, inflación general, subyacente o expectativas, con y sin pandemia) la distancia va de −43 a +18 pb.

Es una distancia, no un pronóstico. Desde entonces la tasa objetivo bajó a 6.25% (6 de noviembre).

isaac.tienda01@gmail.com
<!-- COMMENT END -->

---

## (c) Alt text (English, one per page)

1. Cover. Project 01, MX Macro Series: "Inside the band." Line chart, 2015–2026, of Banxico's policy rate (quarterly average) against the rate implied by an inertial Taylor rule, with a ±50 bp band. The two lines move together; in Q3 2026 the observed rate is 6.50% and the implied rate 6.36%. Peak: 11.25%.
2. The question: "Is Banxico's policy rate where its own reaction function says it should be?" 87 quarters, 2 output-gap filters, 8 specifications.
3. The method: the equation i(t) = c + ρ·i(t−1) + bπ·(π(t) − 3) + by·gap(t), and three steps: output gap with HP (lambda = 1,600) and Hamilton (h = 8) filters; inertial rule estimated by OLS with Newey-West errors; observed vs. implied rate with a ±50 bp band.
4. Finding 1, "Above potential": output gap 2005–2026 as a share of potential GDP. In Q3 2026 it is +0.4% with HP and +2.3% with Hamilton. The axis is cut at −8; in 2020Q2 the gap reached −20.5 (HP) and −24.3 (Hamilton). Hamilton's gap spikes in 2022, an echo of the 2020 trough.
5. Finding 2, "Back inside": bars of the observed minus rule-implied rate, in basis points, 2015–2026, with a ±50 bp band. 2025 Q2 shows −65 bp; Q3 2026 shows +14 bp. Inside the band in 82% of quarters since 2005.
6. Finding 3, "Third of five": ex post real policy rate (policy rate minus annual CPI inflation). Brazil 9.12, Colombia 5.95, Mexico 2.50, Chile −0.02, Peru −0.75. Policy rates as of Nov 2026; inflation, Oct 2026.
7. Policy takeaway: "+14 bp." Observed 6.50% vs. rule-implied 6.36% in Q3 2026. A strip of eight dots, one per specification, between −43 and +18 bp, all inside the ±50 bp band. Not a forecast.
8. Back cover: next project, "Minimum wage 2027 and cash flow," Thursday, December 10, 2026. Follow me. Isaac Tienda, Senior Economist, isaac.tienda01@gmail.com.

---

## (d) Author's note — DRAFT / BORRADOR (Isaac must rewrite or approve; not for publication as is)

**EN (DRAFT):** By its own track record since 2005, Banxico is roughly where its rule would put it. What I would watch is the benchmark itself: the rule learns from 2023's 11.25%, and expectations-based versions sit above today's rate. — Isaac Tienda

**ES (BORRADOR):** Con su propio historial desde 2005, Banxico está más o menos donde lo pondría su regla. Lo que yo vigilaría es la referencia misma: la regla aprende del 11.25% de 2023 y las versiones con expectativas quedan por encima de la tasa actual. — Isaac Tienda

---

## (e) Publication checklist

- Day and time: Thursday, Dec 3, 2026, 8:00–9:30 (Mexico City).
- Attach `output/carousel_en.pdf` (8 pages, 4:5).
- Paste the Spanish comment (b) in the first minutes.
- Add alt text (c) if posting the PNGs instead of the PDF.
- Decide on the author's note (d): keep, rewrite or drop.
