""" Main Module for SetApp type Machine
"""

from datetime import datetime
import time
import ast
from dateutil.parser import parse
import pandas as pd
from v3code.confige import main as C
from v3code import functions as F
from v3code.setAppTypeMachine import helper as H
from v3code.setAppTypeMachine import readBetalogTable as Readbeta
from v3code.DBhelper import main as D





def processMachineid(factory, database, machineId,machineTable,lookupTable,engineSource, engineLoad,localMachineDb, machineIdToName, machineDeleted, procTime,customMachineState,machineType,socket,analyticsConfig,partsFinish):
    """
    Process data for a machine based on its ID.

    This function handles the processing of data for a specific machine identified by its unique ID. It updates relevant
    tables, performs analytics, and may send emails based on certain conditions.

    Parameters:
    - factory : The name of the factory.
    - database : The database associated with the machine.
    - machineId : The unique identifier of the machine.
    - machineTable (pd.DataFrame): Table containing information about machines.
    - lookupTable : Table used for looking up machine data.
    - engineSource : Source of the engine.
    - engineLoad : Load of the engine.
    - localMachineDb: Connection to the local machine database.
    - machineIdToName (dict): Dictionary mapping machine IDs to names.
    - machineDeleted (dict): Dictionary indicating whether a machine is deleted or not.
    - procTime : Current time for processing.
    - customMachineState: Custom state information for the machine.
    - machineType : Type of the machine.
    - socket: Socket information.
    - analyticsConfig: Configuration for analytics.
    - partsFinish: Table containing information about finished parts.

    Returns:
    dict: A dictionary containing information about the processing result.
    - 'msg': A message indicating the result of the processing.
    - 'lastlogId': The last log ID processed.
    - 'Isnewjobcreated': Boolean indicating whether a new job is created.
    - 'lastAnalyticsTime': Timestamp indicating the last time analytics were performed.
    - 'NumOfEntryInBetalogBeforeCleaner': Number of entries in the BetaLog before cleaning.
    - 'NumOfEntryInBetalogAfterCleaner': Number of entries in the BetaLog after cleaning.
    - 'hourtableRows': Number of rows in the hour table.
    - 'transformerSummery': Summary of transformer configurations (if any).
    - 'StatetransformerSummery': Summary of state transformer configurations (if any).
    - 'cleanerSummery': Summary of the cleaner's actions.
    """

    updateGraphData = False # this we need to use whene we have no-internet or reset analytics case
    isToSendMail = False
    msummry = {}
    loadTableName = C.load_data[factory]['loadTable']

    # get machine id from machine name
    machineName = machineIdToName[machineId]
    monitorLogs =  dict(zip(machineTable[C.MCMACHINEID], machineTable['monitorLogs']))[machineId]
    F.consoleLog(machineId,machineName, mId=machineId, db=database,tim=procTime,fm='main',level='Info')

    # if machine is deleted stop execution
    if not machineDeleted[machineId]:
        F.consoleLog(machineId, 'is deleted ', mId=machineId, db=database,tim=procTime,fm='main',level='Warning')
        msummry['msg'] = 'Machine is deleted'
        return {'msg': str(machineName)+' is deleted', 'NumOfEntryInBetalogBeforeCleaner' : 0, "NumOfEntryInBetalogAfterCleaner":0, 'hourtableRows':0 }


    # reset analytics if configured
    updateGraphData = F.resetAnalyticsIfConfigured(analyticsConfig,machineId,database,loadTableName,localMachineDb,engineSource,procTime,updateGraphData)











    # reading related tables
    prelimQury = 'SELECT * FROM "'+str(machineId) + C.PRELIME + C.SAVENAME+'" ORDER BY '+C.IDLOG+' DESC LIMIT 1'
    prelim = D.readTableFromDb(localMachineDb, queryString=prelimQury)

    # get all confugration of given machine
    F.consoleLog('call getLastLogIdFromPrelimTable',mId=machineId, db=database,tim=procTime,fm='main',level='Info')
    lastlogId, maxLogTime, lastColour = F.getLastLogIdFromPrelimTable(machineId,database,prelim,procTime)
    F.consoleLog('got ',  lastlogId, maxLogTime, lastColour,mId=machineId, db=database,tim=procTime,fm='main',level='Info')



    prelimCleanQury = f"SELECT * from `{machineId}{C.PRELIMCLEAN}{C.SAVENAME}` ORDER BY noriginalTime DESC , logId DESC LIMIT 1"
    # prelimCleanQury = f"SELECT * from `{machineId}{C.prelimClean}{C.savename}` WHERE nextStateId IS NULL  ORDER BY originalTime DESC LIMIT 1"
    prelimClean = D.readTableFromDb(localMachineDb, queryString=prelimCleanQury)
    if not isinstance(prelimClean, str):
        if prelimClean.empty:
            prelimCleanQury = f"SELECT * from `{machineId}{C.PRELIMCLEAN}{C.SAVENAME}` ORDER BY originalTime DESC , logId DESC LIMIT 1"
            prelimClean = D.readTableFromDb(localMachineDb, queryString=prelimCleanQury)

    F.consoleLog('call getLastAnalyticsTimeFromPrelimclean', mId=machineId, db=database,tim=procTime,fm='main',level='Info')
    lastAnalyticsTime, lastStatus = F.getLastAnalyticsTimeFromPrelimclean(machineId,database,prelimClean,procTime)
    F.consoleLog('got ',  lastAnalyticsTime, lastStatus, mId=machineId, db=database,tim=procTime,fm='main',level='Info')



    # here we got last analytics time do all process here which need last analytics time
    if not isinstance(lastAnalyticsTime, str):
        if lastAnalyticsTime>procTime:
            F.consoleLog('lastAnalyticsTime grater than current  time continue ', mId=machineId, db=database,tim=procTime,fm='main',level='Info')
            return {'msg': 'lastAnalyticsTime grater than current  time continue', 'NumOfEntryInBetalogBeforeCleaner' : 0, "NumOfEntryInBetalogAfterCleaner":0, 'hourtableRows':0 }

    # check for new job if new job is created than reset analytics for this machine
    jobForThisMachine = [job for job in C.job_data if job["factoryName"]==factory and machineName in job['source']]
    isanyNewJob = F.checkForNewJobUpdate(lastAnalyticsTime, jobForThisMachine,machineId,database,procTime)

    # if any job have changed or updated we will have to process older data again
    if isanyNewJob:
        F.resetAnalyticsFor(machineId,loadTableName,engineSource,procTime)
        lastlogId=0
        updateGraphData = True

    statelog,updateGraphData = F.readStatelog(localMachineDb, engineSource,procTime ,lastAnalyticsTime, machineId,loadTableName,updateGraphData)
    # done all process using last analytics time

    if isinstance(prelimClean, str) and lastlogId != 0:
        try:
            with localMachineDb.connect() as con:
                con.execute(f'DROP TABLE IF EXISTS "{str(machineId)}{C.PRELIME}{C.SAVENAME}";')
        except Exception as e:
            F.consoleLog('fail to drop prelim table', e, mId=machineId, db=database,tim=procTime,err=True,fm='main',level='Error')
        lastlogId=0

    if not isinstance(prelimClean, str):
        if prelimClean.empty and lastlogId != 0:
            try:
                with localMachineDb.connect() as con:
                    con.execute(f'DROP TABLE IF EXISTS {str(machineId)}{C.PRELIME}{C.SAVENAME}')
            except Exception as e:
                F.consoleLog('fail to drop prelim table', e, mId=machineId, db=database,tim=procTime,err=True,fm='main',level='Error')
            lastlogId=0



    # Reading betalog table
    F.consoleLog('call readBetalogTable', mId=machineId, db=database,tim=procTime,fm='main',level='Info')
    betaLog,isThereAnyNointernetEntry,updateGraphData = Readbeta.readBetalogTable(machineId ,database,lastlogId, maxLogTime,lastAnalyticsTime, engineSource,localMachineDb, procTime,loadTableName,updateGraphData)
    F.consoleLog("betaLog ", betaLog,isThereAnyNointernetEntry, mId=machineId, db=database,tim=procTime,fm='main',level='Info')
    if betaLog.empty:
        isToSendMail = True










    # data will get updated by = readBetalogTable so we need to initialize
    # re initialize all variables
    prelimQury = 'SELECT * FROM "'+str(machineId) + C.PRELIME + C.SAVENAME+'" ORDER BY '+C.IDLOG+' DESC LIMIT 1'
    prelim = D.readTableFromDb(localMachineDb, queryString=prelimQury)

    # get all configuration of given machine
    lastlogId, maxLogTime, lastColour = F.getLastLogIdFromPrelimTable(machineId,database,prelim,procTime)

    prelimCleanQury = f"SELECT * from `{machineId}{C.PRELIMCLEAN}{C.SAVENAME}` ORDER BY noriginalTime DESC , logId DESC LIMIT 1"
    prelimClean = D.readTableFromDb(localMachineDb, queryString=prelimCleanQury)
    if not isinstance(prelimClean, str):
        if prelimClean.empty:
            prelimCleanQury = f"SELECT * from `{machineId}{C.PRELIMCLEAN}{C.SAVENAME}` ORDER BY originalTime DESC , logId DESC LIMIT 1"
            prelimClean = D.readTableFromDb(localMachineDb, queryString=prelimCleanQury)

    lastAnalyticsTime, lastStatus = F.getLastAnalyticsTimeFromPrelimclean(machineId,database ,prelimClean,procTime)
    betaLog,isThereAnyNointernetEntry,updateGraphData = Readbeta.readBetalogTable(machineId,database ,lastlogId, maxLogTime,lastAnalyticsTime, engineSource,localMachineDb, procTime,loadTableName,updateGraphData)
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
            F.consoleLog('previous nOrignal Time c is ',c, mId=machineId, db=database,tim=procTime,fm='main',level='Info')
            betaLog['secured'] = 0
            if betaLog.empty:
                df2 = pd.DataFrame([[a,b,c,machineId,1]], columns=['logId', 'color', 'originalTime', 'machineId','secured'])
                betaLog = pd.concat([betaLog, df2])
                F.consoleLog('betalog is empty appending ',df2, mId=machineId, db=database,tim=procTime,fm='main',level='Info')
                betaLog.reset_index( drop=True, inplace=True)
            else:
                F.consoleLog('betaLog[C.TIMEORIGINAL].min()',betaLog[C.TIMEORIGINAL].min(), mId=machineId, db=database,tim=procTime,fm='main',level='Info')
                if c < betaLog[C.TIMEORIGINAL].min():
                    df2 = pd.DataFrame([[a,b,c, machineId,1]], columns=['logId', 'color', 'originalTime', 'machineId','secured'])
                    betaLog = pd.concat([betaLog, df2])
                    betaLog.reset_index( drop=True, inplace=True)


    # status log for this machine
    mcStatelog = statelog[statelog[C.STMCID]==machineId]
    print('mcStatelog',mcStatelog)
    if not isinstance(lastAnalyticsTime, str):
        if lastlogId!=0:
            mcStatelog = mcStatelog[mcStatelog[C.STTIME]>=lastAnalyticsTime]
            print('mcStatelog in if state',mcStatelog)

    # part finish and part report table for this machine
    mcpartsFinish = partsFinish[partsFinish['machineId']==machineId]
    if not isinstance(lastAnalyticsTime, str):
        if lastlogId!=0:
            mcpartsFinish = mcpartsFinish[mcpartsFinish['insertTime']>=lastAnalyticsTime]

    if isToSendMail: # if no entry in betalog check below logic
        if mcStatelog.empty:
            if lastStatus == '0': # no entry in status log and betalog and machine is in production so, send mail
                isToSendMail = True
            else:
                isToSendMail = False
        else: # no entry in and betalog but there is entry in status log don't send mail
            isToSendMail = False


    
    # extract data from lookup table
    stateDict, allColourCols, stateIdToState, colourColsBeta = F.extrachtDataFromLut(machineId,database ,machineTable, lookupTable,procTime)

    

    # short entry according to original time column
    betaLog[C.TIMEORIGINAL] = pd.to_datetime(betaLog[C.TIMEORIGINAL])
    betaLog = betaLog.sort_values([C.TIMEORIGINAL, C.IDLOG], ascending=[True, True])





    # concate betalog with machine status log

    betaLog = H.concateBetalogPartFinishLog(betaLog,mcpartsFinish,machineId,database,procTime)
    betaLog = F.concateBetalogStatusLog(betaLog,mcStatelog,lastColour,lastStatus)
    print('betaLog for beta',betaLog)
    if betaLog.empty:
        F.consoleLog('Betalog in empty', mId=machineId, db=database,tim=procTime,fm='main',level='Info')
        return {'msg': 'No new entry in betalog or machineStatus table', 'NumOfEntryInBetalogBeforeCleaner' : 0, "NumOfEntryInBetalogAfterCleaner":0, 'hourtableRows':0 }

    betaLog = H.addStateAndStateId(betaLog, allColourCols, colourColsBeta, stateDict,machineId, stateIdToState)


    msummry['lastlogId'] = int(lastlogId)
    msummry['Isnewjobcreated'] = isanyNewJob
    msummry['lastAnalyticsTime'] = str(lastAnalyticsTime)
    msummry['NumOfEntryInBetalogBeforeCleaner'] = len(betaLog)

    # adding transformer data in summury.json
    # we are not processing transformer here
    tsummery = []
    for data in jobForThisMachine:
        try:
            transformer = data['stage']
            transformer = transformer.replace("None,", '')
            for transformerData in ast.literal_eval(transformer):
                if transformerData["type"]!="transformer":
                    continue
                colourToTransform = transformerData['Statetoremove']
                colourNew = str.lower(transformerData['changeTo'][0])

                fromDate = parse(transformerData['from']).date()
                toDate = parse(transformerData['to']).date()

                fromHour = int(transformerData['FromTime'][:2])
                toHour = int(transformerData['ToTime'][:2])

                fromDate = datetime(year=fromDate.year, month=fromDate.month, day=fromDate.day, hour=fromHour, minute=0, second=0)#fromHour
                if toHour==24:
                    toDate = datetime(year=toDate.year, month=toDate.month, day=toDate.day, hour=23, minute=59, second=0)#toHour,
                else:
                    toDate = datetime(year=toDate.year, month=toDate.month, day=toDate.day, hour=toHour, minute=0, second=0)#toHour,

                try:
                    between1 = int(transformerData['between1'][:2])
                except Exception as e:
                    between1 = 0

                try:
                    between2 = int(transformerData['between2'][:2])
                except Exception as e:
                    between2 = 23

                if between1>between2:
                    hourRange = list(range(between1, 24))
                    hourRange.extend(list(range(0,between2)))

                else:
                    hourRange = list(range(between1, between2))
                tsummery.append({
                                'change':colourToTransform,
                                'changeTo':colourNew,
                                'fromDate':str(fromDate),
                                'toDate':str(toDate),
                                'condition' : int(transformerData['durationCond'])
                                })
        except Exception as e:
            tsummery.append({'error':str(e)})
            F.consoleLog('machine not configered', e, mId=machineId, db=database,tim=procTime,err=True,fm='main',level='Error')
            continue

    sTsummery = []
    for data in jobForThisMachine:
        try:
            transformer = data['stage']
            transformer = transformer.replace("None,", '')
            for transformerData in ast.literal_eval(transformer):
                if transformerData["type"]!="stateTransformer":
                    continue

                proState = transformerData['proState'][0]
                proState = C.PROSTATETOCODE[proState]

                fromproState = transformerData['FromproState'][0]
                fromproState = C.PROSTATETOCODE[fromproState]


                fromDate = parse(transformerData['from']).date()
                toDate = parse(transformerData['to']).date()

                fromHour = int(transformerData['FromTime'][:2])
                toHour = int(transformerData['ToTime'][:2])

                fromDate = datetime(year=fromDate.year, month=fromDate.month, day=fromDate.day, hour=fromHour, minute=0, second=0)#fromHour
                if toHour==24:
                    toDate = datetime(year=toDate.year, month=toDate.month, day=toDate.day, hour=23, minute=59, second=0)#toHour,
                else:
                    toDate = datetime(year=toDate.year, month=toDate.month, day=toDate.day, hour=toHour, minute=0, second=0)#toHour,

                try:
                    between1 = int(transformerData['between1'][:2])
                except Exception as e:
                    between1 = 0

                try:
                    between2 = int(transformerData['between2'][:2])
                except Exception as e:
                    between2 = 23

                if between1>between2:
                    hourRange = list(range(between1, 24))
                    hourRange.extend(list(range(0,between2)))

                else:
                    hourRange = list(range(between1, between2))
                sTsummery.append({'change':str(transformerData['FromproState'][0]) ,
                                    'changeTo':str(transformerData['proState'][0]),
                                    'fromDate':str(fromDate),'toDate':str(toDate),})  

                F.consoleLog('change all ',str(transformerData['FromproState'][0])  , 'between',fromDate,'hour',fromHour,
                           'to',toDate,'hour','hour range ', hourRange, 'to '+str(transformerData['proState'][0]) ,
                           mId=machineId, db=database,tim=procTime,fm='main',level='Info')

        except Exception as e:
            sTsummery.append({'error':str(e)})
            F.consoleLog('machine not configered', e, mId=machineId, db=database,tim=procTime,err=True,fm='main',level='Error')
            continue

    if len(tsummery) != 0:
        msummry['transformerSummery'] =tsummery

    if len(sTsummery) != 0:
        msummry['StatetransformerSummery'] =sTsummery


    betaLog = betaLog.sort_values([C.TIMEORIGINAL], ascending=[True])
    betaLog['nOriginalTime'] = pd.to_datetime(betaLog[C.TIMEORIGINAL].shift(-1))
    betaLog['nOriginalTime'] = betaLog['nOriginalTime'].fillna(pd.to_datetime(procTime.strftime("%Y-%m-%d %H:%M:%S")))
    betaLog['timeDiff'] = (betaLog['nOriginalTime'] - betaLog[C.TIMEORIGINAL]).dt.total_seconds()  # timediff column to know seconds spent in this logid seconds

    betaLog = H.removeNodataBelow30(betaLog,procTime)


    betaLog = betaLog.sort_values([C.TIMEORIGINAL], ascending=[True])

    # if type(lastAnalyticsTime)!=str  and lastlogId!=0:
    #     betaLog.iloc[0,betaLog.columns.get_loc(C.timeOriginal)] = lastAnalyticsTime


    betaLog['nOriginalTime'] = pd.to_datetime(betaLog[C.TIMEORIGINAL].shift(-1))
    betaLog['nOriginalTime'] = betaLog['nOriginalTime'].fillna(pd.to_datetime(procTime.strftime("%Y-%m-%d %H:%M:%S")))
    betaLog['timeDiff'] = (betaLog['nOriginalTime'] - betaLog[C.TIMEORIGINAL]).dt.total_seconds()  # timediff column to know seconds spent in this logid seconds

    betaLog, csummery = H.applyCleaner(betaLog, jobForThisMachine, machineId, engineSource,procTime)
    msummry['NumOfEntryInBetalogAfterCleaner'] = len(betaLog)
    if len(csummery)>0:
        msummry["cleanerSummery"] = csummery


    # Create nOriginalTime again to maintain time continuety after removing entry by cleaner
    betaLog['nOriginalTime'] = pd.to_datetime(betaLog[C.TIMEORIGINAL].shift(-1))
    betaLog['nOriginalTime'] = betaLog['nOriginalTime'].fillna(pd.to_datetime(procTime.strftime("%Y-%m-%d %H:%M:%S")))
    betaLog['timeDiff'] = (betaLog['nOriginalTime'] - betaLog[C.TIMEORIGINAL]).dt.total_seconds()  # timediff column to know seconds spent in this logid seconds




    betaLog['tempIndex'] = betaLog.index
    # betaLog = splitHourly(C.timeOriginal, 'nOriginalTime', betaLog, 'tempIndex')

    startTimeSplit = time.time()
    F.consoleLog('started split hourly',mId=machineId, db=database,tim=procTime,fm='main',level='Info')
    betaLog = F.splitHourlyNew(C.TIMEORIGINAL, 'nOriginalTime', betaLog)
    F.consoleLog('ended split hourly new',time.time() - startTimeSplit,mId=machineId, db=database,tim=procTime,fm='main',level='Info')


    betaLog['timeDiff'] = (betaLog['nOriginalTime'] - betaLog[C.TIMEORIGINAL]).dt.total_seconds()  # timediff column to know seconds spent in this logid seconds
    betaLog.drop(['tempIndex' ], axis=1,errors='ignore', inplace=True)
    betaLog = betaLog[betaLog['timeDiff']>=0]


    betaLog[C.TIMEORIGINAL] = pd.to_datetime(betaLog[C.TIMEORIGINAL])

    # create new column with json data
    betaLog['fnTime'] = betaLog[C.TIMEORIGINAL].map(str) + ',' + betaLog['nOriginalTime'].map(str) + ',' + betaLog['machineStatus'].map(str) +'_' + betaLog[C.LIGHTSTATUS].map(str) +'_' + betaLog['state'].map(str)


    betaLog['fnTime'] = betaLog.apply(lambda x: F.mainClusterTime(x['fnTime']), axis=1)  # apply clusterTime function on dataframe column with entry of format startTime_endTime
    betaLog = betaLog.dropna(axis=0, subset=['fnTime'])


    # F.consoleLog('_'*20, mId=machineId, db=database,tim=procTime,fm='main')
    # F.consoleLog(betaLog, mId=machineId, db=database,tim=procTime,fm='main')
    # F.consoleLog('_'*20, mId=machineId, db=database,tim=procTime,fm='main')

    if not betaLog.empty:
        factTable = F.giveFactTable(betaLog, machineId,database,procTime )
        isPrelimCreated = D.storeTableToDb(dfToAppendInPelim, str(machineId) + C.PRELIME + C.SAVENAME, localMachineDb, primaryKey='logId',  ifExists='append', indexBool=False)
        isPrelimCleanCreated = False
        if isPrelimCreated:
            isPrelimCleanCreated = D.storePrimilClean(betaLog, machineId,localMachineDb,database,procTime )
        if isPrelimCleanCreated and isPrelimCreated:
            D.storeTableToDb(factTable, str(machineId) +loadTableName, localMachineDb, primaryKey='No', indexBool=True, ifExists='append')
        F.appendDataInGraphDataTable(factory,database ,machineName,machineId,customMachineState, procTime,factTable,engineLoad,machineType,socket ,updateGraphData,localMachineDb)
        if isToSendMail and monitorLogs=='1':
            F.sendEmail(machineId,database,procTime,C.EMAILRECIVER,
                      f'{factory} | {machineName} | No new entry in last 15 minutes ',
                      emailBody=f'<p>Machine Name : {machineName} <br> machineId : {machineId} <br> Factory  :{factory}<br> Checked at : {procTime}</p>')


    return msummry
