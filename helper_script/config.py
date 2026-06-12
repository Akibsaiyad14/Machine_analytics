
import json
import platform
from urllib.request import urlopen
from sqlalchemy import create_engine
import pandas as pd


debug = True

# if True : analytics will run only on machine id specified in runFor
runForSpecificMachine=False
runFor = [1,2]
resetAnalytics =False
resetAnalyticsForDb = 'r_nytt_factory5'
resetAnalyticsForMachineId = [18]
date = 1
month = 8
year = 2020

shallowDebug = True
nodataReson = ["NoDataRestart","NoDataStacklight","NoInternet","NoDataHome","NoDataForceFully","NoDataOS","NoDataError","NoDataServer", "NoDataDatabaseDown"]


# prelime = 'DCPRELIME'
# prelimClean = 'DCPRELIMCLEAN'
# prec = 'DCPREC'
# final = 'DCFINAL'
# state = 'DCSTATUS'


prelime = 'prelime'
prelimClean = 'prelimClean'
prec = 'precd'
final = 'final'
state = 'State'

addsecond = 3600
removeNodataBelow = 30 #defult cleaner to remove nodata below specified seconds

# hardcoded fiels in analytics

# lookup table name
colourLookupTableName = 'machineStateColorLookup'

# hourtable
hourTableMcId = 'machineId'
# hourTableMcId = 'machine_id'

# betadetection log table
betaLogName='betaDetectionLog'        #table
# savename = 'BetalogWithState'
savename = betaLogName[:1].upper() + betaLogName[1:]
timeOriginal='originalTime'           #table
idLog='logId'                         #table
lightStatus='color'                   #table
betaLogMachineCol='machineId'         # name of machine id column in betalog table
valueInBetalog = 'nodata'             # nodata value in betalog

# lookup table
lutMachineCol = 'machineId'           # name of column in lut table
lutState = 'machineStateVal'          # name of column in lut table
lutStateGroup = 'machineStateGrp'     # name of column in lut table
lutAclrId = 'aclrId'                  # name of column in lut table
lutNodata = 'nodet'                   # value of nodata entry

# machine table
machineTableName = 'machine'          # name of table contain list of machine and is deleted status
mcMachineId = 'machineId'             # name of column in machine table
mcMachineName = 'machineName'             # name of column in machine table
mcIsDeleted = 'isDeleted'             # name of column in machine table
mcLight = 'machineLight'              # name of column in machine table

# betalogstatus table
mcStateTable = 'machineStatusLog'     # name of table production and no production state
stMcId = 'machineId'                  # name of column in machineStatusLog table
stLogid = 'logId'                     # name of column in machineStatusLog table
stTime = 'originalTime'                 # name of column in machineStatusLog table
stStatus = 'machineStatus'                 # name of column in machineStatusLog table

# create state tables of given lable only
createStateTableOf = ['waiting','stopped']

# just for developer job
analyticsLutTable = 'analyticsColourLookup'
colourIdToName = {1:'Red', 2:'Yellow', 3:'Green',4:'Blue', 5:'White'} # hardcoded this dictonary to avoid reading color table in main database

ProStateToCode =  { "Production":"0","No-Production":"2","Setup":"1", 'Any':'Any'}
satateToState = {"Running":"running", "Waiting":"waiting", "Stopped":"stopped","NoDetection":"nodet", "Off":"off", "Any":"Any"}


mtconnectState ={'ACTIVE':'running', 'INTERRUPTED': 'waiting', 'INTERRUPTED':'waiting', 'STOPPED':'stopped', 'READY':'waiting'}
ioState = {'1':'running', '0':'stopped'}


# ################################################################################################
# ##########################  Data controller confugration #########################################
# ################################################################################################

