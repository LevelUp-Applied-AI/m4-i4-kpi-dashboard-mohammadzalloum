# Executive Summary — Amman Digital Market Analytics

## Top Findings

1. Amman is the strongest market by far, generating **31,438 JOD** in revenue, which is about **2.17x** Irbid’s **14,501 JOD**, showing that sales are heavily concentrated in one city.
2. Revenue was mostly stable through much of the period, but performance accelerated sharply near the end, with month-over-month revenue growth peaking at about **151%** and weekly order volume rising from a usual **10–14 orders** to a high of about **42 orders**.
3. Product categories differ substantially in value per purchase: **Books** had the highest average order value at **140.9 JOD**, compared with **104.8 JOD** for Electronics and about **55 JOD** for Sports.

## Supporting Data

**Finding 1:**  
The `revenue_by_city` KPI shows **Amman = 31,438 JOD**, **Irbid = 14,501 JOD**, followed by much smaller markets such as **Zarqa = 9,684 JOD**, **Madaba = 9,382 JOD**, and **Salt = 8,954 JOD**.  
The Welch’s t-test comparing average order value between **Amman** and **Irbid** returned **t = 0.634**, **p = 0.527**, and **Cohen’s d = 0.094**, so the difference in order value between the two cities is **not statistically significant**. This suggests Amman’s revenue lead is more likely driven by **higher order volume** than by larger baskets.  
See: `revenue_by_city.png`, `order_value_by_top_city_boxplot.png`

**Finding 2:**  
The `monthly_revenue_trend` KPI shows revenue staying mostly in the **4.3k–5.5k JOD** range for much of the analysis period, before surging to roughly **8.6k JOD** and then to about **10.2k JOD** in the final month shown.  
The `monthly_revenue_growth_rate` KPI shows the strongest jump at about **151% month-over-month**, while `weekly_order_volume` shows that most weeks were around **10–14 orders**, with major spikes to about **36–42 orders** in the strongest weeks.  
See: `monthly_revenue_trend.png`, `monthly_revenue_growth_rate.png`, `weekly_order_volume.png`, `kpi_dashboard_overview.png`

**Finding 3:**  
The `average_order_value_by_category` KPI shows **Books = 140.9 JOD**, **Electronics = 104.8 JOD**, **Clothing = 96.0 JOD**, **Home & Garden = 90.7 JOD**, while **Sports = 55.4 JOD** and **Food & Beverage ≈ 54–55 JOD** are much lower.  
The chi-square test for **customer city × purchased category** returned **chi-square = 20.87**, **p = 0.700**, and **Cramer’s V = 0.068**, meaning there is **no statistically significant association** between city and category mix. In practical terms, high-value categories are not concentrated in only one city.  
See: `avg_order_value_by_category.png`, `city_category_heatmap.png`

## Recommendations

1. **Protect and expand the Amman market** with retention campaigns, repeat-purchase offers, and stronger local targeting, because it contributes the largest share of total revenue.
2. **Prioritize Books and Electronics in promotions and merchandising** since they produce the highest average order values and are likely to improve revenue efficiency more than lower-value categories.
3. **Investigate what drove the late-period growth spikes** and reuse those tactics during weaker weeks, because recent revenue gains appear to be driven by a few unusually strong demand periods rather than steady growth.