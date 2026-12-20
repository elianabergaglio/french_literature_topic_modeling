import pandas as pd

def get_decade_midpoint_year(year):
    if 1920 <= year <= 1930:
        return 1925
    elif 1931 <= year <= 1940:
        return 1935
    elif 1941 <= year <= 1950:
        return 1945
    elif 1951 <= year <= 1960:
        return 1955
    elif 1961 <= year <= 1970:
        return 1965
    elif 1971 <= year <= 1980:
        return 1975
    elif 1981 <= year <= 1990:
        return 1985
    elif 1991 <= year <= 2000:
        return 1995
    elif 2001 <= year <= 2010:
        return 2005
    elif 2011 <= year <= 2020:
        return 2015
    else:
        raise Exception("Year is ", year)
    
def fill_missing_timestamps(df):
    df = df.copy()

    # Set frequencies equal to one to zero
    df.loc[df['Frequency'] == 1, 'Frequency'] = 0
    df.loc[df['Frequency'] == 0, 'Words'] = "No topics found"

    # Define the complete set of expected timestamps (midpoints of decades)
    expected_years = [1925, 1935, 1945, 1955, 1965, 1975, 1985, 1995, 2005, 2015]
    expected_timestamps = [f"{year}-01-01" for year in expected_years]

    # Convert existing 'Timestamp' column to datetime objects to ensure correct comparison/sorting
    df['Timestamp'] = pd.to_datetime(df['Timestamp'])

    new_rows = []
    unique_topics = df['Topic'].unique()

    for topic_num in unique_topics:
        topic_data = df[df['Topic'] == topic_num]
        present_timestamps = topic_data['Timestamp'].astype(str).tolist()

        # Find the missing timestamps for the current topic
        missing_timestamps = [ts for ts in expected_timestamps if ts not in present_timestamps]

        if missing_timestamps:
            # Get a representative row for 'Name' from the current topic
            # We can pick the first one since 'Name' is constant for a given topic
            topic_name = topic_data['Name'].iloc[0] if "Name" in topic_data.columns else ""

            for ts in missing_timestamps:
                new_rows.append({
                    'Topic': topic_num,
                    'Words': 'No topics found',
                    'Frequency': 0,
                    'Timestamp': pd.to_datetime(ts),
                    'Name': topic_name
                })

    if new_rows:
        new_df = pd.DataFrame(new_rows)
        df = pd.concat([df, new_df], ignore_index=True)

    # Sort the DataFrame by Topic and then by Timestamp
    df = df.sort_values(by=['Topic', 'Timestamp']).reset_index(drop=True)

    return df
