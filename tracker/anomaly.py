import pandas as pd


def detect_anomalies(df: pd.DataFrame, contamination: float = 0.20) -> pd.DataFrame:
    result = df.copy()
    result["Status"] = "Normal"

   
    threshold = 3.5 - (contamination * 5)

    for _, group in result.groupby("Category"):
        if len(group) < 5:                 # first if: keep
            continue

        median = group["Amount"].median()
        deviation = (group["Amount"] - median).abs()
        mad = deviation.median()

        if mad == 0:                       # second if: changed
            flagged = group.index[deviation > 0]
        else:
            flagged = group.index[0.6745 * deviation / mad > threshold]

        result.loc[flagged, "Status"] = "Flagged"

    return result