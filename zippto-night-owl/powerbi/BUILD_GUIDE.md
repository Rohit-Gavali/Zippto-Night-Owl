# Power BI dashboard: build steps (Power BI Desktop, Windows)

## Load
1. Run the three scripts in `sql/postgres/`.
2. Get data > PostgreSQL database. Server `localhost`, database `zippto`, mode **Import**. Pick `bi.fact_orders` and `bi.users`.
3. Get data > Text/CSV > `powerbi/experiment_results.csv`.
4. In Model view, rename the tables to `fact_orders`, `users`, `experiment_results`. Relate `users[customer_id]` (1) to `fact_orders[customer_id]` (many), single direction.
5. View > Themes > Browse > `theme.json`. Add the measures in `measures.dax`. Format the % measures as percentage.
6. Sort `hour_band` as text (the numeric prefix keeps the order).

## Pages
Set a filter **on pages 1 to 3**: `since_launch` = True.

| Page | Visuals |
|---|---|
| 1 Overview | Cards: Orders, GMV, AOV, Margin per order, Repeat rate %, On-time %. Slicers: city, hour_band, week_no, users[experiment_group]. Line: Margin per order by week_no, legend period. |
| 2 Cities | Clustered column: Margin per order by city, legend period. Matrix with rows city > store_id > hr (this is the drill-down) and all six measures. Bar: Net GMV by city. |
| 3 Night vs day | Table by period: Orders, AOV, On-time %, Margin per order, Refund rate %. Column: Margin per order by hour_band. Card: Night share %. |
| 4 Experiment (no page filter) | Cards: Night orders per user, Lift %. Line: Night orders per user by week_no, legend users[experiment_group], visual filter week_no >= 9. Table: all columns of experiment_results (set them to Don't summarize). Text box: "Lift was 37% in week 1 and 0% in week 8." Do not add city or hour slicers here: they would not filter the user count. |

## Check before publishing (page 1, no slicers)
Orders 173,726 · GMV ₹9.70 cr · AOV ₹558 · Margin per order ₹77.1 · Repeat 84.4% · On-time 68.9%.
With hour_band 00-04: Orders 29,343 · AOV ₹475 · Margin ₹-21.5 · Repeat 85.7% · On-time 80.3%.
Page 4: Lift 14.85%.

## Publish (link must open without login)
Home > Publish > My workspace. In the Power BI service open the report > File > Embed report > **Publish to web (public)**.
This needs a Power BI account whose admin has enabled Publish to web (off or unavailable for many college and company accounts).
If the option is blocked, submit the Streamlit link instead; the brief accepts it. Test the link in a private window.
