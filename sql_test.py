
from sqlalchemy import create_engine
import pandas as pd

# Create a simple DataFrame
data = {
    "id": [1, 2, 3],
    "name": ["Alice", "Bob", "Charlie"],
    "age": [25, 30, 35]
}

df = pd.DataFrame(data)
print("Original DataFrame:")
print(df)

# Create a SQLite engine (creates a file named 'people.db')
engine = create_engine("sqlite:///people.db", echo=True)

# Write the DataFrame to a SQL table named 'users'
df.to_sql("users", con=engine, if_exists="replace", index=False)
print("✅ Data saved to SQL database.")

retrieved_df = pd.read_sql("SELECT * FROM users", con=engine)

print("\nRetrieved DataFrame:")
print(retrieved_df)