import datetime

def type_converter(var, datatype, value): #turn value into right datatype
    sv = str(value)
    dt = str(datatype)
    desc = str(var)
    if len(sv) == 0: return ''
    
    match desc:
        #Port 800
        case x if x in ['F_LZB__Vsoll', 'F_LZB__Vist ', 'F_LZB__Vziel']: 
            return sum([pow(2,8-i)*int(x) for i,x in enumerate(sv[1:10])])
        
        case 'F_LZB__S_Zielentfernung': 
            GROB = 50 #grob = [50, 400] definiert in: F_LZB__Sziel_grob [0,1]
            temp1 = [GROB*pow(2,x) for x in range(8)][::-1]
            temp2 =[GROB*pow(2,-x-1) for x in range(8)][::-1]
            
            return (sum([i for n,i in enumerate([x for x in temp1]) if [int(x) for x in sv][n]])
                    + sum([i for n,i in enumerate([x for x in temp2]) if [int(x) for x in sv][n+8]]))
        
        
        case 'F_LZB__BetriebsartMaster' | 'F_LZB__BetriebsartSlave':
            match int(sv,2):
                case 1: return "Passiv"
                case 2: return "Wendezug"
                case 3: return "Vconst"
                case 4: return "Indusi"
                case 5: return "not used"
                case 6: return "shunting without LZB"
                case 7: return "shunting with LZB"
                case 8: return "LZB (L72)"
                case 9: return "LZB (CIR-ELKE 1)"
                case 10: return "LZB (CIR-ELKE 2)"
                case 11: return "LZB (S-Bahn)"
                case 12: return "not used"
                case 13: return "not used"
                case 14: return "not used"
                case 15: return "not used"

                
        case x if x in ['F_LZB__LM_60' , 'F_LZB__LM_75' , 'F_LZB__LM_95' , 'F_LZB__LM_H' 'F_LZB__LM_E40' , 'F_LZB__LM_ENDE' , 'F_LZB__LM_B' ,
            'F_LZB__LM_Ue' , 'F_LZB__LM_Befehl40' , 'F_LZB__LM_500Hz' , 'F_LZB__LM_1000Hz' , 'F_LZB__LM_G' , 'F_LZB__LM_EL' ,
            'F_LZB__LM_V40' , 'F_LZB__LM_S' , 'F_LZB__LM_Stoer']:
            
            match sv:
                case '0000': return 'Error'
                case '0001': return 'not used'
                case '0010': return 'Off (dark)'
                case '0011': return 'On (continous light)'
                case '0101': return 'Flashing (with frequency 1)'
                case '1101': return 'Inverse Flashing  (with frequency 1)'
                case '0110': return 'not used'
                case '1111': return 'not used'

                
        case 'F_LZB__AnzeigeStat_Vziel' |'F_LZB__AnzeigeStat_Sziel':
            match sv:
                case '0000': return 'Error'
                case '0001': return 'Dark(analog)'
                case '0010': return 'Dark (analog and digital)'
                case '0011': return 'Continous display'
                case '0100': return 'Dark(digital)'
                case '0101': return 'Flashing (with frequency 1)'
                case '0110': return 'Flashing (with frequency 2)'
                case '0111': return 'Symbol not displayed'

                
        case 'F_LZB__Schnarre' | 'F_LZB__Hupe':
            match sv:
                case '0000': return 'Error'
                case '0001': return 'not used'
                case '0010': return 'off'
                case '0011': return 'continuous'
                case '0100': return 'unused'
                case '0101': return 'frequency 1'
                case '0110': return 'frequency 1'

                
        case 'F_LZB__AnzeigeStat_Vsoll':
            match sv:
                case '0000': return 'Error'
                case '0001': return 'not used'
                case '0010': return 'off'
                case '0011': return 'on'
                case '0100': return 'not used'
                case '0101': return 'not used'
                case '0110': return 'not used'
                case '0111': return 'Symbol not displayed'

                
        #801
        case 'F_LZB__ZD_Bremsart':
            return sum([int(x) for i,x in enumerate([8,4,2,1]) if int(sv[i])])
        
        case 'F_LZB__ZD_Status':
             return sum([int(x) for i,x in enumerate([0,0,2,1]) if int(sv[i])])

        case 'F_LZB__ZD_Bremshunderstel':
            return sum([int(x) for i,x in enumerate([0,320,160,80,40,20,10,5]) if int(sv[i])])
        
        case 'F_LZB__ZD_Vmax':
            return sum([int(x) for i,x in enumerate([-1,320,160,80,40,20,10,5]) if int(sv[i])])
        
        case 'F_LZB__ZD_Zuglaenge':
            return sum([int(x) for i,x in enumerate([640,320,160,80,40,20,10,5]) if int(sv[i])])
        
        case 'F_LZB__Zugdaten_Anzeige':
            iv = int(sv)
            match iv:
                case 0: return 'Control screen (Kontrollbild)'
                case 1: return 'Train Data Entry (Zugdateneingabe)'
                case 2: return 'Train Data Entry (Zugdateneingabe)'
                case 3: return 'Train Data Entry (Zugdateneingabe)'
                case 4: return 'Waiting for Acknowledgement (Quittung erwartet)'
                case 5: return 'Train Data entry (limited data)'
                case 6: return 'Valid Train Data (gueltige Zugdaten)'

        case 'F_LZB1_StatusBitfeld':
            iv = int(sv, 2)
            match iv:
                case 0 : return 'LZB80'
                case 1 : return 'System Change'
                case 2 : return 'Additional Display'
                case 3 : return 'Vorspann'
                case 4 : return 'LZB/PZB Netz'
                case 5 : return 'Reserved 4.5'
                case 6 : return 'Reserved 4.6'
                case 7 : return 'Reserved 4.7'
                
        case 'F_LZB__Zeile1_Attribut':
            match sv:
                case '0000': return 'Error'
                case '0001': return 'not used'
                case '0010': return 'Off (dark)'
                case '0011': return 'On (continous light)'
                case '0100': return 'not used'
                case '0101': return 'Flashing with frequency 1'
                case '0110': return 'Flashing with frequency 2'
                case '0111': return 'Symbol not displayed'
                case '1000': return 'not used'
                case '1111': return 'not used'
  
        case x if x in ['F_LZB__Zeile1_ColorBack', 'F_LZB__Zeile1_ColorText', 'F_LZB__Zeile2_ColorBack',
                        'F_LZB__Zeile2_ColorText', 'F_LZB__Zeile3_ColorBack', 'F_LZB__Zeile3_ColorText']:
            match sv:
                case '0000': return 'Black'
                case '0011': return 'Grey'
                case '0111': return 'Red'
                case '1010': return 'Yellow'
                case '1110': return 'Cyan'

        case 'F_LZB__Zeile1_Attribut' | 'F_LZB__Zeile2_Attribut':
            match sv: 
                case '0000': return 'Error'
                case '0001': return 'not used'
                case '0010': return 'Off (dark)'
                case '0011': return 'On (continous light)'
                case '0100': return 'not used'
                case '0101': return 'Flashing with frequency 1'
                case '0110': return 'Flashing with frequency 2'
                case '0111': return 'Symbol not displayed'
                case '1000': return 'not used'
                case '1111': return 'not used'

        case 'F_LZB__STM_TEST_ACTIVE':
            match sv:
                case '1': return 'Functional Test active'
                case '0': return 'Functional test NOT active'

        case 'F_LZB__STM_OVERRIDE_ACTIV':
            match sv:
                case '1': return 'Override active'
                case '0': return 'Override NOT active'
                
        case 'F_LZB__STM_EB_COMMANDED':
            match sv:
                case '1': return 'EB commanded'
                case '0': return 'EB NOT commanded'
                
        case 'F_LZB__NID_STMSTATE' | 'F_LZB__NID_STMSTATEREQ':
            iv = int(sv)
            match iv:
                case 0: return 'Reserved (mapped to NP for consistency)'
                case 1: return 'Power On (PO)'
                case 2: return 'Configuration (Not used by STM)'
                case 3: return 'Data Entry (Not used by STM)'
                case 4: return 'Cold Standby (CS)'
                case 5: return 'Reserved (mapped to CS for consistency)'
                case 6: return 'Hot Standby (HS)'
                case 7: return 'Data Available (DA)'
                case 8: return 'Failure (FA)'
        
        #0x0A03 |2563
        case 'ZDE1Bremsart' | 'ZDE2Bremsart':
            return sum([int(x) for i,x in enumerate([1, 2, 4, 8]) if int(sv[i])])
                
        case 'ZDE1Bremshun' | 'ZDE2Bremshun':
            return sum([int(x) for i,x in enumerate([0,10,20,40,80,160]) if int(sv[i])])
        
        case 'ZDE1ZugVMax' | 'ZDE2ZugVMax':
            return sum([int(x) for i,x in enumerate([0,10,20,40,80,160,320,0]) if int(sv[i])])
        
        case'ZDE1Zuglaeng' | 'ZDE2Zuglaeng':
            return sum([int(x) for i,x in enumerate([0,10,20,40,80,160,320,640]) if int(sv[i])])
        
        case 'ZDE1Due' | 'ZDE2Due':
            match sv:
                case '0': return 'train data not valid'
                case '1': return 'train data is valid'
                
        case 'ZDE1DatenOk' | 'ZDE2DatenOk':
            match sv:
                case '0': return 'train data not acknowledged'
                case '1': return 'train data is acknowledged'

        case 'ZDE1aktiv' | 'ZDE2aktiv':
            match sv:
                case '0': return 'Train Data Entry procedure is not active'
                case '1': return 'Train Data entry procedure is active'

        case 'ZDE1gestoert' | 'ZDE2gestoert':
            match sv:
                case '0': return 'inactive'
                case '1': return 'active'

        case 'F_ETCS_M_MODE':
            iv = int(sv)
            match iv:
                case 0: return 'FS '
                case 1: return 'OS '
                case 2: return 'SR '
                case 3: return 'SH'
                case 4: return 'UN'
                case 5: return 'SL'
                case 6: return 'SB'
                case 7: return 'TR'
                case 8: return 'PT'
                case 9:  return 'SF'
                case 10:  return 'IS'
                case 11:  return 'NL'
                case 12:  return 'SE / LS'
                case 13:  return 'SN'
                case 14:  return 'RV'
                case 15:  return 'Spare/PS'
            
        case 'F_ETCS_M_LEVEL':
            iv = int(sv)
            match iv:
                case 0: return 'Level 0'
                case 1: return 'Level STM'
                case 2: return 'Level 1'
                case 3: return 'Level 2'
                case 4: return 'Level 3'
                
        case 'F_ETCS_NID_STMSTATEORDER':
            iv = int(sv)
            match iv:
                case 0: return 'Initial value'
                case 1: return 'Reserved'
                case 2: return 'Reserved'
                case 3: return 'Reserved'
                case 4: return 'Unconditional Cold Standby (U-CS)'
                case 5: return 'Conditional Cold Standby (C-CS)'
                case 6: return 'Hot Standby (HS)'
                case 7: return 'Data available(DA)'
                case 8: return 'Failure (FA)'      
           
    #Port 820     
        case 'MVB_I/O_1FS1_NSDB_Version'|'MVB_I/O_1FS1_SW_Version':   
            return str(int(sv[:8])) + '.' + str(int(sv[8:16]))
    
    match dt:
        case 'UINT_8': return int(sv,2)
        case 'UINT_16': return int(sv,2)
        case 'UINT_32': return int(sv,2)
        case 'INT_8': return int(sv,2)
        case 'INT_16': return int(sv,2)
        case 'INT_32': return int(sv,2)
        case 'BOOL_1':
            #return int(sv,2)
            return bool(sv == '1') #personal preference
        case 'TIMEDATE_48':
            dt = datetime.datetime.fromtimestamp(int(sv[0:32],2))
            milisecond = str(int(sv[32:48],2))
            return str(dt)+'.'+milisecond

        case _: return '0b'+sv
            
        
#print(type_converter('F_LZB__S_Zielentfernung','UINT_8','00111010010101010101001001010'))



