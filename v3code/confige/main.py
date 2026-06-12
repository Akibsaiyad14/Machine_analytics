''' for configuration '''
import json
import platform
from urllib.request import urlopen
import v3code.private_data as P



DEBUG = True

THISSCRIPTFORIP = P.THISSCRIPTFORIP
# THISSCRIPTFORIP = P.THISSCRIPTFORIP

# if True : analytics will run only on machine id specified in runFor
RUNFORSPECIFICMACHINE=False
RUNFOR = [1,2]
RESETANALYTICS =False
RESETANALYTICSFORDB  = 'r_nytt_factory5'
RESETANALYTICSFORMACHINEID  = [520]
DATE  = '02'
MONTH  = '03'
YEAR  = 2022
ANALYTICSCONFIGTABLE = 'analyticsConfig'

SHALLOWDEBUG  = True
NODATARESON  = ["NoDataRestart","NoDataStacklight","NoInternet","NoDataHome","NoDataForceFully","NoDataOS","NoDataError","NoDataServer", "NoDataDatabaseDown"]

EMAILAPIKEY  = P.EMAILAPIKEY
EMAILRECIVER  = P.EMAILRECIVER
EMAILRECIVERCBE = P.EMAILRECIVERCBE
CCEMAILS  = P.CCEMAILS
# prelime = 'DCPRELIME'
# prelimClean = 'DCPRELIMCLEAN'
# prec = 'DCPREC'
# final = 'DCFINAL'
# state = 'DCSTATUS'


PRELIME  = 'prelime'
PRELIMCLEAN  = 'prelimClean'
PREC  = 'precd'
FINAL  = 'final'
STATE  = 'State'

ADDSECOND  = 3600
REMOVENODATABELOW  = 30 #defult cleaner to remove nodata below specified seconds

# hardcoded fiels in analytics

# lookup table name
COLOURLOOKUPTABLENAME  = 'machineStateColorLookup'

# hourtable
HOURTABLEMCID  = 'machineId'
# hourTableMcId = 'machine_id'

# betadetection log table
BETALOGNAME ='betaDetectionLog'        #table
# savename = 'BetalogWithState'
SAVENAME  = BETALOGNAME[:1].upper() + BETALOGNAME[1:]
TIMEORIGINAL ='originalTime'           #table
IDLOG ='logId'                         #table
LIGHTSTATUS ='color'                   #table
BETALOGMACHINECOL ='machineId'         # name of machine id column in betalog table
VALUEINBETALOG  = 'nodata'             # nodata value in betalog

# lookup table
LUTMACHINECOL  = 'machineId'           # name of column in lut table
LUTSTATE  = 'machineStateVal'          # name of column in lut table
LUTSTATEGROUP  = 'machineStateGrp'     # name of column in lut table
LUTSTATEGROUP  = 'aclrId'                  # name of column in lut table
LUTNODATA  = 'nodet'                   # value of nodata entry

# machine table
MACHINETABLENAME = 'machine'          # name of table contain list of machine and is deleted status
MCMACHINEID = 'machineId'             # name of column in machine table
MCMACHINENAME = 'machineName'         # name of column in machine table
MCISDELETED = 'isDeleted'             # name of column in machine table
MCLIGHT = 'machineLight'              # name of column in machine table

# betalogstatus table
MCSTATETABLE = 'machineStatusLog'     # name of table production and no production state
STMCID = 'machineId'                  # name of column in machineStatusLog table
STLOGID = 'logId'                     # name of column in machineStatusLog table
STTIME = 'originalTime'               # name of column in machineStatusLog table
STSTATUS = 'machineStatus'            # name of column in machineStatusLog table

# create state tables of given lable only
CREATESTATETABLEOF = ['waiting','stopped']

# just for developer job
ANALYTICSLUTTABLE = 'analyticsColourLookup'
COLOURIDTONAME = {1:'Red', 2:'Yellow', 3:'Green',4:'Blue', 5:'White'} # hardcoded this dictonary to avoid reading color table in main database

PROSTATETOCODE =  { "Production":"0","No-Production":"2","Setup":"1", 'Any':'Any'}
SATATETOSTATE = {"Running":"running", "Waiting":"waiting", "Stopped":"stopped","NoDetection":"nodet", "Off":"off", "Any":"Any"}


MTCONNECTSTATE ={'ACTIVE':'running', 'INTERRUPTED': 'waiting', 'STOPPED':'stopped', 'READY':'waiting','mtcdisconnect':'nodet'}
IOSTATE = {'1':'running', '0':'stopped', '2':'nodet'}
MAINTENANCE = {'alpha':'maintenance'}
MAINTENANCESTATUS = {'alpha':'2'}


# ################################################################################################
# ##########################  Data controller confugration #########################################
# ################################################################################################



# Function sets the API URLs based on the platform (Windows/Linux)
def getPlatform():
    ''' This function for the plateform of api'''
    apiUrls = {}
    if platform.system() == 'Linux':
        apiUrls['api_url'] = 'http://35.228.127.227:8000/'
        # apiUrls['api_url'] = 'http://127.0.0.1:8000/'
        apiUrls['job_manager_url'] = 'nyttJobManager/'
        apiUrls['source_manager_url'] = 'nyttSourceManager/'
        # apiUrls['factory_url'] = 'nyttfactoryLookupManager/'
        # apiUrls['machine_url'] = 'nyttmachineLookupManager/'
        # apiUrls['lookup_table_url'] = 'nyttLookupTableManager/'
        apiUrls['color_filter_url'] = 'nyttColorDurationFilter/'
        apiUrls['loadmanager'] = 'nyttLoadManager/'
        apiUrls['configuredfactory'] = 'configuredfactory/'
    else:
        # apiUrls['base_url'] = 'mysql+mysqlconnector://nytt_User1:nytt123@localhost:3306/'
        apiUrls['api_url'] = 'http://35.228.127.227:8000/'
        # apiUrls['api_url'] = 'http://127.0.0.1:8000/'
        apiUrls['job_manager_url'] = 'nyttJobManager/'
        apiUrls['source_manager_url'] = 'nyttSourceManager/'
        #apiUrls['factory_url'] = 'nyttfactoryLookupManager/'
        # apiUrls['machine_url'] = 'nyttmachineLookupManager/'
        # apiUrls['lookup_table_url'] = 'nyttLookupTableManager/'
        apiUrls['color_filter_url'] = 'nyttColorDurationFilter/'
        apiUrls['loadmanager'] = 'nyttLoadManager/'
        apiUrls['configuredfactory'] = 'configuredfactory/'

    return apiUrls


# Function returns the API data based on the URL given. Base URL + specific API URLs to be provided
def getApiData(apiUrl, lookupUrl):
    ''' This function is used to get api data'''
    with urlopen(apiUrl + lookupUrl) as response:
        apiManager = response.read()
        apiData = json.loads(apiManager.decode('utf-8'))
    return apiData




# Function removes the a particular column from a dictionary. Added to remove "id" from API data. Not used now
def removeDict(dictItem, col):
    ''' this function is used to remove dictionary'''
    for item in dictItem:
        item.pop(col, None)
    return dictItem


# Creates a single dictionary from API data, key and value field names
def createDict(lookupDetails, key, value):
    ''' This function is used to create dictionary'''
    dictCur = {}
    for fact in lookupDetails:
        keyValue = fact[key]
        if keyValue in dictCur:

            dictCur[keyValue].append(fact[value])
        else:
            dictCur[fact[key]] = [fact[value]]
    return dictCur


def createDict2apis(lookupData1, lookupData2, key1, key2, value):
    ''' This function is used to create dict'''
    dictCur = {}
    for fact in lookupData1:
        for mac in lookupData2:
            if fact[key1] == mac[key1]:
                keyValue = str(fact[key1]) + "_" + str(mac[key2])
                dictCur[keyValue] = mac[value]
    return dictCur


def createDictconverttoid(lookupData1, lookupData2, key1, id1, id2):
    ''' This function is used to create dict and convert to ID'''
    dictCur = {}
    for fact in lookupData1:
        dictCur[fact[id1]] = []
        for mac in lookupData2:
            if fact[key1] == mac[key1]:
                dictCur[fact[id1]].append(mac[id2])
    return dictCur


# Creates two dictionaries with same key from API data, key and different value field names
def create2dict(lookupDetails, key, value1, value2):
    ''' Create to dict'''
    dictFirst = {}
    dictSecond = {}
    for fact in lookupDetails:
        keyValue = fact[key]
        if keyValue in dictFirst:
            dictFirst[keyValue].append(fact[value1])
            dictSecond[keyValue].append(fact[value2])
        else:
            dictFirst[fact[key]] = [fact[value1]]
            dictSecond[fact[key]] = [fact[value2]]
    return dictFirst, dictSecond


def formateApi(apiData, key, values):
    ''' Create to formate API'''
    returnDict = {}
    for data in apiData:
        returnDict[data[key]] = {i:data[i] for i in values}
    return returnDict


def consoleLog(*msg):
    '''Print log only if debug is true'''
    if DEBUG:
        print('[+info] ', end='')
        for i in msg:
            print(i, end='')
        print()
        print()




api_urls_dict = getPlatform()

analyticRunOn = getApiData(api_urls_dict['api_url'], api_urls_dict['configuredfactory'])
analyticRunOn = [ i['factoryName'] for i in analyticRunOn if i['runIncrone']]
# consoleLog(analyticRunOn)


# factory_details{'Precima Production AB': ['from_live_factory1'], 'Leax group': ['from_live_factory2'], 'Momento AB': ['from_live_factory3'], 'scania': ['from_live_factory4']}
# factory_details_ = getApiData(api_urls_dict['api_url'], api_urls_dict['factory_url'])
# factory_details = create_dict(factory_details_, 'factoryName', 'factoryId') #==factory_name_to_id
# consoleLog('factory_details', factory_details)

# source_credentials{'Precima Production AB': {'dbIp': 'localhost', 'dbuser': 'root', 'dbPassword': 'Danish@44'}}
# source_factory_table{'Precima Production AB': ['beta_logimagecolor']}
source_data = getApiData(api_urls_dict['api_url'], api_urls_dict['source_manager_url'])
source_credentials = formateApi(source_data,'logName', ['dbIp','dbuser','dbPassword', 'dbName' ])


load_data_= getApiData(api_urls_dict['api_url'], api_urls_dict['loadmanager'])
load_data = formateApi(load_data_, 'sourceFactory', ['loadTable','loadHostName', 'loadUserName', 'loadPassword', 'loadDatabaseName', 'loadPortNumber', 'CSVServerpath'])
# print('load_data : ', load_data)



job_data = getApiData(api_urls_dict['api_url'], api_urls_dict['job_manager_url'])
# dict_job_fact_machine, dict_job_fact_lut = create_2_dict(job_data,'factoryName','source','lookupTable')



MtConnectReason = {
    "2384 CYCLE START ERROR BY DOOR ENABLE KEY SWITCH ON": "3",
    "SPLASH GUARD, DOOR OPENED / OPERATOR'S DOOR OPENED": "3",
    "2192 TOOL WEAR WARNING ALARM": "2",
    "RETURN TO REFERENCE POINT IN MANUAL MODE": "3",
    "2170 TOOL LIFE COUNT END ALARM": "2",
    "PROGRAM RESTART COMMAND ERROR": "3",
    "2116 TOOL FIX CHECK SWITCH ALARM": "2",
    "EMG. BUTTON OR AXES EMERGENCY STOP": "3",
    "2160 LUBRICATION LEVEL LOW DOWN ALARM": "1",
    "TOOL BROKEN ALARM (TOOL MONITOR SYSTEM)": "2",
    "2224 REFERENCE RETURN COMMANDED AT REFERENCE POSITION": "3",
    "2360 CHUCK UNCLAMP STATUS": "3",
    "2204 FEEDRATE OVERRIDE 0 %": "3",
    "2222 LUBRICATION OIL LEVEL LOW": "1",
    "BAR FEEDER ALARM": "5",
    "2162 PARTS COUNT END ALARM": "5",
    "FEEDHOLD PUSH BUTTON IS PRESSED": "3",
    "2363 TURRET SERVO UNIT BATTERY LOW": "1",
    "2112 WORK EJECTOR OPERATION ERROR": "1",
    "PARTS UNLOADER COMMAND OVERTIME": "3",
    "PROGRAM RESTART COMMAND ERRORZ": "3",
    "2217 RETURN TO REF. POINT FOR Y-AXIS": "3",
    "RETURN TO REF. POINT IN MANUAL MODE": "3",
    "2119 TURRET INDEX OVERTIME": "1",
    "INTERFERENCE ALARM.(Z & B-AXIS)": "3",
    "2204 FEEDRATE OVERRIDE 0%":"3",
    }

SWEDERN_TIMEZONE = 'Europe/Stockholm'
INDIA_TIMEZONE = 'Asia/Kolkata'
FACTORY_VS_TIMEZONE = {
    'r_nytt_factory12':INDIA_TIMEZONE,
    'r_nytt_factory13':INDIA_TIMEZONE,

}
