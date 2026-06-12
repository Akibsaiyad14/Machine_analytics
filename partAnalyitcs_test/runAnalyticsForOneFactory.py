''' this script is used to run for one factory'''
# python runAnalyticsForOneFactory.py -d r_nytt_factory1 -m 2
import time
import argparse
from sqlalchemy import create_engine
import pandas as pd
import config as C
from partAnalyitcs_test import functions_old as F
# import functions as F
from v3code.DBhelper import main as D
from v3code.socketHelper import main as S
from v3code.timeZoneHelper import main as T

# os.nice(19) #change process priority available value is -20 to +19 low-value high priority
pd.set_option('display.max_columns', 500)
startTime = time.time() #To track the execution time of the script

# procTime=datetime.datetime.utcnow() # get current time/time when analytics got run
# procTime=datetime.datetime.utcnow()+datetime.timedelta(seconds = C.addsecond)




def updateNowTime(now):
    '''
    Update currunt time to 0-15-30-45 interval
    If currunt time is 1:17:00 it will get convert to 1:15:00
    
    '''
    minute = now.minute
    if now.minute in list(range(0,15)):
        minute = 0
    elif now.minute in list(range(15,30)):
        minute = 15
    elif now.minute in list(range(30,45)):
        minute = 30
    elif now.minute in list(range(45,60)):
        minute = 45
    now = now.replace(minute=minute, second=0, microsecond = 0)
    return now




# Get factory/machine name from command line
# construct the argument parse
ap = argparse.ArgumentParser()
ap.add_argument("-d", "--database_name", required=True, help='Name of database coma separated ex.  "r_nytt_factory1, r_nytt_factory2"')
ap.add_argument("-m", "--machine_id", help='machine id ',default='all', required=False )
args = vars(ap.parse_args())

# connecting with socket
socket = S.connectSocket()

# factoryNames ['Precima Production AB', ' Momento AB']
database = args['database_name'].strip()

# get currunt time of swedern
procTime = T.getCurruntTime(database)

machineIsSpecified = args['machine_id'].split(',')
machineIsSpecified = [i.strip() for i in machineIsSpecified] #remove unnecessary space

F.consoleLogTitle('Running process on '+str(database))
# F.consoleLog('part analyitcs working directory', os.getcwd())

# connection with database
engineSource = F.makeConnection(C.USERNAME, C.PASSWORD, C.HOST, port=3306, database = database)
loadMain = F.makeConnection(C.USERNAME, C.PASSWORD, C.HOST, port=3306, database = 'r_nytt_main')
# localDb = create_engine(f'sqlite:///Database/{C.host}_{database}_DB.db')
localDb = create_engine(f'sqlite:///../Database/{C.HOST}_{database}_DB.db')


try:


    # reading table from factory
    # orderDeleted = D.readTableFromDb(engineSource, tableName=C.orderDeleteLog)
    machineTable = D.readTableFromDb(localDb, tableName=C.MACHINETABLENAME)
    # machineTable = D.readTableFromDb(localDb, queryString=f''' select `machineId`,`machineName`,`isDataGet`  from machine where isDeleted = '0' ''')
    # lookupTable = D.readTableFromDb(engineSource, queryString='SELECT * FROM ' + str(C.colourLookupTableName))
    # machinePartsFinish = D.readTableFromDb(engineSource, tableName='machinePartsFinish')
    # read analytics config table ( we are using reset Parameter only for now )
    analyticsConfig = D.readTableFromDb(loadMain, tableName= C.ANALYTICSCONFIGTABLE )
    analyticsConfig = dict(zip(analyticsConfig['Parameter'], analyticsConfig['Value']))

    # get machine ids to run analytics on
    # F.consoleLog('machine table is ', machineTable, db=database, tim=procTime)
    machineIds = list(machineTable[C.MCMACHINEID].unique())

    F.consoleLog('slected machines are ', machineIsSpecified ,db=database, tim=procTime,fm='part',level='Info')
    if machineIsSpecified != ['all']:
        machineIds = [ int(i) for i in machineIsSpecified ]

        # delete running waiting time table entrys it will get created again ,
        # delete because we don't need previous entry if order is deleted

        # we will truncate table in further process no need to do now
        # F.runQuery(engineSource, [f'''TRUNCATE TABLE {i}machineRunnignWaitingTime''' for i in machineIds])

    else:
        F.consoleLog('Currunt time is ',procTime, db=database, tim=procTime,fm='part',level='Info')
        procTime = updateNowTime(procTime)
        F.consoleLog('Currunt time is ',procTime, db=database, tim=procTime,fm='part',level='Info')




    machineIds.sort()
    F.consoleLog(machineIds, db=database, tim=procTime,fm='part',level='Info')
    F.consoleLog('Total ', len(machineIds), ' machines to process', db=database, tim=procTime,fm='part',level='Info' )
    # machineIds = [361]
    # socket = ''
    for machineId in machineIds:
        MstartTime = time.time() #To track execution time of the script
        try:
            localMachineDb = create_engine(f'sqlite:///../Database/{C.HOST}_{database}_{machineId}.db')
            F.processMachine(machineId,engineSource, procTime,localDb,localMachineDb, machineTable,database,socket,analyticsConfig)

        except Exception as e:
            import traceback
            traceback.print_exc()
            F.consoleLog('error while processing machine ',e,mId=machineId, db=database, tim=procTime,err=True,fm='part',level='Error')
        F.consoleLog("Part analytics Took "+ str(time.time() - MstartTime)+ ' seconds  to process one machine',mId=machineId, db=database, tim=procTime,fm='part',level='Info' )

except Exception as e:
    F.consoleLog('error in main thraid', e,mId=machineId, db=database,tim=procTime,err=True,fm='part',level='Error')

finally:
    # disconnect from database/socket
    S.disConnectSocket(socket)
    engineSource.dispose()
    loadMain.dispose()
    localDb.dispose()
    localMachineDb.dispose()
F.consoleLog("____  Part analytics  Process finished on "+ str(database) + " in "+ str(time.time() - startTime)+ ' seconds  ___',db=database,tim=procTime,fm='part',level='Info')
