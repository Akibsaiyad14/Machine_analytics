''' this script is for part analytics '''
import sys
import os
import json
import ast

project_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.append(project_path)

from v3code import private_data as P






# test env
USERNAME  = P.USERNAME
PASSWORD  = P.PASSWORD
HOST  = P.HOST


# runFromScrach = True
# main data base that contrain analyticsRunOn table
MAINDATABASE  = 'r_nytt_main'
CONFIGTABLE  = "partsAnalyticsConfig"
ANALYTICSCONFIGTABLE  = 'analyticsConfig'



try:
    with open('config.json', 'r', encoding= 'utf-8') as f:
        AnalyticsConfig = json.load(f)
except Exception as e:
    with open('partAnalyitcs_test/config.json', 'r',encoding= 'utf-8') as f:
        AnalyticsConfig = json.load(f)

ADDSECOND  = int(AnalyticsConfig['addsecond'])
SHALLOWDEBUG   = bool(int(AnalyticsConfig['shallowDebug']))
DEBUG = bool(int(AnalyticsConfig['debug']))

MACHINETABLENAME  = 'machine'

MACHINEPARTSLOG  = AnalyticsConfig['machinePartsLog']
MACHINEPARTSLOGMACHINEID  = AnalyticsConfig['machinePartsLogMachineId']
MACHINEPARTSLOGINSERTTIME  = AnalyticsConfig['machinePartsLogInsertTime']
MACHINEPARTSLOGMACHINEPARTSID  = 'machinePartsId'
MACHINEPARTSLOGMACHINEPARTSSTATUS  = 'machinePartsStatus'

MACHINEPARTS  = AnalyticsConfig['machineParts']
MACHINEPARTSMACHINEID  = AnalyticsConfig['machinePartsMachineId']








REMOVENODATABELOW  = 30 #defult cleaner to remove nodata below specified seconds

NODATARESON  = ["NoDataRestart","NoDataStacklight","NoInternet","NoDataHome","NoDataForceFully","NoDataOS","NoDataError","NoDataServer", "NoDataDatabaseDown"]

COLOURIDTONAME  = {1:'Red', 2:'Yellow', 3:'Green',4:'Blue', 5:'White'} # hardcoded this dictonary to avoid reading color table in main database



# hardcoded fiels in analytics
# lookup table name
COLOURLOOKUPTABLENAME  = 'machineStateColorLookup'

# hourtable
HOURTABLEMCID  = 'machine_id'

# betadetection log table
BETALOGNAME ='betaDetectionLog'        #table
SAVENAME  = BETALOGNAME [:1].upper() + BETALOGNAME [1:]
TIMEORIGINAL ='originalTime'           #table
IDLOG ='logId'                         #table
LIGHTSTATUS ='color'                   #table
BETALOGMACHINECOL ='machineId'         # name of machine id column in betalog table
VALUEINBETALOG  = 'nodata'             # nodata value in betalog

# lookup table
LUTMACHINECOL  = 'machineId'           # name of column in lut table
LUTSTATE  = 'machineStateVal'          # name of column in lut table
LUTSTATEGROUP  = 'machineStateGrp'     # name of column in lut table
LUTACLRID  = 'aclrId'                  # name of column in lut table
LUTNODATA  = 'nodet'                   # value of nodata entry

# machine table
MACHINETABLENAME  = 'machine'          # name of table contain list of machine and is deleted status
MCMACHINEID  = 'machineId'             # name of column in machine table
MCMACHINENAME  = 'machineName'             # name of column in machine table
MCISDELETED  = 'isDeleted'             # name of column in machine table
MCLIGHT  = 'machineLight'              # name of column in machine table

# betalogstatus table
MCSTATETABLE  = 'machineStatusLog'     # name of table production and no production state
STMCID  = 'machineId'                  # name of column in machineStatusLog table
STLOGID  = 'logId'                     # name of column in machineStatusLog table
STTIME  = 'originalTime'                 # name of column in machineStatusLog table
STSTATUS  = 'machineStatus'                 # name of column in machineStatusLog table

# create state tables of given lable only
CREATESTATETABLEOF  = ['waiting', 'stopped']

# just for developer job
ANALYTICSLUTTABLE  = 'analyticsColourLookup'

MTCCONNECTSTATE  = ast.literal_eval(AnalyticsConfig['mtconnectState'])
IOSTATE  = ast.literal_eval(AnalyticsConfig['ioState'])


ORDERDELETELOG  = 'currentPartDeleteLog'
