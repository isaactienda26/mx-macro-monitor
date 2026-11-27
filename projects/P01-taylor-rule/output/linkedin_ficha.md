# P01 · LinkedIn "Projects" entry (DRAFT for Isaac's review)

Add under Profile → Add section → Projects. Associate with your current position if you wish; dates Nov 2026 – Dec 2026. Attach `carousel_en.pdf` as media.

## English

**Title:** Output Gap and Taylor Rule for Mexico (MX Macro Series · Project 01)

**Description** (≤2,000 characters):

Is Banxico’s policy rate where its own reaction function says it should be? I estimate potential GDP for Mexico with the Hodrick-Prescott filter (λ = 1,600) and Hamilton’s (2018) regression filter on INEGI’s seasonally adjusted quarterly GDP, and fit an inertial Taylor rule on quarterly data for 2005Q1–2026Q3 (OLS with Newey-West standard errors): the policy rate responds to its own lag, the inflation gap against Banxico’s 3% target and the output gap.

Results for Q3 2026: the output gap is +0.4% of potential GDP (HP) and +2.3% (Hamilton); the observed rate averaged 6.50% against a rule-implied 6.36%, a distance of +14 bp, inside a ±50 bp band that held in 82% of quarters since 2005. In 2025 Banxico cut faster than the rule implied (−65 bp in Q2). Across eight specifications (two filters; headline, core or survey-based expected inflation; with and without pandemic dummies) the distance runs from −43 to +18 bp. The ex post real rate (2.50%) ranks third against Brazil, Chile, Colombia and Peru (BIS data).

The project documents its limitations (HP end-point bias, Hamilton’s echo of the 2020 trough, OLS with a lagged dependent variable, an imprecise long-run intercept) and compares the ex ante real rate with Banxico’s neutral range (1.8%–3.6%). Reproducible Python code (pandas, statsmodels, matplotlib) downloads every series from official sources: INEGI, Banco de México (SIE) and the BIS.

**Skills (5):** Monetary Policy · Econometrics · Time Series Analysis · Python (Programming Language) · Macroeconomics

## Español

**Título:** Brecha del producto y regla de Taylor para México (MX Macro Series · Proyecto 01)

**Descripción** (≤2,000 caracteres):

¿Está la tasa de Banxico donde la pondría su propia función de reacción? Estimo el PIB potencial de México con el filtro de Hodrick-Prescott (λ = 1,600) y el filtro de regresión de Hamilton (2018) sobre el PIB trimestral desestacionalizado del INEGI, y estimo una regla de Taylor inercial con datos trimestrales de 2005T1 a 2026T3 (MCO con errores de Newey-West): la tasa responde a su propio rezago, a la brecha de inflación frente a la meta de 3% y a la brecha del producto.

Resultados del 3T-2026: la brecha del producto es de +0.4% del PIB potencial (HP) y +2.3% (Hamilton); la tasa observada promedió 6.50% frente a 6.36% implícita en la regla, una distancia de +14 pb, dentro de una banda de ±50 pb que se cumplió en 82% de los trimestres desde 2005. En 2025 Banxico recortó más rápido de lo que indicaba la regla (−65 pb en el 2T). En ocho especificaciones (dos filtros; inflación general, subyacente o expectativas de la encuesta; con y sin pandemia) la distancia va de −43 a +18 pb. La tasa real ex post (2.50%) es la tercera frente a Brasil, Chile, Colombia y Perú (datos del BIS).

El proyecto documenta sus limitaciones (sesgo de extremo del HP, eco del desplome de 2020 en el filtro de Hamilton, MCO con variable dependiente rezagada, intercepto de largo plazo impreciso) y compara la tasa real ex ante con el rango neutral de Banxico (1.8%–3.6%). El código en Python (pandas, statsmodels, matplotlib) es reproducible y descarga todas las series de fuentes oficiales: INEGI, Banco de México (SIE) y BIS.

**Habilidades (5):** Política monetaria · Econometría · Análisis de series temporales · Python · Macroeconomía
