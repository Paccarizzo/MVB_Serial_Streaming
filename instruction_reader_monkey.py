import pandas as pd
import webbrowser
from msvcrt import getch

import warnings                                                     
warnings.simplefilter(action='ignore', category=UserWarning)


def instructions2(args:list) -> pd.DataFrame:
    Instruction_file_path = args[0]
    Instruction_sheet_name = args[1]
    Variable_name_column = args[2]
    Port_nr_column = args[3]
    Byte_offset_column = args[4]
    Bit_offset_column = args[5]
    Data_type_column = args[6]
    
    def add_stringpos(loaded_instructions: pd.DataFrame) ->  pd.DataFrame:
        # this only works because the entries are sorted from lowest to highest bit otherwise
        # this would not grant the correct result since bits are counted from right to left
        # maybe this should be adjusted but as long as the lenghts are correct it doesen't
        # matter at the moment. Since the lenghts are calculated by the diference of the neighboring
        # positions it only gives the wrong answer if there is a defined message that spans over more than
        # 1 than byte and ends on a diffrent bit.
        v_pos =  [
            (8*int(loaded_instructions.at[x,"Byte_offset"]) +
            int(loaded_instructions.at[x,"Bit_offset"])
            ) 
            for x in range(len(loaded_instructions))
            ]
        v_len = [
            v_pos[x+1] - v_pos[x]
            for x in range(len(v_pos) -1)
            ]
        
        v_len.append(-100)
        
        loaded_instructions = pd.concat(
            [
            loaded_instructions, 
            pd.DataFrame({'v_len':v_len})
            ], 
            axis = 1
            )
        #add this newly calculated information to the existing data frame
        
        return loaded_instructions
    
    ###############################################################################
    ###############################################################################
    
    df = pd.read_excel(Instruction_file_path,
                       sheet_name=Instruction_sheet_name,
                       dtype=str)
    #since we pass a vector as sheet name the return type will be a dict with multiple dataframes
    #the sheet names are the keys: {sheet1:df1, sheet2:df2, sheet3:df3}
    df = pd.concat(df.values(),
                   ignore_index=True)
    #combine all nested dataframes into a single one
    df = df[[
        Port_nr_column,
        Variable_name_column,
        Byte_offset_column,
        Bit_offset_column,
        Data_type_column
        ]]
    #choose the relevant columns
    
    data = df[
        pd.to_numeric(
        df[Bit_offset_column],
        errors='coerce',
        downcast='integer'
        ).notnull()
        ]
    #The first part converts all non numeric cells to NaN
    #notnull removes all NaN cells leaving only the row with relevant information
    #important here is not the numeric conversion but the detection of numeric values
    
    data.reset_index(inplace=True, drop=True)
    data = data.rename(
        columns={
            Port_nr_column: "Port Nr",
            Variable_name_column: 'Primary Text',
            Byte_offset_column: "Byte_offset",
            Bit_offset_column: "Bit_offset",
            Data_type_column: "Data Type"
            }
        )
    #for further reference it is desirable that the naming convention is standardised
    #and not reliant on the different conventions from the excel sheets
    #data.to_excel("debugging.xlsx")
    def to_int(x):
        try:
            if '0x' in str(x):
                return int(str(x), base=16)
            else:
                return int(str(x), base=10)
        except: 
            return "NaN"


    data['Port Nr'] = data['Port Nr'].apply(to_int)
    #this converts hexadecimals to base 10 ints
    
    data = add_stringpos(data)
    return data # column names: [Port Nr, Primary Text, Byte_offset, Bit_offset, Data Type]

def create_HTML(df: pd.DataFrame) -> None: #creates html table and opens it in browser
    css_style = """
    <style>

    body {
        background-color: white;
        border: 4px solid #ddd;
    }
    table, th, td, tr {
        border: 1px solid black; 
        color: black;
        border-collapse: collapse;
        min-width:100px;
    }
    tr:nth-child(even) {
        background-color: rgba(150, 212, 212, 0.4);
    }
    
    td:nth-child(even) {
        background-color: rgba(150, 212, 212, 0.4);
    }

    th{
        text-align: left;
        top: 0;
        position: sticky;
        background-color: rgba(150, 212, 212, 0.99);
    }
    
    tr:hover {background-color: #ffff61;}
    </style>
    """

    result = df.to_html()

    
    try:
        text_file = open("Instructions.html", "w")
    except:
        text_file = open("Instructions.html", "x")
    text_file.write(css_style+result)
    text_file.close()
    webbrowser.open_new_tab("Instructions.html")
    return

def run_app(input:list[str, list[str], str, str, str, str, str], save_file_as:str):
    loaded_instructions = instructions2(input)
    create_HTML(loaded_instructions)

    loaded_instructions.to_csv(
        save_file_as,
        header = 1,
        index=False,
        mode='a'
        ) # type: ignore
    print(f'success data added to: {save_file_as}')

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
        
if __name__ == "__main__":
    d = run_app([
        "C:/Users/2100268/Downloads/MVB Specification Kopie von BU_6517966.xlsx",
        ["BCM Data", "DMI Data"],
        "Variable",
        "Port MVB",
        "Byte offset",
        "Bit Offset",
        "MVB Data Type"],
        "instructions4.csv"
        )
    
    print(d)


    
    # spec_dict = {}
    # for row in range(len(d)):
    #     port = d.at[row, 'Port Nr']
    #     pos = 8*int(d.loc[row, 'Byte_offset']) + int(d.loc[row, 'Bit_offset'])
    #     var = d.at[row, 'Primary Text']
    #     len = d.at[row, 'v_len']

    #     if port not in spec_dict:
    #         spec_dict[port] = []
    #     spec_dict[port].append([pos, var, len])
    # print(spec_dict)