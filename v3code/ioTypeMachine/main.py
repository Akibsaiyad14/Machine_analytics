""" Main Module for IO type Machine
"""


import time
import pandas as pd
from v3code.confige import main as C
from v3code import functions as F
from v3code.DBhelper import main as D
from v3code.ioTypeMachine import helper as H


def processIoMac(factory,
                 database,
                 machineId,
                 machineTable,
                 graphDataTable,
                 engineSource,
                 engineLoad,
                 localMachineDb,
                 machineIdToName, machineDeleted,
                 procTime,customMachineState,
                 machineType,
                 socket,analyticsConfig):
    """
    Process Io machine data, update analytics, and perform necessary actions.

    Parameters:
    - factory : Factory name.
    - database : Name of the database.
    - machineId : Identifier for the machine.
    - machineTable (DataFrame): DataFrame containing machine information.
    - graphDataTable (DataFrame): DataFrame containing graph data.
    - engineSource : Engine for the source database.
    - engineLoad : Engine for the load database.
    - localMachineDb : Engine for the local machine database.
    - machineIdToName : Dictionary mapping machine IDs to their names.
    - machineDeleted : Dictionary indicating whether a machine is deleted.
    - procTime : Processing time.
    - customMachineState (DataFrame): DataFrame containing custom machine states.
    - machineType (str): Type of the machine.
    - socket : Socket object for communication.
    - analyticsConfig : Dictionary containing analytics configuration.

    Returns:
    - dict: Dictionary containing information about the processing.
    """


    F.consoleLog('processing Io machine Id',machineId, 'current  time is ', procTime,mId=machineId, db=database,tim=procTime,fm='main',level='Info')

    updateGraphData = False # this we need to use whene we have no-internet or reset analytics case
    isToSendMail = False
    monitorLogs =  dict(zip(machineTable[C.MCMACHINEID], machineTable['monitorLogs']))[machineId]

    msummry = {}
    loadTableName = C.load_data[factory]['loadTable']

    # get machine id from machine name
    machineName = machineIdToName[machineId]

    F.consoleLog(machineId,machineName,mId=machineId, db=database,tim=procTime,fm='main',level='Info')


    # if machine is deleted stop execution
    if not machineDeleted[machineId]:
        F.consoleLog(machineId, 'is deleted ',mId=machineId, db=database,tim=procTime,fm='main',level='Warning')
        msummry['msg'] = 'Machine is deleted'
        return {'msg': str(machineName)+' is deleted' },graphDataTable


    updateGraphData = F.resetAnalyticsIfConfigured(analyticsConfig,machineId,database,loadTableName,localMachineDb,engineSource,procTime,updateGraphData)


    # if C.resetAnalytics:
    #     if C.resetAnalyticsForDb==database and machineId in C.resetAnalyticsForMachineId:
    #         F.consoleLog(f'reset analytics for {database} and machineId {machineId} from {C.date}:{C.month}:{C.year} ')
    #         resetAnalyticsUpto(machineId, loadTableName,localDb, C.date, C.month, C.year)
    #         updateGraphData = True




    # reading related tables
    prelimQury = 'SELECT * FROM "'+str(machineId) + C.PRELIME + C.SAVENAME+'" ORDER BY '+C.IDLOG+' DESC LIMIT 1'
    prelim = D.readTableFromDb(localMachineDb, queryString=prelimQury)

    # get all configuration of given machine
    F.consoleLog('call getLastLogIdFromPrelimTable',mId=machineId, db=database,tim=procTime,fm='main',level='Info')
    lastlogId, maxLogTime, lastColour = F.getLastLogIdFromPrelimTable(machineId,database,prelim,procTime)
    F.consoleLog('got ',  lastlogId, maxLogTime, lastColour, machineId, database,mId=machineId, db=database,tim=procTime,fm='main',level='Info')


    prelimCleanQury = f"SELECT * from `{machineId}{C.PRELIMCLEAN}{C.SAVENAME}` ORDER BY noriginalTime DESC , logId DESC LIMIT 1"
    # prelimCleanQury = f"SELECT * from `{machineId}{C.prelimClean}{C.savename}` WHERE nextStateId IS NULL  ORDER BY originalTime DESC LIMIT 1"
    prelimClean = D.readTableFromDb(localMachineDb, queryString=prelimCleanQury)
    print('prelimClean',  prelimClean)

    # read last entry from prelim clean
    if not isinstance(prelimClean, str):
        if prelimClean.empty:
            prelimCleanQury = f"SELECT * from `{machineId}{C.PRELIMCLEAN}{C.SAVENAME}` ORDER BY originalTime DESC , logId DESC LIMIT 1"
            prelimClean = D.readTableFromDb(localMachineDb, queryString=prelimCleanQury)


    F.consoleLog('call getLastAnalyticsTimeFromPrelimclean',mId=machineId, db=database,tim=procTime,fm='main',level='Info')
    # reading data from prelim clean table
    lastAnalyticsTime, lastStatus = F.getLastAnalyticsTimeFromPrelimclean(machineId,database,prelimClean,procTime)
    F.consoleLog('got ',  lastAnalyticsTime, lastStatus,mId=machineId, db=database,tim=procTime,fm='main',level='Info')
    if not isinstance(lastAnalyticsTime, str):
        if lastAnalyticsTime>procTime:
            F.consoleLog('lastAnalyticsTime grater than current  time continue ',mId=machineId, db=database,tim=procTime,fm='main',level='Info')
            return {'msg': 'lastAnalyticsTime grater than current  time continue ' , 'NumOfEntryInBetalogBeforeCleaner' : 0, "NumOfEntryInBetalogAfterCleaner":0, 'hourtableRows':0 }


    # check for new job if new job is created than reset analytics for this machine
    jobForThisMachine = [job for job in C.job_data if job["factoryName"]==factory and machineName in job['source']]
    F.checkForNewJobUpdate(lastAnalyticsTime, jobForThisMachine,machineId,database,procTime)

    # io machine can not have job from DC
    # if isanyNewJob:
    #     resetAnalyticsFor(machineId,loadTableName,localDb)
    #     lastlogId=0

    statelog,updateGraphData = F.readStatelog(localMachineDb ,engineSource,procTime ,lastAnalyticsTime, machineId,loadTableName,updateGraphData)
    print('statelog  ', statelog)
    if isinstance(prelimClean, str) and lastlogId != 0:
        try:
            with localMachineDb.connect() as con:
                con.execute(f'DROP TABLE IF EXISTS "{str(machineId)}{C.PRELIME}{C.SAVENAME}";')
        except Exception as e:
            F.consoleLog('fail to drop prelim table', e,mId=machineId, db=database,tim=procTime,err=True,fm='main',level='Error')
        lastlogId=0

    if not isinstance(prelimClean, str):
        if prelimClean.empty and lastlogId != 0:
            try:
                with localMachineDb.connect() as con:
                    con.execute(f'DROP TABLE IF EXISTS "{str(machineId)}{C.PRELIME}{C.SAVENAME}";')
            except Exception as e:
                F.consoleLog('fail to drop prelim table', e,mId=machineId, db=database,tim=procTime,err=True,fm='main',level='Error')
            lastlogId=0


    # Reading betalog table
    F.consoleLog('call readBetalogTable',mId=machineId, db=database,tim=procTime,fm='main',level='Info')
    # because of recurrsion in read virtual log we will get isnoInternet false always, so
    # we need to reinitialize all veriable and read again
    betaLog,isThereAnyNointernetEntry,updateGraphData = H.readvirtualLog(machineId,database ,lastlogId, maxLogTime,lastAnalyticsTime, engineSource,localMachineDb, procTime,loadTableName,updateGraphData)
    F.consoleLog("betaLog ", betaLog,isThereAnyNointernetEntry,mId=machineId, db=database,tim=procTime,fm='main',level='Info')
    if betaLog.empty:
        isToSendMail = True


    # data will get updated by readBetalogTable so we need to initialize
    # re initialize all variables
    prelimQury = 'SELECT * FROM "'+str(machineId) + C.PRELIME + C.SAVENAME+'" ORDER BY '+C.IDLOG+' DESC LIMIT 1'
    prelim = D.readTableFromDb(localMachineDb, queryString=prelimQury)

    # get all configuration of given machine
    lastlogId, maxLogTime, lastColour = F.getLastLogIdFromPrelimTable(machineId,database,prelim,procTime)


    prelimCleanQury = f"SELECT * from `{machineId}{C.PRELIMCLEAN}{C.SAVENAME}` ORDER BY noriginalTime DESC , logId DESC LIMIT 1"
    prelimClean = D.readTableFromDb(localMachineDb, queryString=prelimCleanQury)
    if not isinstance(prelimClean, str):
        if prelimClean.empty:
            prelimCleanQury = f"SELECT * from `{machineId}{C.PRELIMCLEAN}{C.SAVENAME}` ORDER BY originalTime DESC , logId DESC  LIMIT 1"
            prelimClean = D.readTableFromDb(localMachineDb, queryString=prelimCleanQury)



    lastAnalyticsTime, lastStatus = F.getLastAnalyticsTimeFromPrelimclean(machineId,database,prelimClean,procTime)
    betaLog,isThereAnyNointernetEntry,updateGraphData = H.readvirtualLog(machineId, database,lastlogId, maxLogTime,lastAnalyticsTime, engineSource,localMachineDb, procTime,loadTableName,updateGraphData)
    # done initialize


    # store prelim table in veriable
    dfToAppendInPelim = betaLog[[C.IDLOG, C.LIGHTSTATUS,  C.TIMEORIGINAL, C.BETALOGMACHINECOL]]
    betaLog['secured'] = 0
    if not isinstance(prelimClean, str):
        if not prelimClean.empty :
            prelimClean['nOriginalTime'] = pd.to_datetime(prelimClean['nOriginalTime'])
            # get data of last row in prelim clean ( tempory veriable named very short)
            a = prelimClean.loc[0,'logId']
            b = prelimClean.loc[0,'color']
            c = prelimClean.loc[0,'nOriginalTime']
            betaLog['secured'] = 0
            if betaLog.empty:
                df2 = pd.DataFrame([[a,b,c, machineId,1]], columns=['logId', 'color', 'originalTime', 'machineId','secured'])
                betaLog = pd.concat([betaLog, df2])
                betaLog.reset_index( drop=True, inplace=True)
            else:
                if c < betaLog[C.TIMEORIGINAL].min():
                    df2 = pd.DataFrame([[a,b,c, machineId,1]], columns=['logId', 'color', 'originalTime', 'machineId','secured'])
                    betaLog = pd.concat([betaLog, df2])
                    betaLog.reset_index( drop=True, inplace=True)




    # status log for this machine
    mcStatelog = statelog[statelog[C.STMCID]==machineId]
    if not isinstance(lastAnalyticsTime, str) and lastlogId!=0:
        mcStatelog = mcStatelog[mcStatelog[C.STTIME]>=lastAnalyticsTime]

    if isToSendMail: # if no entry in betalog check below logic
        if mcStatelog.empty:
            if lastStatus == '0': # no entry in status log and betalog and machine is in production so, send mail
                isToSendMail = True
            else:
                isToSendMail = False
        else: # no entry in and betalog but there is entry in status log don't send mail
            isToSendMail = False


    # short entry according to original time column
    betaLog[C.TIMEORIGINAL] = pd.to_datetime(betaLog[C.TIMEORIGINAL])
    betaLog = betaLog.sort_values([C.TIMEORIGINAL, C.IDLOG], ascending=[True, True])



    #remove duplicates ( this id removed )


    # concate betalog with machine status log
    betaLog = F.concateBetalogStatusLog(betaLog,mcStatelog, lastColour,lastStatus)
    # F.consoleLog("betaLog after concate with status log", betaLog,mId=machineId, db=database,tim=procTime,fm='main')

    if betaLog.empty:
        F.consoleLog('Betalog in empty',mId=machineId, db=database,tim=procTime,fm='main',level='Info')
        return {'msg': 'Betalog in empty' , 'NumOfEntryInBetalogBeforeCleaner' : 0, "NumOfEntryInBetalogAfterCleaner":0, 'hourtableRows':0 }

    betaLog['state'] =  betaLog[C.LIGHTSTATUS].map(C.IOSTATE).fillna(C.LUTNODATA)



    betaLog = betaLog.sort_values([C.TIMEORIGINAL], ascending=[True])
    betaLog['nOriginalTime'] = pd.to_datetime(betaLog[C.TIMEORIGINAL].shift(-1))
    betaLog['nOriginalTime'] = betaLog['nOriginalTime'].fillna(pd.to_datetime(procTime.strftime("%Y-%m-%d %H:%M:%S")))
    betaLog['timeDiff'] = (betaLog['nOriginalTime'] - betaLog[C.TIMEORIGINAL]).dt.total_seconds()  # timediff column to know seconds spent in this logid seconds

    # this is commented because at start we don't have no-dection in io and mt connect
    # after december 2022 we have added no-dection in mt connect machine but here no-internet is showned as no-dection
    # betaLog = removeNodataBelow30(betaLog,procTime)
    betaLog.drop(['secured'], axis=1,inplace=True)


    betaLog = betaLog.sort_values([C.TIMEORIGINAL], ascending=[True])



    betaLog['nOriginalTime'] = pd.to_datetime(betaLog[C.TIMEORIGINAL].shift(-1))
    betaLog['nOriginalTime'] = betaLog['nOriginalTime'].fillna(pd.to_datetime(procTime.strftime("%Y-%m-%d %H:%M:%S")))

    betaLog['tempIndex'] = betaLog.index
    #betaLog = splitHourly(C.timeOriginal, 'nOriginalTime', betaLog, 'tempIndex')

    startTimeSplit = time.time()
    F.consoleLog('started split hourly',mId=machineId, db=database,tim=procTime,fm='main',level='Info')
    betaLog = F.splitHourlyNew(C.TIMEORIGINAL, 'nOriginalTime', betaLog)
    F.consoleLog('ended split hourly new',time.time() - startTimeSplit,mId=machineId, db=database,tim=procTime,fm='main',level='Info')

    betaLog['timeDiff'] = (betaLog['nOriginalTime'] - betaLog[C.TIMEORIGINAL]).dt.total_seconds()  # timediff column to know seconds spent in this logid seconds

    betaLog = betaLog[betaLog['timeDiff']>=0 ]
    betaLog.drop(['tempIndex' ], axis=1,errors='ignore', inplace=True)



    betaLog[C.TIMEORIGINAL] = pd.to_datetime(betaLog[C.TIMEORIGINAL])

    # create fntime column wiht json data
    betaLog['fnTime'] = betaLog[C.TIMEORIGINAL].map(str) + ',' + betaLog['nOriginalTime'].map(str) + ',' + betaLog['machineStatus'].map(str) +'_' + betaLog[C.LIGHTSTATUS].map(str) +'_' + betaLog['state'].map(str)


    betaLog['fnTime'] = betaLog.apply(lambda x: F.mainClusterTime(x['fnTime']), axis=1)  # apply clusterTime function on dataframe column with entry of format startTime_endTime
    betaLog = betaLog.dropna(axis=0, subset=['fnTime'])


    # F.consoleLog('_'*20,mId=machineId, db=database,tim=procTime,fm='main')
    # F.consoleLog(betaLog,mId=machineId, db=database,tim=procTime,fm='main')
    # F.consoleLog('_'*20,mId=machineId, db=database,tim=procTime,fm='main')

    factTable = F.giveFactTable(betaLog, machineId,database,procTime )

    isPrelimCreated = D.storeTableToDb(dfToAppendInPelim, str(machineId) + C.PRELIME + C.SAVENAME, localMachineDb, primaryKey='logId',  ifExists='append', indexBool=False)
    isPrelimCleanCreated = False
    if isPrelimCreated:
        isPrelimCleanCreated = D.storePrimilClean(betaLog, machineId,localMachineDb,database,procTime )
    if isPrelimCleanCreated and isPrelimCreated:
        D.storeTableToDb(factTable, str(machineId) +loadTableName, localMachineDb, primaryKey='No', indexBool=True, ifExists='append')
    F.appendDataInGraphDataTable(factory,database ,machineName,machineId,customMachineState, procTime,factTable,engineLoad,machineType,socket,updateGraphData,localMachineDb )
    if isToSendMail and monitorLogs=='1':
        F.sendEmail(machineId,database,procTime,C.EMAILRECIVER,
                  f'{factory} | {machineName} | No new entry in last 15 minutes ',
                  emailBody=f'<p>Machine Name : {machineName} <br> machineId : {machineId} <br> Factory  :{factory}<br> Checked at : {procTime}</p>')


    return {'msg': 'Io machine' , 'NumOfEntryInBetalogBeforeCleaner' : 0, "NumOfEntryInBetalogAfterCleaner":0, 'hourtableRows':0 }
