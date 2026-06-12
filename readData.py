''' 
    readData : is Used to Read tables from server and store into 
    local database
'''
import argparse
import os
import time
import pandas as pd
from sqlalchemy import create_engine
import numpy as np
from v3code.confige import main as C
from v3code import functions as F
from v3code.DBhelper import main as D
from v3code.timeZoneHelper import main as T


# os.nice(19) #change process priority available value is -20 to +19 low value hight priority

startTime = time.time() #To track the execution time of the script



# Get factory name from command line
# construct the argument parse
ap = argparse.ArgumentParser()
ap.add_argument("-f", "--factory_name", required=True, help='Name of factories coma separated ex.  "Precima Production AB, Momento AB"')
args = vars(ap.parse_args())


# factoryNames ['Precima Production AB', ' Momento AB']
factory = args['factory_name'].strip()
database = C.source_credentials[factory]['dbName']
procTime = T.getCurruntTime(database)
F.consoleLog('Running read data script on factory ', factory, db= database,tim=procTime,fm='ReadData',level='Info')



def checkBetalog(localDb1,engineSource1):
    '''  Check the last logId in the local database and update it with new entries from the source engine.

        Parameters:
        - localDb1: Local machine database engine.
        - engineSource1: The source engine from which to retrieve new log entries.

        Returns:
        None

        The function checks the last logId in the specified local database (`localDb1`) and retrieves
         new log entries from the source engine (`engineSource1`) with logId greater than the local last logId. 
         It then appends these entries to the local database.

        Note:
        - This function relies on the `readTableFromDb` andD`storeTableToDb` functions for reading and storing data in databases.
        - The logId, light status, original time, and machine column are expected columns in the database tables, 
          and the column names are specified using constants from module `C`.
        - If there are no log entries in the local database, it initializes the last logId to 0.'''

    localLastId = D.readTableFromDb(localDb1, queryString=f'''SELECT {C.IDLOG} FROM {C.BETALOGNAME}  ORDER BY `{C.BETALOGNAME}`.`{C.IDLOG}` DESC limit 1''')
    if isinstance(localLastId, str):
        lastlogid = 0
    else:
        if localLastId.empty:
            lastlogid = 0
        else:
            lastlogid = localLastId.iloc[0,0]


    betalogcolumns = C.IDLOG+' , '+ C.LIGHTSTATUS+' , '+  C.TIMEORIGINAL+' , '+  C.BETALOGMACHINECOL
    betalog = D.readTableFromDb(engineSource1, queryString=f'SELECT {betalogcolumns} FROM {C.BETALOGNAME} WHERE {C.IDLOG } > {str(lastlogid)}')
    D.storeTableToDb(betalog, C.BETALOGNAME , localDb1, ifExists='append')
    # F.consoleLog(f'Local database have logId all above {lastlogid}')

def readAndWrite(localDb1,engineSource1, tableName):
    '''Read a table from the specified source engine and write it to the local database.

        Parameters:
        - localDb1 : Local machine database engine.
        - engineSource1 : The source engine from which to read the table.
        - tableName (str): The name of the table to read from the source engine and write to the local database.

        Returns:
        None

        The function reads the specified table (`tableName`) from the source engine (`engineSource1`) and writes it to the local database (`localDb1`) using the `D.readTableFromDb` and `D.storeTableToDb` functions.
    Note:
        - This function assumes the existence of theD`readTableFromDb` andD`storeTableToDb` functions for reading and storing data in databases.
        - The table name is a required parameter, and it is expected that the table structure is consistent between the source engine and the local database.
        - Adjust the example usage with appropriate database, engine, and table names.
    
    '''
    print(f'running read and write for {tableName}')
    tableDF1 = D.readTableFromDb(engineSource1, tableName=tableName)
    D.storeTableToDb(tableDF1, tableName , localDb1)



def writeIncriamentalTable(localDb1, engineSource1,tableName,uniqeCol,columns ):
    ''' Incrementally update a table in the local database from a source engine.

        Parameters:
        - localDb1 : Local machine database engine.
        - engineSource1 : The source engine from which to retrieve new entries for the table.
        - tableName (str): The name of the table to be incrementally updated.
        - uniqueCol (str): The name of the column containing unique identifiers (e.g., primary key).
        - columns (str): The columns to retrieve from the source engine and update in the local table, column name seprated by coma.

        Returns:
        None

        The function checks the last value in the specified unique column (`uniqueCol`) in the local table (`tableName`) and 
        retrieves new entries from the source engine (`engineSource1`) with values greater than the local last value.
        It then appends these entries to the local table using the `D.readTableFromDb` and `D.storeTableToDb` functions.

        Note:
        - This function relies on the `D.readTableFromDb` and `D.storeTableToDb` functions for reading and storing data in databases.
        - The unique column is used to determine the incremental update, and the column names are specified using the `columns` parameter.
        - If there are no entries in the local table, it initializes the last value to 0.

    '''
    localLastId = D.readTableFromDb(localDb1, queryString=f'''SELECT {uniqeCol} FROM {tableName}  ORDER BY `{tableName}`.`{uniqeCol}` DESC limit 1''')
    if isinstance(localLastId, str):
        lastlogid = 0
    else:
        if localLastId.empty:
            lastlogid = 0
        else:
            lastlogid = localLastId.iloc[0,0]

    betalog = D.readTableFromDb(engineSource1, queryString=f'SELECT {columns} FROM {tableName} WHERE {uniqeCol } > {str(lastlogid)}')
    D.storeTableToDb(betalog, tableName , localDb1, ifExists='append')

def createDuplicateMtIoLogs(engine):
    ''' Create tables mtConnectProduction and virtualMachineLogProduction. 
        These table contain data from mtConnect and virtualMachineLog which are belog to production time of this machine.

        Parameters:
        - engine : The engine where the duplicate tables will be created.

        Returns:
        None

        This function creates duplicate tables for mtConnectProduction and virtualMachineLogProduction in the specified
         database engine. It copies data from the original tables (mtConnect and virtualMachineLog) and filters the entries
          based on the machineStatusLog to ensure data consistency.

        Note:
        - The function uses the `D.runQuery` function to execute SQL queries for creating tables and the `D.readTableFromDb` and `D.storeTableToDb` functions for reading and storing data in databases.
        - The duplicate tables are mtConnectProduction and virtualMachineLogProduction, and their structures are defined in the function.
        - The function retrieves the last logId from the original tables, reads new data from that logId, and filters the entries based on machineStatusLog before storing them in the duplicate tables.
    '''
    D.runQuery(engine,['''CREATE TABLE IF NOT EXISTS `virtualMachineLogProduction` (
                    `logId` int(11) NOT NULL AUTO_INCREMENT,
                    `IOName` varchar(255) NOT NULL,
                    `addedTime` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    `signalType` enum('0','1') NOT NULL,
                    `parts` int(11) NOT NULL,
                    `duration` varchar(255) NOT NULL DEFAULT '0',
                    `originalTime` datetime DEFAULT NULL COMMENT 'originalTime form data',
                    `machineId` varchar(45) DEFAULT NULL,
                    PRIMARY KEY (`logId`),
                    KEY `IDX_IONAME` (`IOName`),
                    KEY `IDX_MachineID_SignalType_OrigTime` (`machineId`,`signalType`,`originalTime`)
                    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;'''])

    D.runQuery(engine,['''
                                CREATE TABLE IF NOT EXISTS `mtConnectProduction` (`mtConnectId` int(11) NOT NULL AUTO_INCREMENT COMMENT 'unique identify ',
                                `machineId` int(11) DEFAULT NULL COMMENT 'machine id',
                                `State` longtext COMMENT 'State',
                                `Partcount` varchar(256) DEFAULT NULL COMMENT 'Partcount',
                                `ControllerMode` varchar(256) DEFAULT NULL COMMENT 'ControllerMode',
                                `RotatoryLoad` varchar(256) DEFAULT NULL COMMENT 'RotatoryLoad',
                                `PathFeedrate` varchar(256) DEFAULT NULL COMMENT 'PathFeedrate',
                                `RotatoryActVelo` varchar(256) DEFAULT NULL COMMENT 'RotatoryActVelo',
                                `RotatoryOverrideVelo` varchar(256) DEFAULT NULL COMMENT 'RotatoryOverrideVelo',
                                `Xload` varchar(256) DEFAULT NULL COMMENT 'Xload',
                                `Yload` varchar(256) DEFAULT NULL COMMENT 'Yload',
                                `Zload` varchar(256) DEFAULT NULL COMMENT 'Zload',
                                `addedTime` datetime DEFAULT NULL,
                                `originalTime` datetime DEFAULT NULL,
                                `EmergencyStop` longtext,
                                `PathPosition` varchar(255) DEFAULT NULL,
                                `toolid` varchar(255) DEFAULT NULL,
                                `line` varchar(255) DEFAULT NULL,
                                PRIMARY KEY (`mtConnectId`),
                                KEY `machineId` (`machineId`,`Partcount`)
                                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;'''])


    # check last log id stored in duplicate table
    mTLog = D.readTableFromDb(engine, queryString='''SELECT * FROM `mtConnectProduction` ORDER BY mtConnectId DESC LIMIT 1''')
    F.consoleLog('mTLog last entry in mtconnect production table ',mTLog,db=database,tim=procTime,fm='ReadData',level='Info')
    mlastLogId = 0
    if not mTLog.empty:
        mlastLogId = mTLog['mtConnectId'].max()
    # read new data from last log id
    newMtable = D.readTableFromDb(engine, queryString=f'''SELECT * FROM `mtConnect` where mtConnectId >{mlastLogId}''')
    for amachineId,amachineData in newMtable.groupby('machineId'):


        minimumTimeInNewEntryes = amachineData['originalTime'].min()
        machineStatusLogData = D.readTableFromDb(engine, queryString=f'''
                (SELECT * FROM machineStatusLog where machineId = {amachineId} and originalTime >=  '{minimumTimeInNewEntryes}'  )
                    union 
                (SELECT * FROM machineStatusLog where machineId = {amachineId} and originalTime <  '{minimumTimeInNewEntryes}' order by originalTime desc limit 1)
                ''')
        machineStatusLogData = machineStatusLogData.sort_values(['originalTime'], ascending=[True])
        machineStatusLogData['endTime'] = machineStatusLogData['originalTime'].shift(-1)
        F.consoleLog('machineStatus Log are ', machineStatusLogData, mId= amachineId,db=database,fm='ReadData',level='Info')


        if machineStatusLogData.empty:

            D.storeTableToDb(amachineData,'mtConnectProduction',engine,ifExists='append' )
        else:
            amachineData['remove'] = 1
            for i in range(len(machineStatusLogData)):
                row = machineStatusLogData.iloc[i]
                if row['machineStatus']=='0': #if production time
                    # if isinstance(row['endTime'], pd._libs.tslibs.nattype.NaTType):
                    if pd.isna(row['endTime']):
                        amachineData['remove'] = np.where( (amachineData['originalTime']>row['originalTime']), 0,amachineData['remove'] )
                    else:
                        amachineData['remove'] = np.where( ((amachineData['originalTime']>row['originalTime']) & (amachineData['originalTime']<row['endTime'])   ), 0,amachineData['remove'] )
            amachineData= amachineData[amachineData['remove']==0]
            amachineData.drop('remove', axis=1, inplace=True)
            D.storeTableToDb(amachineData,'mtConnectProduction',engine,ifExists='append' )
        print(minimumTimeInNewEntryes)
        print(machineStatusLogData)
        print(amachineId)
        print(amachineData)







    vLog = D.readTableFromDb(engine, queryString='''SELECT * FROM `virtualMachineLogProduction` ORDER BY logId DESC LIMIT 1''')
    F.consoleLog('last entry in virtualProduction table',vLog,db=database,tim=procTime,fm='ReadData',level='Info')
    vlastLogId = 0
    if not vLog.empty:
        vlastLogId = vLog['logId'].max()

    # read new data from last log id
    newVtable = D.readTableFromDb(engine, queryString=f'''SELECT * FROM `virtualMachineLog` where logId >{vlastLogId}''')
    for amachineId,vmachineData in newVtable.groupby('machineId'):


        minimumTimeInNewEntryes = vmachineData['originalTime'].min()
        machineStatusLogData = D.readTableFromDb(engine, queryString=f'''
                (SELECT * FROM machineStatusLog where machineId = {amachineId} and originalTime >=  '{minimumTimeInNewEntryes}'  )
                    union 
                (SELECT * FROM machineStatusLog where machineId = {amachineId} and originalTime <  '{minimumTimeInNewEntryes}' order by originalTime desc limit 1)
                ''')
        machineStatusLogData = machineStatusLogData.sort_values(['originalTime'], ascending=[True])
        machineStatusLogData['endTime'] = machineStatusLogData['originalTime'].shift(-1)
        F.consoleLog('machineStatus Log are ', machineStatusLogData, mId= amachineId,db=database, tim=procTime,fm='ReadData',level='Info')


        if machineStatusLogData.empty:

            D.storeTableToDb(vmachineData,'virtualMachineLogProduction',engine,ifExists='append' )
        else:
            vmachineData['remove'] = 1
            for i in range(len(machineStatusLogData)):
                row = machineStatusLogData.iloc[i]
                if row['machineStatus']=='0': #if production time
                    # if isinstance(row['endTime'], pd._libs.tslibs.nattype.NaTType):
                    if pd.isna(row['endTime']):
                        vmachineData['remove'] = np.where( (vmachineData['originalTime']>row['originalTime']), 0,vmachineData['remove'] )
                    else:
                        vmachineData['remove'] = np.where( ((vmachineData['originalTime']>row['originalTime']) & (vmachineData['originalTime']<row['endTime'])   ), 0,vmachineData['remove'] )
            vmachineData= vmachineData[vmachineData['remove']==0]
            vmachineData.drop('remove', axis=1, inplace=True)
            D.storeTableToDb(vmachineData,'virtualMachineLogProduction',engine,ifExists='append' )
        print(minimumTimeInNewEntryes)
        print(machineStatusLogData)
        print(amachineId)
        print(vmachineData)


# reading confugration
database = C.source_credentials[factory]['dbName']
sourceIp = C.source_credentials[factory]['dbIp']

# connection with database
engineSource = D.connectSource(factory, database)
localDb=create_engine(f'sqlite:///Database/{sourceIp}_{database}_DB.db')
try:
    WAIT_TIME = 5
    TOTAL_WAIT = 0
    # create a folder to indicate the process is running / if the process is running don't process
    while os.path.exists(f'runningFactory/{factory}_readData'):
        F.consoleLog(f'previous process is running on factory {factory}_readData waiting 1 sec total waittime {TOTAL_WAIT}', db= database,tim=procTime, err=True,fm='ReadData',level='Warning')
        time.sleep(1)
        TOTAL_WAIT=TOTAL_WAIT+1
        if TOTAL_WAIT>WAIT_TIME:
            break
    # if TOTAL_WAIT>waitTime:
    #     F.consoleLog(f'Waited more than 5sec {factory}_readData')

    # else:
    F.consoleLog(f'created folder {factory}_readData', db= database,tim=procTime,fm='ReadData',level='Info' )
    os.mkdir(f'runningFactory/{factory}_readData') # if folder is exist it will rise error and script will get stoped, that will be fine and as expected




    # reading data from database
    checkBetalog(localDb,engineSource)
    readAndWrite(localDb,engineSource, C.MACHINETABLENAME)
    readAndWrite(localDb,engineSource, C.COLOURLOOKUPTABLENAME)
    # readAndWriteMachineStatusLog(localDb,engineSource, C.mcStateTable)
    readAndWrite(localDb,engineSource,'customMachineState')



    writeIncriamentalTable(localDb, engineSource,
                        'machinePartsLog','machinePartsLogId',
                        'machinePartsLogId, machineId,machinePartsId,machinePartsStatus,insertTime,machinePartsFinishLogId' 
                        )

    writeIncriamentalTable(localDb, engineSource,
                        'currentPartDeleteLog','logId',
                        'logId, machineId, partId, partAddedTime,partDeletedTime' 
                        )


    writeIncriamentalTable(localDb, engineSource,
                        'virtualMachineLog','logId',
                        'logId, IOName, addedTime, signalType,originalTime, machineId' 
                        )

    writeIncriamentalTable(localDb, engineSource,
                        'mtConnect','mtConnectId',
                        'mtConnectId, machineId, State, Partcount,ControllerMode,addedTime,originalTime,EmergencyStop' 
                        )

    writeIncriamentalTable(localDb, engineSource,
                        'machinePartsFinish','machinePartsFinishLogId',
                        'machinePartsFinishLogId, machineId, machinePartsId,insertTime' 
                        )

    # 'DROP TABLE IF EXISTS partAnalyticsLastTime',
    D.runQuery(localDb, [ '''CREATE TABLE IF NOT EXISTS  "partAnalyticsLastTimeUpdated" (
        "id"	INTEGER UNIQUE,
        "machineId" BIGINT UNIQUE, 
        "lastAnalyticsTime" DATETIME,
        PRIMARY KEY("id" AUTOINCREMENT)
    )'''])

    # D.runQuery(localDb, [f'''DROP TABLE statetablelastlogid;'''])
    D.runQuery(localDb, [ '''CREATE TABLE IF NOT EXISTS  "statetablelastlogid" (
	"machineId"	INTEGER NOT NULL UNIQUE,
	"lastLogId"	INTEGER,
	PRIMARY KEY("machineId"));'''])

    createDuplicateMtIoLogs(engineSource)


    # store empty dataframe
    # loadTable = C.load_data[factory]['loadTable']
    # TableDF = F.readTableFromDb(engineSource, queryString=f'SELECT * FROM `{loadTable}` LIMIT 0') #take structure of load table
    # D.storeTableToDb(TableDF, loadTable , localDb)

    os.rmdir(f'runningFactory/{factory}_readData') #remove folder only if processed sucsessfully
except Exception as e:
    F.consoleLog('error while running read data table script ', e, db=database, err=True,fm='ReadData',level='Error')
finally:
    # Final cleanup, disconnect from server
    engineSource.dispose()
    localDb.dispose()

    F.consoleLog("__Read data script completed in  "+ str(database) + " in "+ str(time.time() - startTime)+ ' seconds  ___', db=database,tim=procTime,fm='ReadData',level='Info')
