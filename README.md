A streamlit project that tracks expenses and flags unusual entries, classified into categories.

## FEATURES
-Upload a CSV or add expenses manually
-Spending totals and charts by category
-Unusual transactions are highlighted 

## Limitations
- Flagged means unusual, not fraudulent
- Small categories are never flagged
- Data is not saved after the session ends

##Architecture
- Seperation of Concerns: Splitting logic into three different files helped write script better than a messy one.
- Dependency and Environment Management: Managing requirements.txt, excluding local environment with .gitignore, working with .venv.
- Streamlit: st.session_state helps to keep data alive across reruns, st.form to batch inputs.

##Learnings
- CSV Formula Injections: Characters like =, +, -, @, \t are dangerous when opened in Excel or Google Sheets.
- Export-Boundary: to_export() helps internal data stay clean and readable inside the app, escaping untrust or unusual data.
- Per-Category Grouping: Expenses are compared against similar spending rather than globally using df.groupby().