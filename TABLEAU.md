# Building the dashboard in Tableau Public

About one hour the first time. Tableau Public is free: download the desktop app from public.tableau.com.

## 1. Connect the data

1. Run `python -m review_insights export`. It writes four CSVs into `tableau/`.
2. Open Tableau Public. Under **Connect**, choose **Text file** and open `tableau/product_scorecard.csv`.
3. Drag `monthly_trend.csv`, `themes.csv` and `reviews.csv` onto the canvas next to it. When Tableau asks how they relate, match **parent_asin** to **parent_asin** for each one.

## 2. Build four sheets

**Sheet 1: Product scorecard.** Drag `Product` to Rows and `Avg Rating` to Columns. Sort descending. Drag `% Negative (1 to 2 stars)` to Color and `Reviews` to Label. You can now see which popular products disappoint the most.

**Sheet 2: Rating over time.** Drag `Month` (from monthly_trend) to Columns and set it to continuous Month. Drag `Rolling 3 Month Rating` to Rows. Drag `Product` to Color. Add `Product` to Filters and show the filter.

**Sheet 3: What customers complain about.** From themes, drag `Theme` to Rows and `Number of Records` (or CNT of review_id) to Columns. Add `Type` to Filters and keep only **Complaint**. Drag `Rating` to Color with the AVG aggregation so themes tied to the angriest reviews stand out.

**Sheet 4: What customers ask for.** Duplicate Sheet 3 and change the Type filter to **Feature request**. This is the sheet a product team would care about most.

Optional **Sheet 5: Quotes.** Drag `Product`, `Theme` and `Quote` to Rows as a text table, so clicking a bar shows the actual words customers used.

## 3. Assemble the dashboard

1. **Dashboard → New Dashboard.** Drag in the scorecard on the left, rating over time on top right, complaints and requests below it, quotes at the bottom.
2. On the scorecard sheet in the dashboard, open its menu and choose **Use as Filter**. Clicking a product now filters every other chart to it.
3. Add a title such as "What appliance buyers complain about and ask for", and a one line note on the data: "Amazon Reviews 2023, Appliances category, N reviews across M products; themes extracted by an LLM and checked against the review text."

## 4. Publish

**File → Save to Tableau Public.** Copy the link, then add it to this repository's README and to your resume or LinkedIn.

## Three findings to look for (and write down for interviews)

- Which product has a good average rating but a high share of 1 and 2 star reviews (polarizing products)?
- Which complaint theme has the lowest average rating when it appears (the most damaging problem)?
- Which feature request appears across several products (a gap in the whole category)?
