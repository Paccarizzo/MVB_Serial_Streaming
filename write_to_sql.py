# DATAFRAMES = spec_dict.keys()
# HEADERS = spec_dict[key][1]
# LENGTH = spec_dict[key][2]
# DATATYPE = spec_dict[key][3]

from sqlalchemy import create_engine, MetaData, Table, Column, Integer, String, DateTime, Boolean
from sqlalchemy import insert, inspect
from datetime import datetime
import pandas as pd

def convert_to_sql_datatypes(s):
    datatypes = {
        "BOOL_1": Boolean,
        "UINT_8": Integer,
        "UINT_16": Integer,
        "UINT_32": Integer,
        "INT_32": Integer,
        "INT_16": Integer,
        "INT_8": Integer,
    }
    if s in datatypes:
        return datatypes[s]
    else:
        return String



def create_spec_dict(loaded_instructions):
    spec_dict = {}
    for row in range(len(loaded_instructions)):
        port = loaded_instructions.at[row, 'Port Nr']
        pos = 8*int(loaded_instructions.loc[row, 'Byte_offset']) + int(loaded_instructions.loc[row, 'Bit_offset'])
        var = loaded_instructions.at[row, 'Primary Text']
        leng = loaded_instructions.at[row, 'v_len']
        data_type = loaded_instructions.at[row, 'Data Type']

        if port not in spec_dict:
            spec_dict[port] = []
        spec_dict[port].append([pos, var, leng, data_type])
    return spec_dict
data = create_spec_dict(pd.read_csv("instructions4.csv"))

ct = datetime.now().strftime("%Y%m%d-%H%M%S")
engine = create_engine(f"sqlite:///{ct}.db", )# echo=True
meta = MetaData()

for k, i in data.items():
    try:
        k = str(int(k))
    except:
        continue
    print(k)
    cols = []
    cols.append(Column(f"Timestamp", DateTime, primary_key = True))
    for [pos, header, _, d_type] in i:
        cols.append(Column(f"{pos} {header}", convert_to_sql_datatypes(d_type)))  

    users = Table(f"users_port_{k}", meta, *cols)

meta.create_all(engine)



inspector = inspect(engine)



print(inspector.get_table_names())#
print(inspector.get_columns(f"users_port_{k}"))

retrieved_df = pd.read_sql(f"SELECT * FROM users_port_{k}", con=engine)

print("\nRetrieved DataFrame:")
print(retrieved_df)