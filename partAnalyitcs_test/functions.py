''' this function is for part analytics '''

import math
import traceback
from datetime import datetime
import datetime as dt
import time
import calendar
import json
import os
import socketio
import numpy as np
try:
    import config as C
except Exception as e:
    import partAnalyitcs_test.config as C
import pandas as pd
from sqlalchemy import create_engine
pd.set_option('display.max_columns', 500)
pd.options.mode.chained_assignment = None  # default='warn'


def consoleLogTitle(msg):
    ''' customized print function '''
    if C.SHALLOWDEBUG  or C.DEBUG:
        print('#'*50)
        print(' '*5 + msg)
        print('#'*50)

    with open(f"log/log_{time.strftime('%d_%b_%Y')}.txt",'a', encoding='utf-8') as f:
        line = '\n' + '#'*50+'\n'
        line =  line+ ' '*5 + msg + '\n'
        line =  line+'#'*50 +'\n'

        f.write(line)

def consoleLog(*msg, mId='', db='', tim='', err=False ,fm='',level='Info'):
    ''' this function is used to console log '''
    if C.DEBUG:
        print(f'{level}', end=' ')
        for i in msg:
            print(i, end=' ')
        print()
        print()

    logLine = f'[{tim}-{db}-{mId}-{fm}-{level}]\n {" ".join(map(str, msg))}\n\n'

    logDir = os.path.join("log", db)
    os.makedirs(logDir, exist_ok=True)

    logFilePath = os.path.join(logDir, f"{mId}_log_{time.strftime('%d_%b_%Y')}.txt" if mId else f"log_{time.strftime('%d_%b_%Y')}.txt")

    with open(logFilePath, 'a', encoding= "utf-8") as f:
        f.write(logLine)

    if err:
        errorLogDir = os.path.join("log", "Error_log", db)
        errorlogFilePath = os.path.join(errorLogDir, f"Error_in_{mId}_log_{time.strftime('%d_%b_%Y')}.txt")

        os.makedirs(errorLogDir, exist_ok=True)

        with open(errorlogFilePath, 'a', encoding= "utf-8") as f:
            tracebackError = traceback.format_exc()

            f.write(logLine + tracebackError)

# Socket functions
def connectSocket():
    ''' make connection with socket io '''
    try:
        sio = socketio.Client({"request_timeout":60})
        sio.connect('https://nyttdev.com:3006?application=python', transports='polling')
        consoleLog('socket connected', sio.sid,fm='part',level='Info')
        # changed to polling after 6-jun-2022 websocket was not working
        return sio
    except Exception as e1:
        consoleLog('error while connecting socket ', e1,fm='part',level='Error')

def disConnectSocket(socket):
    ''' disconnect from socket and sleep for 1 second to make sure every process complete before disconnect'''
    try:
        time.sleep(1)
        consoleLog('socket disconnecting', socket.sid,fm='part',level='Info')
        socket.disconnect()
        consoleLog('socket after disconnect', socket.sid,fm='part',level='Info')
    except Exception as e11:
        consoleLog('error while disconnecting socket ', e11,fm='part',level='Error')

def soocketCallBack(*ags, **kwags):
    ''' call back function for socket'''

    consoleLog('data sent msg from call back', ags, kwags,fm='part',level='Info')

def emittMethod(socket, method, data):
    '''emit method with given data'''
    try:
        data = json.dumps(data)
        socket.emit(method,data = data,callback=soocketCallBack )
        consoleLog(method, 'emitted',fm='part',level='Info')
    except Exception as e2:
        consoleLog('error while emmiting method ', e2, data,fm='part',level='Error')

def makeConnection(username, password, host, port=3306, database=''):
    '''make connection with data base'''
    # from urllib.parse import quote
    # password = quote(password)
    port = str(port)
    engine = create_engine(f'mysql+mysqlconnector://{username}:{password}@{host}:{port}/{database}')
    return engine

def readTableFromDb(engine, tableName=None, queryString=None):
    ''' Read Table in database and return pandas dataframe '''
    try:
        if queryString:
            # consoleLog('Reading '+queryString)
            with engine.connect() as con:
                table = pd.read_sql(queryString, con)
                return table

        if tableName:
            # consoleLog('Reading '+tableName)
            table = pd.read_sql_table(tableName, engine)
            return table
    except Exception as e3:
        consoleLog('error while reading table part analytics',e3,db=engine.url.database,level='Error')
        return 'notExists'

    return None

def storeTableToDb(df, name, engine, ifExists='replace', indexBool=False, dType=None):
    '''Store table to database'''
    attmept = 0
    while attmept <3:
        try:
            df.to_sql(name, engine, if_exists=ifExists, index=indexBool, chunksize=5000, dtype=dType)
            if attmept!=0:
                consoleLog(f'store data finished after {attmept} attmept , {name}',fm='part',level='Warning')
            attmept= 4
        except Exception as e4:
            time.sleep(1)
            attmept = attmept+1
            consoleLog('Error while storing table to database ', name, e4, 'attmept', attmept,fm='part',level='Error')

def runQuery(engine,  queryList = [], isLog=False, ismulti= False):
    ''' run query in database'''


    query =''
    try:
        with engine.connect() as con:
            for query in queryList:
                if isLog:
                    print(query)
                con.execute(query,  multi=ismulti)
    except Exception as e5:
        if isLog:
            consoleLog('Fail to run qury',e5 ,ismulti,query,err=True,fm='part',level='Error')

# analytics function

def getCleanTableIo(fromTime, machineId, engine,procTime, localDb):
    ''' read table from local database'''
    betalogQury = f'''SELECT * FROM `{machineId}prelimCleanBetaDetectionLog` WHERE `originalTime`> '{fromTime}' AND machineId={machineId} ORDER BY `originalTime` DESC limit 150000'''
    # betalogQury = f'''SELECT * FROM `betaDetectionLog` WHERE `originalTime` BETWEEN '{fromTime}' AND '{toTime}' AND machineId={machineId} ORDER BY `betaDetectionLog`.`originalTime` DESC'''
    consoleLog(betalogQury, mId=machineId, db= engine.url.database,tim=procTime,fm='part',level='Info')
    betaLog = readTableFromDb(localDb, queryString=betalogQury)

    betalogQury2 = f'''SELECT * FROM `{machineId}prelimCleanBetaDetectionLog` WHERE `originalTime`<= '{fromTime}' AND machineId={machineId} ORDER BY `originalTime` DESC limit 10'''
    consoleLog(betalogQury2,mId=machineId, db= engine.url.database,tim=procTime,fm='part',level='Info')
    betaLog2 = readTableFromDb(localDb, queryString=betalogQury2)
    if not betaLog2.empty:
        # consoleLog('_____________________________________')
        # consoleLog(betaLog)
        # consoleLog(betaLog2)
        # types = betaLog.dtypes # store datatype because append will change datatype
        # consoleLog(types.to_dict())

        betaLog = betaLog.append(betaLog2,ignore_index =True )
        betaLog = betaLog.astype( {'logId': 'int64',  'color': 'O','originalTime': '<M8[ns]','nOriginalTime': '<M8[ns]', 'machineId': 'int64'})



    # if not(betaLog.empty):
    #     # store table to local database
    #     storeTableToDb(betaLog, f"processedBetalog_{machineId}", localDb)

    return betaLog

def getCleanTableMtconnect(fromTime, machineId, engine, procTime, localDb):
    ''' read table from local database'''
    betalogQury = f'''SELECT * FROM `{machineId}prelimCleanBetaDetectionLog` WHERE `originalTime`> '{fromTime}' AND machineId={machineId} ORDER BY `originalTime` DESC limit 150000'''
    # betalogQury = f'''SELECT * FROM `betaDetectionLog` WHERE `originalTime` BETWEEN '{fromTime}' AND '{toTime}' AND machineId={machineId} ORDER BY `betaDetectionLog`.`originalTime` DESC'''
    consoleLog(betalogQury,mId=machineId, db= engine.url.database,tim=procTime,fm='part',level='Info')
    betaLog = readTableFromDb(localDb, queryString=betalogQury)

    betalogQury2 = f'''SELECT * FROM `{machineId}prelimCleanBetaDetectionLog` WHERE `originalTime`<= '{fromTime}' AND machineId={machineId} ORDER BY `originalTime` DESC limit 10'''
    consoleLog(betalogQury2,mId=machineId, db= engine.url.database,tim=procTime,fm='part',level='Info')
    betaLog2 = readTableFromDb(localDb, queryString=betalogQury2)
    if not betaLog2.empty:
        # consoleLog('_____________________________________')
        # consoleLog(betaLog)
        # consoleLog(betaLog2)
        # types = betaLog.dtypes # store datatype because append will change datatype
        # consoleLog(types.to_dict())

        betaLog = betaLog.append(betaLog2,ignore_index =True )
        betaLog = betaLog.astype( {'logId': 'int64',  'color': 'O','originalTime': '<M8[ns]','nOriginalTime': '<M8[ns]', 'machineId': 'int64'})



    # if not(betaLog.empty):
    #     storeTableToDb(betaLog, f"processedBetalog_{machineId}", localDb)

    return betaLog

def getCleanTable(fromTime,toTime ,machineId, localMachineDb):
    ''' read table from local database'''

    betalogQury = f'''SELECT * FROM `{machineId}prelimCleanBetaDetectionLog` WHERE `originalTime`> '{fromTime}' AND `originalTime`<= '{toTime}' AND machineId={machineId} ORDER BY `originalTime` DESC limit 150000'''
    # betalogQury = f'''SELECT * FROM `betaDetectionLog` WHERE `originalTime` BETWEEN '{fromTime}' AND '{toTime}' AND machineId={machineId} ORDER BY `betaDetectionLog`.`originalTime` DESC'''
    # consoleLog(betalogQury, mId=machineId, db=engine.url.database,tim=procTime,fm='part',level='Info')
    betaLog = readTableFromDb(localMachineDb, queryString=betalogQury)

    betalogQury2 = f'''SELECT * FROM `{machineId}prelimCleanBetaDetectionLog` WHERE `originalTime`<= '{fromTime}' AND machineId={machineId} ORDER BY `originalTime` DESC limit 10'''
    # consoleLog(betalogQury2, mId=machineId, db=engine.url.database,tim=procTime,fm='part',level='Info')
    betaLog2 = readTableFromDb(localMachineDb, queryString=betalogQury2)

    # there is no entry in betalog initialize as empty DF
    if isinstance(betaLog, str):
        betaLog = pd.DataFrame(columns=[C.TIMEORIGINAL,'nOriginalTime', 'timeDiff','state','machineId', 'logId', 'color' ])
        betaLog2 = pd.DataFrame(columns=[C.TIMEORIGINAL,'nOriginalTime', 'timeDiff','state','machineId', 'logId', 'color' ])

    if not betaLog2.empty:
        # consoleLog('_____________________________________')
        # consoleLog(betaLog)
        # consoleLog(betaLog2)
        # types = betaLog.dtypes # store datatype because append will change datatype
        # consoleLog(types.to_dict())

        betaLog = betaLog.append(betaLog2,ignore_index =True )
        betaLog = betaLog.astype( {'logId': 'int64',  'color': 'O','originalTime': '<M8[ns]','nOriginalTime': '<M8[ns]', 'machineId': 'int64'})



    # if not(betaLog.empty):
    #     storeTableToDb(betaLog, f"processedBetalog_{machineId}", localDb)

    return betaLog

def runningTime(start, end, cleanTable):
    ''' calculate running time between given time'''
    # global runningTable

    data = cleanTable[(cleanTable[C.TIMEORIGINAL] >=start)&(cleanTable['nOriginalTime'] <= end) ]
    data2 = cleanTable[cleanTable[C.TIMEORIGINAL] <start]
    if not data2.empty:
        data2 = data2.sort_values([C.TIMEORIGINAL], ascending=[True])
        data2 = data2.tail(1)
        data2['originalTime'] = start
        data2Timediff = (data2.iloc[0, data.columns.get_loc('nOriginalTime')] - start).total_seconds()
        if data2Timediff>0:
            data2['timeDiff'] =data2Timediff
            data = data.append(data2)

    if data.empty:
        return 0
    data = data[data['state']=='running']
    sum1 = data['timeDiff'].sum()

    if sum1>(end-start).total_seconds():
        data = data.sort_values([C.TIMEORIGINAL], ascending=[True])
        data.iloc[-1, data.columns.get_loc('timeDiff')] = (end - data.iloc[-1, data.columns.get_loc(C.TIMEORIGINAL)] ).total_seconds()
        sum1 = data['timeDiff'].sum()
    # runningTable = runningTable.append(data)
    # consoleLog(start, end, '>> ', sum, data)
    return sum

def daySplit(col1, col2, data,uniqeCol):
    ''' split data hour wise'''
    for _, row in data.iterrows():
        col1DateTime = row[col1]
        col2DateTime = row[col2]


        if row[col2].date() == row[col1].date():
            col1Hour = row[col1].hour
            col2hour = row[col2].hour
            if col1Hour != col2hour:
                data.loc[data[uniqeCol]==row[uniqeCol],col2 ] =datetime.combine(col1DateTime.date(), dt.time(hour=col1Hour+1, minute=0, second=0))

                nextStartHour= col1Hour+1
                while nextStartHour <= col2hour:

                    uppendRow = row.to_dict()
                    uppendRow[col1] = datetime.combine(col1DateTime.date(), dt.time(hour=nextStartHour, minute=0, second=0))

                    if nextStartHour == col2hour:
                        uppendRow[col2] = col2DateTime
                        data = data.append(pd.DataFrame(uppendRow, index=[len(data)+1]), ignore_index = True)
                        break

                    else:
                        nextStartHour = nextStartHour+1
                        uppendRow[col2] = datetime.combine(col1DateTime.date(), dt.time(hour=nextStartHour, minute=0, second=0))
                        data = data.append(pd.DataFrame(uppendRow, index=[len(data)+1]), ignore_index = True)



        else:
            col1Hour = row[col1].hour
            col2hour = row[col2].hour

            if col1Hour==23:
                lastdayOfMonth = calendar.monthrange(col1DateTime.year, col1DateTime.month)[1]
                if lastdayOfMonth == col1DateTime.day:
                    nextDateTime =  datetime( year=col1DateTime.year, month=col1DateTime.month+1, day=1, hour=0, minute=0, second=0)
                else:
                    nextDateTime =  datetime( year=col1DateTime.year, month=col1DateTime.month, day=col1DateTime.day+1, hour=0, minute=0, second=0)

            else:
                nextDateTime = datetime.combine(col1DateTime.date(), dt.time(hour=col1Hour+1, minute=0, second=0))


            data.loc[data[uniqeCol]==row[uniqeCol],col2 ] = nextDateTime

            while nextDateTime <= col2DateTime:

                uppendRow = row.to_dict()
                uppendRow[col1] = nextDateTime

                if (nextDateTime.date() == col2DateTime.date()) and (nextDateTime.hour == col2DateTime.hour):
                    uppendRow[col2] = col2DateTime
                    data = data.append(pd.DataFrame(uppendRow, index=[len(data)+1]), ignore_index = True)
                    break

                else:
                    nextDateTime = nextDateTime+dt.timedelta(seconds = 3600)
                    uppendRow[col2] = nextDateTime
                    data = data.append(pd.DataFrame(uppendRow, index=[len(data)+1]), ignore_index = True)


    return data

def removeDeletedRows(deleteOrderTable, table,machineId,database,procTime):
    '''deleating entry from machinePartsFinish where order is deleted'''
    try:
        if not isinstance(deleteOrderTable, str):
            if not deleteOrderTable.empty:

                for _, row in deleteOrderTable.iterrows():
                    table['deleted'] = np.where(
                        (
                            (
                                (table['insertTime'] == row['partAddedTime'] ) |
                                (table['insertTime'] == row['partDeletedTime']) |

                                ((row['partDeletedTime'] >(table['insertTime'])) & ((table['insertTime']) >row['partAddedTime']) )


                            )&
                            (table[C.MACHINEPARTSMACHINEID] == row['machineId']) &
                            (table['machinePartsId'] == row['partId'])
                        )
                    , 1, 0)

                    table = table[table['deleted']==0]
                # consoleLog(table[table['deleted']==1][['machinePartsLogId','machineId', 'machinePartsId','machinePartsStatus', 'insertTime']])
                table = table[table['deleted']==0]
                table.drop(['deleted'], axis=1, inplace=True)
    except Exception as e6:
        consoleLog('error while delete order functionality',e6,mId=machineId,db=database,tim=procTime,fm='part',level='Error')
    return table

def calculateReportedParts(oneRow,finishPartsAll ):
    ''' this function is used to calculate reported parts'''
    if oneRow['finishLogIdEnd'] == 0:
        reportedData = finishPartsAll[(finishPartsAll['machinePartsFinishLogId'] > oneRow['finishLogIdStart']) &
                                      (finishPartsAll['machinePartsId'] == oneRow['machinePartsId']) ]
    else:
        reportedData = finishPartsAll[(finishPartsAll['machinePartsFinishLogId'] > oneRow['finishLogIdStart']) &
                                      (finishPartsAll['machinePartsFinishLogId'] <= oneRow['finishLogIdEnd']) &
                                      (finishPartsAll['machinePartsId'] == oneRow['machinePartsId']) ]

    consoleLog( f'''
    machineId {oneRow['machineId']}
    machinePartsId {oneRow['machinePartsId']}
    insertTime {oneRow['insertTime']}
    endTime {oneRow['endTime']}
    partsName {oneRow['partsName']}
    patrsCycleTime {oneRow['patrsCycleTime']}
    timeDiff {oneRow['timeDiff']}
    runningTime {oneRow['runningTime']}
    finishLogIdEnd {oneRow['finishLogIdEnd']}
    finishLogIdStart {oneRow['finishLogIdStart']}
    reportedData is {reportedData[['machinePartsFinishLogId', 'machineId','machinePartsId', 'correctParts', 'scrapParts', 'scrapReasone', 'insertTime', 'orderReportType' ]]}
    ''',     mId= oneRow['machineId'],fm='part',level='Info')
    if not reportedData.empty:
        correctParts = reportedData['correctParts'].sum()
        scrapParts = reportedData['scrapParts'].sum()
        totalParts = correctParts+ scrapParts
    else:
        correctParts = 1
        totalParts = 1
        scrapParts=0

    consoleLog(correctParts,scrapParts, totalParts,fm='part',level='Info' )
    return correctParts, totalParts

def calculateHoursData(partsLog, machineType, machineId,database,procTime ,signalTable):
    '''
        OEE = Availability x Performance X Quality = x %.
        Availability(Productivity) = Running time (Green time)/Production time.
        ==> old one ==> Performance = Actual parts made in a specific time(Actual cycles)/Total parts that can be made(Max cycles).
        ==> new one ==> Performance = (cycle time* actual parts)/running time



        Quality = Good parts reported/Total parts made.


        need to calculate
        1. running time
        2. production time
        3. part cycle time
        4. Scrap parts reported
        5. Good parts reported
    '''



    partsLog = partsLog[partsLog['patrsCycleTime'] != '0']
    partsLog['timeDiff'] =  (partsLog['endTime']-partsLog['insertTime']).dt.total_seconds()
    partsLog = partsLog[partsLog['timeDiff'] > 0 ] #remove entry that have 0 sec production time

    if not partsLog.empty:
        partsLog['patrsCycleTime'] = partsLog['patrsCycleTime'].map(float)
        partsLog['patrsCycleTime'] = partsLog['patrsCycleTime'].map(int)


        # Parts produce actual and ideal
        partsLog['partsCanBeProduce'] = partsLog['timeDiff']/partsLog['patrsCycleTime']

        # estimated part from running time
        if machineType == '4' or machineType =='2':
            partsLog = getPartcountFromSignals(machineType, partsLog,machineId,database,procTime,signalTable )
        else:
            partsLog['actualProduction'] = partsLog['runningTime']/partsLog['patrsCycleTime']
            # partsLog['actualProduction'] =partsLog['actualProduction']#.map(math.floor)

        # partsLog[['goodPartsReported','totalPartsMade']] = partsLog.apply(lambda x: calculateReportedParts(x, finishPartsAll),axis=1, result_type='expand')

        # Cycle actual and ideal
        # partsLog['maxCycle'] = partsLog['partsCanBeProduce']
        # partsLog['actualCycle'] = partsLog['actualProduction']

        # Throughput actual and ideal
        partsLog['maxThroughput'] = (partsLog['partsCanBeProduce'])*(3600/partsLog['timeDiff'])
        partsLog['maxThroughput'] = partsLog['maxThroughput'].map(math.floor)



        # partsLog['actualThroughput'] = ((partsLog['actualProduction'])*(3600/partsLog['timeDiff']))
        partsLog['actualThroughput'] = (partsLog['actualProduction'])*(3600/partsLog['timeDiff'])
        partsLog['actualThroughput'] =(partsLog['actualThroughput']).map(math.floor)


        partsLog['opportunityGap'] = partsLog['partsCanBeProduce']- partsLog['actualProduction']
        partsLog['opportunityGap'] = np.where((partsLog['opportunityGap']<0) ,0,partsLog['opportunityGap']  )




        return partsLog
    return pd.DataFrame()

def getPartcountFromSignals(machineType,database ,partsLog,machineId,procTime,signalTable, fromColumn='insertTime', toColumn='endTime'):
    ''' this finction is used to get part count from signals '''
    def singnalQuary(data):
        # consoleLog('quaryData', data[fromColumn],data[toColumn] )
        # consoleLog('quary', f''' SELECT count(Partcount) FROM mtConnect where machineId = {machineId}  and Partcount= '1' and originalTime between '{ data[fromColumn]}' and '{ data[toColumn]}' ; ''')
        count = 0
        try:

            count = signalTable[(data[fromColumn]<=signalTable['originalTime']) & (signalTable['originalTime']<data[toColumn])]['originalTime'].count()
        except Exception as e7:
            consoleLog(e7,mId=machineId,db=database,tim=procTime,fm='part',level='Info')
        return count

    if machineType =='2': #mtConnect
        partsLog['actualProduction'] = partsLog.apply(singnalQuary,axis=1)

        # consoleLog('in getPartcountFromSignals function Total leanth of input table is ', len(table),table)

    elif machineType =='4': #Io machine
        partsLog['actualProduction'] = partsLog.apply(singnalQuary,axis=1)

        # consoleLog('in getPartcountFromSignals function Total leanth of input table is ', len(table),table)


    return partsLog

def createRunningTable(partsLog,partDetails,machineTable,machineId,engine,localDb,localMachineDb,procTime):
    ''' this function is used to create running table '''
    try:
        consoleLog('creating running table ', mId=machineId, db=engine.url.database, tim=procTime,fm='part',level='Info')
        machineType = machineTable.loc[machineTable[C.MCMACHINEID]==machineId,  'isDataGet'].iloc[0]
        curruntOrderPart = partDetails[(partDetails['currentOrderStatus']=='1')].to_dict('records')[0]

        machinePartsFinish = readTableFromDb(localDb, queryString=f''' SELECT * FROM machinePartsFinish
                                             where machineId={machineId} and machinePartsId = {curruntOrderPart['machinePartsId']}
                                             order by machinePartsFinishLogId desc limit 1; ''')
        consoleLog('machinePartsFinish',machinePartsFinish,mId=machineId, db=engine.url.database, tim=procTime,fm='part',level='Info')
        consoleLog('curruntOrderPart',curruntOrderPart, mId=machineId, db=engine.url.database, tim=procTime,fm='part',level='Info')


        # startTime may refered as last reported time but it don't have to exactly that
        if machinePartsFinish.empty:
            # if there is no entry of report and finish take min production time from part log
            startTime =  partsLog[ (partsLog['machinePartsId']==curruntOrderPart['machinePartsId'])& (partsLog['machinePartsStatus']=='0')]['insertTime'].min()
        else:
            # if there is entry of report and finish take max time from that table
            startTime =  pd.to_datetime(machinePartsFinish['insertTime']).max()


        # after checking partfinish table check delete log table if this part is deleted after start time take time from there
        consoleLog(f''' SELECT * FROM currentPartDeleteLog where machineId={machineId} and partId = {curruntOrderPart['machinePartsId']} and partDeletedTime >'{startTime}' order by partDeletedTime desc limit 1; ''',
                   mId=machineId, db=engine.url.database, tim=procTime,fm='part',level='Info')
        latestedDeletedLogOfCurruntOrderPart = readTableFromDb(engine, queryString=f''' SELECT * FROM currentPartDeleteLog where
                                                               machineId={machineId} and partId = {curruntOrderPart['machinePartsId']} and partDeletedTime >'{startTime}'
                                                               order by partDeletedTime desc limit 1; ''')
        if not latestedDeletedLogOfCurruntOrderPart.empty:
            consoleLog(f'there is deleted order after start time is {startTime} deleted log is {latestedDeletedLogOfCurruntOrderPart} ', mId=machineId, db=engine.url.database, tim=procTime,fm='part',level='Info')

            startTime =  partsLog[ (partsLog['machinePartsId']==curruntOrderPart['machinePartsId'])& (partsLog['machinePartsStatus']=='0')]['insertTime'].max()
            consoleLog(f'now new start time is {startTime} ', mId=machineId, db=engine.url.database, tim=procTime,fm='part',level='Info')




        consoleLog('startTime',startTime, mId=machineId, db=engine.url.database, tim=procTime,fm='part',level='Info')
        if machineType != '3':
            # create running waiting table only for setapp machines

            cleanTable = getCleanTable(startTime, procTime, machineId,localMachineDb)


            cleanTable = cleanTable[[C.TIMEORIGINAL,'nOriginalTime', 'timeDiff','state','machineId', 'logId', 'color' ]]
            consoleLog('cleanTable is ', cleanTable, mId=machineId, db=engine.url.database,fm='part',level='Info')
            cleanTable[C.TIMEORIGINAL] = pd.to_datetime(cleanTable[C.TIMEORIGINAL])
            cleanTable['nOriginalTime'] = pd.to_datetime(cleanTable['nOriginalTime'])




            start = startTime
            end = procTime
            data = cleanTable[(cleanTable[C.TIMEORIGINAL] >=start)&(cleanTable['nOriginalTime'] <= end) ]
            data2 = cleanTable[cleanTable[C.TIMEORIGINAL] <start]
            if not data2.empty:
                data2 = data2.sort_values([C.TIMEORIGINAL], ascending=[True])
                data2 = data2.tail(1)
                data2['originalTime'] = start
                data2Timediff = (data2.iloc[0, data.columns.get_loc('nOriginalTime')] - start).total_seconds()
                if data2Timediff>0:
                    data2['timeDiff'] =data2Timediff
                    data = data.append(data2)

            if data.empty:
                runQuery(engine, [f'''TRUNCATE TABLE {machineId}machineRunnignWaitingTime'''])
                return 0


            data = data[data['state']=='running']
            sum1 = data['timeDiff'].sum()

            if sum1>(end-start).total_seconds():
                data = data.sort_values([C.TIMEORIGINAL], ascending=[True])
                data.iloc[-1, data.columns.get_loc('timeDiff')] = (end - data.iloc[-1, data.columns.get_loc(C.TIMEORIGINAL)] ).total_seconds()
            runningTable = data

            runningTable = runningTable[['originalTime', 'logId', 'color','machineId', 'state', 'nOriginalTime', 'timeDiff']]
            runningTable['isFromStateLog'] = 0
            runningTable.index.name = 'No'
            runningTable.index = runningTable.index+1
            storeTableToDb(runningTable, f"{machineId}machineRunnignWaitingTime", engine, indexBool=True)
        else: #for no stacklight machines
        # if machineType == '3': #for no stacklight machines
            partsLog = partsLog[partsLog[C.MACHINEPARTSLOGMACHINEPARTSSTATUS] == '0']
            partsLog = partsLog[partsLog[C.MACHINEPARTSLOGINSERTTIME] >= startTime]



            partsLog['tempIndex'] = partsLog.index
            checkStartTime = time.time()
            partsLog = daySplit(C.MACHINEPARTSLOGINSERTTIME, 'endTime', partsLog, 'tempIndex')
            consoleLog('time tacken for day split in running table no stackligh machine', time.time()-checkStartTime, mId=machineId, db=engine.url.database, tim=procTime,fm='part',level='Info')
            partsLog.drop(['tempIndex' ], axis=1,errors='ignore', inplace=True)

            # if end time of last process entry is same as last time of entry finished
            # than clear last logid from partlog ,not to process again
            # if end time is not same keep entry in part log to process and remove processed data from previous table


            partsLog['timeDiff'] =  (partsLog['endTime']-partsLog[C.MACHINEPARTSLOGINSERTTIME]).dt.total_seconds()

            runnignTimeTable = partsLog[['insertTime','machinePartsLogId', 'machineId', 'endTime','timeDiff' ]]
            runnignTimeTable = runnignTimeTable.rename(columns={
                                                                'insertTime':'originalTime',
                                                                'machinePartsLogId':'logId',
                                                                'endTime':'nOriginalTime',
                                                                'timeDiff':'timeDiff',
                                                                })

            runnignTimeTable['state'] ='running'
            runnignTimeTable['color'] ='green'


            if not runnignTimeTable.empty:
                runnignTimeTable['isFromStateLog'] = 0
                runnignTimeTable.index.name = 'No'
                runnignTimeTable.index = runnignTimeTable.index+1
                storeTableToDb(runnignTimeTable, f"{machineId}machineRunnignWaitingTime", engine, indexBool=True)



    except Exception as e8:
        # no part in currunt order , we will get key error if there is no part in currunt order
        runQuery(engine, [f'''TRUNCATE TABLE {machineId}machineRunnignWaitingTime'''])
        consoleLog('in creating running waiting table no part in currunt order', e8, mId=machineId, db=engine.url.database, tim=procTime,fm='part',level='Error')

def updateDatainServer(startTime,dayThrouputMax,  dayThrouputActual,dayCycleMax,dayCycleActual,dayProductionTime, dayRunningTime, dayProductivity, dayOpprtunityGap, dayPartsProduce,availability ,performance,quality,oee,machineId  ):
    ''' this function is used to update data in server '''
    deleteQuery = f''' DELETE FROM `{machineId}partsLogAnalytics` WHERE dateHour = '{startTime}'; '''
    inserQuery = f''' INSERT INTO `{machineId}partsLogAnalytics`(`date`,`hour`,`dayThrouputMax`,`dayThrouputActual`,
                `dayCycleMax`,`dayCycleActual`,`dayProductionTime`,`dayRunningTime`,
                `dayProductivity`,`dayOpprtunityGap`,`dayPartsProduce`, `availability` ,
                `performance`,`quality`,`OEE` ,`dateHour`)VALUES('{startTime.date()}',{startTime.hour},
                {dayThrouputMax },{dayThrouputActual },{dayCycleMax },{dayCycleActual },{dayProductionTime },
                {dayRunningTime},{dayProductivity },{dayOpprtunityGap },{dayPartsProduce },{availability} ,{performance},{quality},{oee} ,'{startTime }'); '''
    # runQuery(engine, queryList=[deleteQuery, inserQuery], isLog=True)
    return deleteQuery, inserQuery

def resetPartAnalytics(resetTime,machine, engine, machineTable, machineId,procTime):
    ''' this function is used to reset part analytics '''
    runQuery(engine, queryList=[f''' delete FROM {machine}partsAnalytics where insertTime >=  '{resetTime}'; '''])
    startTime = readTableFromDb(engine, queryString=f''' SELECT insertTime FROM {machine}partsAnalytics order by insertTime desc limit 1 ''')

    if not isinstance(startTime, str):
        if startTime.empty:
            machineCreateDate = machineTable.loc[machineTable[C.MCMACHINEID]==machineId,  'videoUploadedTime'].iloc[0]
            machineCreateDate = machineCreateDate-dt.timedelta(hours=5)
            consoleLog('machineCreateDate',machineCreateDate.year,machineCreateDate.month,machineCreateDate.day ,mId=machineId,db=engine.url.database,tim=procTime,fm='part',level='Info' )

            startTime = datetime(year=machineCreateDate.year, month=machineCreateDate.month, day=1, hour=0)
        else:
            startTime = startTime.iloc[0,0].replace(minute=0, second=0)
    else:
        machineCreateDate = machineTable.loc[machineTable[C.MCMACHINEID]==machineId,  'videoUploadedTime'].iloc[0]
        machineCreateDate = machineCreateDate-dt.timedelta(hours=5)
        startTime = datetime(year=machineCreateDate.year, month=machineCreateDate.month, day=machineCreateDate.day, hour=0)






    return startTime

def getStartTime(machineId,machineTable,database,procTime,engine,analyticsConfig,machineType):
    ''' this function is used to get start time '''
    def resetIfNeeded(startTime):
        try:
            configResetAnalytics = bool(int(analyticsConfig['resetAnalytics']))
            configresetAnalyticsForDb = analyticsConfig['resetAnalyticsForDb']
            configresetAnalyticsForMachineId = [int(i) for i in analyticsConfig['resetAnalyticsForMachineId'].split(',')]

            # case1: reset analytics is need if configured.
            if configResetAnalytics:
                if configresetAnalyticsForDb==database and machineId in configresetAnalyticsForMachineId:
                    [configyear, configmonth, configdate, hour] = analyticsConfig['resetAnalyticsDate'].split(',')
                    consoleLog(f'reset part analytics for {database} and machineId {machineId} from {configdate}:{configmonth}:{configyear} hour {hour} ',  mId= machineId, db = database, tim= procTime,fm='part',level='Info')
                    resetdatehour = datetime(int(configyear), int(configmonth), int(configdate), int(hour))
                    startTime = resetPartAnalytics(resetdatehour,machineId, engine,machineTable, machineId,procTime)
        except Exception as e12:
            consoleLog('error in resetIfNeeded part analytics case 1',e12,mId= machineId, db = database, tim= procTime,fm='part',level='Error' )

        try:
            # case2: reset analytics is need if there is new entry with no-internet case
            if machineType =='2': #Mtconnect
                query =  f'''select * from mtConnectProduction where machineId = {machineId} and Partcount = '1' and addedTime >= '{startTime}' and addedTime <='{procTime}' '''
            if machineType =='4': #IOMachine
                query =  f'''select * from virtualMachineLog where machineId = {machineId} and parts = '1' and addedTime >= '{startTime}' and addedTime <='{procTime}' '''
            if machineType =='0': #setapp
                query =  f'''select * from betaDetectionLog where machineId = {machineId} and insertTime >= '{startTime}' and insertTime <='{procTime}' '''
            if machineType =='3': #no-stackligh
                query =  f'''select * from machinePartsLog where machineId = {machineId} and machinePartsStatus ='0' and insertTime >= '{startTime}' and insertTime <='{procTime}' '''

            resetTime =  readTableFromDb(engine,queryString= query)
            consoleLog(f'Auto resetPartAnalytics case 2 resetTime {resetTime} query {query}',mId= machineId, db = database, tim= procTime,fm='part',level='Info' )

            if not isinstance(resetTime, str):
                if not resetTime.empty:
                    resetTime = resetTime['originalTime'].min()
                    resetTime.replace(minute = 0, second= 0)
                    consoleLog(f'Auto resetPartAnalytics up to {resetTime}',mId= machineId, db = database, tim= procTime,fm='part',level='Info' )
                    startTime = resetPartAnalytics(resetTime,machineId, engine,machineTable, machineId,procTime)
        except Exception as e12:
            consoleLog('error in resetIfNeeded part analytics case 2',e12,mId= machineId, db = database, tim= procTime,fm='part',level='Error' )
        return startTime

    # get last entry from partsLogAnalytics , max time in this table is last analytics time
    # if this table is empty then take last analytics time from machine created time
    startTime = readTableFromDb(engine, queryString=f''' SELECT insertTime FROM {machineId}partsAnalytics order by insertTime desc limit 1 ''')
    # startTime = ''
    if not isinstance(startTime, str):
        if startTime.empty:
            machineCreateDate = machineTable.loc[machineTable[C.MCMACHINEID]==machineId,  'videoUploadedTime'].iloc[0]
            machineCreateDate = machineCreateDate-dt.timedelta(hours=5)
            consoleLog('machineCreateDate',machineCreateDate.year,machineCreateDate.month,machineCreateDate.day, mId=machineId,db=database,fm='part',level='Info' )

            startTime = datetime(year=machineCreateDate.year, month=machineCreateDate.month, day=1, hour=0)
        else:
            startTime = startTime.iloc[0,0].replace(minute=0, second=0)
    else:
        machineCreateDate = machineTable.loc[machineTable[C.MCMACHINEID]==machineId,  'videoUploadedTime'].iloc[0]
        machineCreateDate = machineCreateDate-dt.timedelta(hours=5)
        startTime = datetime(year=machineCreateDate.year, month=machineCreateDate.month, day=machineCreateDate.day, hour=0)


    # this is all for delete currunt order
    orderDeleted = readTableFromDb(engine, queryString=f''' select *  from currentPartDeleteLog where machineId = {machineId} and partDeletedTime > '{startTime}'  ''')
    if not isinstance(orderDeleted, str):
        if not orderDeleted.empty:
            consoleLog('there is delted parts ', orderDeleted, mId= machineId, db = database, tim= procTime,fm='part',level='Info')
            resetTime = orderDeleted['partAddedTime'].max()
            resetTime.replace(minute = 0, second= 0)
            startTime = resetPartAnalytics(resetTime,machineId, engine,machineTable, machineId,procTime)

    startTime = resetIfNeeded(startTime)
    return startTime

def getMaxTimeInsensor(machineId,engine, procTime,machineType):
    ''' return maximum time from sensor table '''
    maxTimeInSensor = procTime #there is no data in sensor log after this time, so we will not process part analytics after this time
    try:
        if machineType =='2':
            maxTimeInSensor = readTableFromDb(engine, queryString=f''' SELECT max(originalTime) FROM mtConnectProduction where machineId = {machineId} ; ''')
            if not maxTimeInSensor.empty:
                maxTimeInSensor = maxTimeInSensor.iloc[0,0]
                if maxTimeInSensor is None:
                    maxTimeInSensor = datetime(year=2019, month=1, day=1, hour=0)
                else:
                    maxTimeInSensor = maxTimeInSensor+dt.timedelta(hours=1) #added one hour to be safe for same time case

        elif machineType =='4':
            maxTimeInSensor = readTableFromDb(engine, queryString=f'''SELECT max(originalTime) FROM virtualMachineLogProduction where machineId = {machineId}; ''')
            if not maxTimeInSensor.empty:
                maxTimeInSensor = maxTimeInSensor.iloc[0,0]
                if maxTimeInSensor is None:
                    maxTimeInSensor = datetime(year=2019, month=1, day=1, hour=0)
                else:
                    maxTimeInSensor = maxTimeInSensor+dt.timedelta(hours=1) #added one hour to be safe for same time case

        else:
            # this is not type of io or mt connect machine this veriable will never get in use
            maxTimeInSensor = procTime+dt.timedelta(hours=1)
    except Exception as e9:
        consoleLog('error while getting max sensor time', e9,mId= machineId, db = engine.url.database, tim = procTime,fm='part',level='Error' )
    return maxTimeInSensor

def addEndTimeinPartLog(partsLog,procTime):
    ''' to add time in part log '''
    partsLogNew = pd.DataFrame()
    for partId in partsLog.groupby('machinePartsId'):
        partIdDb = partId[1]
        partIdDb['endTime'] = partIdDb['insertTime'].shift(1)
        partIdDb['endTime'] = partIdDb['endTime'].fillna(procTime)
        partsLogNew = partsLogNew.append(partIdDb)
    return partsLogNew

def readPartlog(engine,machineId, procTime ):
    ''' Read part log and change data type for needed column'''
    partsLog = readTableFromDb(engine, queryString=f'''SELECT *  FROM machinePartsLog where machineId = {machineId} and insertTime <= '{procTime}' ''')
    print('partsLog ', partsLog)
    partsLog = partsLog.sort_values(by=['insertTime'], ascending=False)
    partsLog['machinePartsFinishLogId'] = partsLog['machinePartsFinishLogId'].astype(int)
    partsLog['finishLogIdStart'] = partsLog['machinePartsFinishLogId'].replace(to_replace=0, method='bfill')
    partsLog['finishLogIdEnd'] = partsLog['machinePartsFinishLogId'].replace(to_replace=0, method='ffill')
    firstPartTime = partsLog['insertTime'].min() # time whene first part is added

    # adding end time in part log
    if not isinstance(partsLog, str):
        if not partsLog.empty:
            partsLog = addEndTimeinPartLog(partsLog,procTime)
    return partsLog, firstPartTime

def readnoPartInCurruntOrderTime(engine,machineId,isPartINcurruntOrder,curruntorderPartAddedTime,procTime  ):
    ''' this function is used to read no part in current order'''
    finishParts = readTableFromDb(engine, queryString=f'''SELECT * FROM machinePartsFinish where machineId = {machineId} and orderReportType = 'finish' order by insertTime desc ;''')
    noPartInCurruntOrderTime = pd.DataFrame()
    noPartInCurruntOrderTime['startTime'] = finishParts['insertTime']
    noPartInCurruntOrderTime['endTime'] = finishParts['partStartTime'].shift(1)
    if isPartINcurruntOrder:
        noPartInCurruntOrderTime['endTime'] = noPartInCurruntOrderTime['endTime'].fillna(curruntorderPartAddedTime)
    else:
        noPartInCurruntOrderTime['endTime'] = noPartInCurruntOrderTime['endTime'].fillna(procTime)
    return noPartInCurruntOrderTime

def readSignalTable(machineType,engine,machineId, startTime, procTime  ):
    ''' this function is used to read signal table'''
    fullsignalTable = pd.DataFrame()
    if machineType =='2':
        fullsignalTable = readTableFromDb(engine, queryString=f''' SELECT originalTime, Partcount FROM mtConnectProduction where machineId = {machineId}  and Partcount= '1' and originalTime between '{ startTime}' and '{ procTime}' ; ''')
        fullsignalTable['originalTime'] = pd.to_datetime(fullsignalTable['originalTime'])

    if machineType =='4':
        fullsignalTable = readTableFromDb(engine, queryString=f'''SELECT originalTime FROM virtualMachineLogProduction where machineId = {machineId} and parts = '1' and originalTime between '{ startTime}' and '{ procTime}' ''')
        fullsignalTable['originalTime'] = pd.to_datetime(fullsignalTable['originalTime'])
    return fullsignalTable

def readPartialSignalTable(machineType, startTime, procTime, signalFull  ):
    ''' this function is used to read partial sinal table'''
    signalTable = pd.DataFrame()
    if machineType =='2':
        signalTable =signalFull[(signalFull['originalTime']>startTime) & (signalFull['originalTime']<procTime)]

    if machineType =='4':
        signalTable = signalFull[(signalFull['originalTime']>startTime) & (signalFull['originalTime']<procTime)]
    return signalTable

def newEntryData(machineId,noPartThisHour,extraParts ):
    ''' to read new entry '''
    return {"machinePartsLogId": 0,"machineId": machineId,"machinePartsId": 0,
            "machinePartsStatus": 0,"insertTime": noPartThisHour['startTime'].min(),
            "machinePartsFinishLogId": 0,"finishLogIdStart": 0,"finishLogIdEnd": 0,
            "endTime": noPartThisHour['endTime'].max(),"partsNumber": 0,
            "partsName": '-',"patrsCycleTime": 0,"isDelete": 0,"updateTime ": 0,
            "currentOrderStatus ": 0,"currentOrderMachineStatus": 0,"timeDiff": 0,
            "runningTime": 0,"partsCanBeProduce": 0,"actualProduction": extraParts,
            "goodPartsReported": 0,"totalPartsMade": 0,"maxCycle": 0,"actualCycle": 0,
            "maxThroughput": 0,"actualThroughput": 0,"opportunityGap": 0}

def processMachine( machineId,engine, procTime,localMachineDb, machineTable,database,analyticsConfig):
    ''' to process part analytics on all facory'''

    machineType = machineTable.loc[machineTable[C.MCMACHINEID]==machineId,'isDataGet'].iloc[0] #get machine type
    partsLog ,firstPartTime = readPartlog(engine,machineId, procTime ) #get part log data



    # remove deleted log
    orderDeletedAll = readTableFromDb(engine, queryString=f''' select *  from currentPartDeleteLog where machineId = {machineId} ''')
    consoleLog('partsLog before delete delted log' , partsLog, mId= machineId, db = database, tim= procTime,fm='part',level='Info')
    partsLog = removeDeletedRows(orderDeletedAll, partsLog,machineId,database,procTime)
    consoleLog('partsLog after delete delted log' , partsLog, mId= machineId, db = database, tim= procTime,fm='part',level='Info')



    lastTimeFromPartLog = procTime
    if not isinstance(partsLog, str):
        if not partsLog.empty:
            lastTimeFromPartLog = partsLog[partsLog['machinePartsStatus'] == '0']['endTime'].max()
    consoleLog('last time in part log is ', lastTimeFromPartLog, mId=machineId,db=database,tim=procTime,fm='part',level='Info')


    partDetails = readTableFromDb(engine,queryString=f''' SELECT machinePartsId, partsNumber, partsName,patrsCycleTime, isDelete,updateTime,currentOrderStatus,currentOrderMachineStatus FROM machineParts where machineId ={machineId}; ''' )
    partsLog = pd.merge(partsLog, partDetails, on=['machinePartsId'])
    curruntOrderPart = partDetails[(partDetails['currentOrderStatus']=='1')]
    isPartINcurruntOrder = not curruntOrderPart.empty # if empty there is no part in currunt order , elase there is part
    curruntorderPartAddedTime = curruntOrderPart['updateTime'].max()
    # createRunningTable(partsLog,partDetails,machineTable,machineId,engine,localDb,localMachineDb, procTime )

    finishPartsAll = readTableFromDb(engine, queryString=f'''SELECT * FROM machinePartsFinish where machineId = {machineId} order by insertTime desc ;''')
    finishPartsAll['correctParts'] = finishPartsAll['correctParts'].astype(int)
    finishPartsAll['scrapParts'] = finishPartsAll['scrapParts'].astype(int)



    # to check whene there is no part in currunt order
    noPartInCurruntOrderTime = readnoPartInCurruntOrderTime(engine,machineId,isPartINcurruntOrder,curruntorderPartAddedTime,procTime  )
    maxTimeInSensor = getMaxTimeInsensor(machineId,engine, procTime, machineType)



    consoleLog('maxTimeInSensor is ', maxTimeInSensor, mId= machineId, db = database,tim=procTime,fm='part',level='Info')
    consoleLog('noPartInCurruntOrderTime' , noPartInCurruntOrderTime, mId= machineId, db = database, tim= procTime,fm='part',level='Info')
    consoleLog('firstPartTime', firstPartTime, mId= machineId, db = database, tim= procTime,fm='part',level='Info')
    consoleLog('isPartINcurruntOrder', isPartINcurruntOrder, mId= machineId, db = database, tim= procTime,fm='part',level='Info')
    consoleLog('curruntOrderPart', curruntOrderPart, mId= machineId, db = database, tim= procTime,fm='part',level='Info')
    consoleLog('curruntorderPartAddedTime', curruntorderPartAddedTime, mId= machineId, db = database, tim= procTime,fm='part',level='Info')





    startTime = getStartTime(machineId,machineTable,database,procTime,engine,analyticsConfig,machineType)
    startTimeInitial = startTime
    consoleLog('startCalculationFrom ', startTime, mId= machineId, db = database, tim= procTime,fm='part',level='Info' )
    # if (procTime-startTime).total_seconds() >2592000:
    #     startTime = procTime
    #     consoleLog('there is more data to process so skipped', mId= machineId, db = database, tim= procTime)
    count = 0
    countLimit = 200
    partlogNew = pd.DataFrame()
    fullsignalTable = readSignalTable(machineType,engine,machineId, startTime, procTime  )
    # startTime = datetime(year=2022, month=9, day=9, hour=8)
    while startTime <= procTime:
        endTime = startTime+dt.timedelta(hours=1)
        partLogThisHour = pd.DataFrame()
        noPartThisHour = pd.DataFrame()
        print(startTime,endTime) #,  mId= machineId, db = database, tim= procTime



        if machineType not in ['2','4']:
            if startTime>lastTimeFromPartLog:
                consoleLog(f'for setapp machine there is no part after {lastTimeFromPartLog} , but given time {startTime} to process. ', mId=machineId, db=database, tim=procTime,fm='part',level='Info')
                break

        if not isinstance(partsLog, str):
            if not partsLog.empty:
                partLogThisHour = partsLog[(partsLog['endTime'] >= startTime) & (partsLog['insertTime'] < endTime) & (partsLog['machinePartsStatus'] == '0') ]
            else:
                #there is no any part added in this machine till now
                if machineType not in ['2','4']:
                    # there is no part added in this machine and machine is not of type io or mt connect
                    # nothing to do here
                    startTime = procTime #this will end this loop






        if not partLogThisHour.empty:
            partLogThisHour.loc[partLogThisHour['insertTime'] <startTime, 'insertTime'] = startTime
            partLogThisHour.loc[partLogThisHour['endTime'] >endTime, 'endTime'] = endTime



            partLogThisHour['timeDiff'] =  (partLogThisHour['endTime']-partLogThisHour['insertTime']).dt.total_seconds()

            #for no stacklight machine production time is running time
            # and for othere machine type also assign production time as running time to avoid running time column not available error
            partLogThisHour['runningTime'] = partLogThisHour['timeDiff']

            signalTable = pd.DataFrame()
            # read prelim clean/signal table for machine
            signalTable = readPartialSignalTable(machineType, startTime, procTime, fullsignalTable  )

            if machineType  not in ['4','2', '3']: #if machine in not no-stacklight type
                prelimClean = getCleanTable(startTime, procTime,machineId, localMachineDb)


                prelimClean = prelimClean[[C.TIMEORIGINAL,'nOriginalTime', 'timeDiff','state','machineId', 'logId', 'color' ]]
                consoleLog('prelimClean is ', prelimClean, mId=machineId, db=database, tim=procTime,fm='part',level='Info')
                prelimClean[C.TIMEORIGINAL] = pd.to_datetime(prelimClean[C.TIMEORIGINAL])
                prelimClean['nOriginalTime'] = pd.to_datetime(prelimClean['nOriginalTime'])
                # get running time from prelim clean table
                partLogThisHour['runningTime'] = partLogThisHour.apply(lambda X: runningTime(X['insertTime'], X['endTime'], prelimClean), axis=1)










            partLogThisHour = calculateHoursData(partLogThisHour,machineType, machineId,database,procTime ,signalTable)
            consoleLog(f''' from {startTime} to {endTime} evaluate part is present processed data is {partLogThisHour}''', mId= machineId, db = database, tim= procTime,fm='part',level='Info')


        if machineType in ['2','4']:
            if maxTimeInSensor > startTime:
                if not noPartInCurruntOrderTime.empty:
                    noPartThisHour = noPartInCurruntOrderTime[(noPartInCurruntOrderTime['endTime'] >= startTime) & (noPartInCurruntOrderTime['startTime'] < endTime)  ]

                if not noPartThisHour.empty: #get data from sensor if there was no part in currunt order for this hour

                    signalTable = pd.DataFrame()
                    signalTable = readPartialSignalTable(machineType,startTime, procTime, fullsignalTable )






                    noPartThisHour.loc[noPartThisHour['startTime'] <startTime, 'startTime'] = startTime
                    noPartThisHour.loc[noPartThisHour['endTime'] >endTime, 'endTime'] = endTime

                    data = getPartcountFromSignals(machineType, noPartThisHour,machineId,database,procTime,signalTable , fromColumn= 'startTime', toColumn = 'endTime' )
                    extraParts = data['actualProduction'].sum()
                    if extraParts != 0:
                        tem = newEntryData(machineId,noPartThisHour,extraParts )
                        partLogThisHour = partLogThisHour.append(tem, ignore_index=True)
                        consoleLog(f''' from {startTime} to {endTime} evaluate there is no part in currunt order {noPartThisHour} and
                                   created {extraParts} parts''', mId= machineId, db = database, tim= procTime,
                                   fm='part',level='Info')
                    else:
                        consoleLog(f''' from {startTime} to {endTime} evaluate there is no part and no signal entry''', mId= machineId, db = database, tim= procTime,fm='part',level='Info')
                else:
                    consoleLog(f''' from {startTime} to {endTime} noPartThisHour is empty''', mId= machineId, db = database, tim= procTime,fm='part',level='Info')

                isToProcessFurther = False
                if isinstance(firstPartTime, float):
                    isToProcessFurther = True # there is no part added in this machine so process from signal
                elif startTime<firstPartTime:
                    isToProcessFurther = True # if this time is below first part added time we still need to take data from signals

                if isToProcessFurther:
                    signalTable = pd.DataFrame()
                    signalTable = readPartialSignalTable(machineType,startTime, procTime,fullsignalTable  )


                    if signalTable.empty and isinstance(firstPartTime, float) :
                        consoleLog(f'from {startTime} to {endTime} there is no data fo part and there is no data in signal table ', mId= machineId, db = database, tim= procTime,fm='part',level='Info')
                        break




                    # Below part of code need to execute only if start time is below
                    # first part added time

                    # remove this condition and try cach , its just added to create log
                    # if not(noPartThisHour.empty):
                    #     consoleLog('noPartThisHour is not empty', sublavel=True)
                    #     try:
                    #         noPartThisHour['startTime'] = [startTime]
                    #     except Exception as e:
                    #         consoleLog('error while part analytics ', e,sublavel=True)


                    noPartThisHour = pd.DataFrame()
                    noPartThisHour['startTime'] = [startTime]
                    if isinstance(firstPartTime, float):
                        noPartThisHour['endTime'] = [endTime]
                    else:
                        if endTime<firstPartTime:
                            noPartThisHour['endTime'] = [endTime]
                        else:
                            noPartThisHour['endTime'] = [firstPartTime]
                    data = getPartcountFromSignals(machineType,database ,noPartThisHour,machineId,procTime,signalTable, fromColumn= 'startTime', toColumn = 'endTime' )


                    extraParts = data['actualProduction'].sum()
                    if extraParts != 0:
                        tem = newEntryData(machineId,noPartThisHour,extraParts )
                        partLogThisHour = partLogThisHour.append(tem, ignore_index=True)
                        consoleLog(f''' from {startTime} to {endTime} evaluate this time is below first part time  and created {extraParts} parts ''',
                                   noPartThisHour, mId= machineId, db = database, tim= procTime,fm='part',level='Info')
                    else:
                        consoleLog(f''' from {startTime} to {endTime} evaluate this time is below first part time  and created {extraParts} parts''',
                                   noPartThisHour, mId= machineId, db = database, tim= procTime,fm='part',level='Info')



            else:
                print('no log in sensor after start time',startTime ) #, mId= machineId, db = database, tim= procTime


        partlogNew = partlogNew.append(partLogThisHour)
        if count>countLimit:
            if partlogNew.empty:
                countLimit = countLimit+200
            else:
                consoleLog(f'processed count exceed {countLimit} breck loop ',mId= machineId, db = database, tim= procTime ,fm='part',level='Warning' )
                break
        startTime = startTime+dt.timedelta(hours=1)
        count += 1


    if not partlogNew.empty:
        consoleLog(partlogNew,mId= machineId, db = database, tim= procTime,fm='part',level='Info' )
        # emittMethod(socket,'Analytics status', {"factoryId": database[-1],"machineId":int(machineId), "type":"partAnalytics","status":1  } )
        partlogNew = partlogNew[["machineId","machinePartsId","insertTime",
                                 "endTime","partsNumber","partsName","patrsCycleTime",
                                 "timeDiff","runningTime","partsCanBeProduce",
                                 "actualProduction","maxThroughput",
                                 "actualThroughput","opportunityGap"]]


        runQuery(engine, [f'''CREATE  TABLE IF NOT EXISTS `{machineId}partsAnalytics` (
                        `machineId` int(6) DEFAULT NULL,
                        `machinePartsId` int(6) DEFAULT NULL,
                        `insertTime` datetime DEFAULT NULL,
                        `endTime` datetime DEFAULT NULL,
                        `partsNumber` varchar(255) DEFAULT NULL,
                        `partsName` varchar(255) DEFAULT NULL,
                        `patrsCycleTime` int(8) DEFAULT NULL,
                        `timeDiff` double DEFAULT NULL,
                        `runningTime` double DEFAULT NULL,
                        `partsCanBeProduce` double DEFAULT NULL,
                        `actualProduction` double DEFAULT NULL,
                        `maxThroughput` double DEFAULT NULL,
                        `actualThroughput` double DEFAULT NULL,
                        `opportunityGap` double DEFAULT NULL
                        ) ENGINE=InnoDB DEFAULT CHARSET=utf8;'''])
        runQuery(engine, [f"delete from {machineId}partsAnalytics where insertTime >= '{startTimeInitial}';"])
        storeTableToDb(partlogNew, f'{machineId}partsAnalytics',engine, indexBool=False, ifExists='append')

        # emittMethod(socket,'Analytics status', {"factoryId": database[-1],"machineId":int(machineId), "type":"partAnalytics","status":0  } )
