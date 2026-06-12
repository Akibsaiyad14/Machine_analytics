''' This script have all functions used for part analytics'''

from datetime import datetime
import datetime as dt
import time
import traceback
import math
import json
import os
import socketio
from sqlalchemy import create_engine
import pandas as pd
import numpy as np
try:
    import config as C
except Exception as e:
    import partAnalyitcs_test.config as C

pd.set_option('display.max_columns', 500)

# Ignore all warning from pandas
pd.options.mode.chained_assignment = None  # default='warn'

def measureExecutionTime(func):
    ''' using as a Decorater to measure the execution time of functions'''
    def wrapper(*args, **kwargs):
        # sT = time.time()
        result = func(*args, **kwargs)
        # consoleLog(f"Function {func.__name__} took {time.time()- sT} seconds to execute")
        return result
    return wrapper


def consoleLogTitle(msg):
    """
    Customized print function for printing titles.

    Parameters:
    - msg (str): Title message to be printed.

    Returns:
    None

    This function prints a customized title message surrounded by '#' characters.
    Additionally, it appends the title message to the 'log/log_<current_date>.txt' file.

    """
    if C.SHALLOWDEBUG or C.DEBUG:
        print('#'*50)
        print(' '*5 + msg)
        print('#'*50)

    with open(f"log/log_{time.strftime('%d_%b_%Y')}.txt",'a',encoding = "utf-8") as f:
        line = '\n' + '#'*50+'\n'
        line =  line+ ' '*5 + msg + '\n'
        line =  line+'#'*50 +'\n'

        f.write(line)


def consoleLog(*msg, mId='', db='', tim='', err=False ,fm='',level = 'Info'):
    """
    Consolidate and log messages to the console and files.

    Parameters:
    - msg: Variable number of message strings to be logged.
    - mId : Machine ID for logging (optional).
    - db (str): Database name for logging.
    - tim: Timestamp for logging.
    - err (bool): If True, indicates an error log.
    - fm (str): Log source or function name (optional).
    - level (str): Log level, default is 'Info'.

    Returns:
    None

    This function prints log messages with a specified log level and additional information.
    It writes the log message to a daily log file in the 'log' directory, and if an error occurs,
    it writes the error message to a separate error log file in the 'log/Error_log' directory.

    """
    if C.DEBUG:
        print(f'{level}', end=' ')
        for i in msg:
            print(i, end=' ')
        print()
        print()

    logLine = f'[{tim}-{db}-{mId}-{fm}-{level}]\n {" ".join(map(str, msg))}\n\n'

    logDir = os.path.join("log", db)
    os.makedirs(logDir, exist_ok=True)

    logFilepath = os.path.join(logDir, f"{mId}_log_{time.strftime('%d_%b_%Y')}.txt" if mId else f"log_{time.strftime('%d_%b_%Y')}.txt")

    with open(logFilepath, 'a', encoding = "utf-8") as f:
        f.write(logLine)

    if err:
        errorLogDir = os.path.join("log", "Error_log", db)
        errorLogFilepath = os.path.join(errorLogDir, f"Error_in_{mId}_log_{time.strftime('%d_%b_%Y')}.txt")

        os.makedirs(errorLogDir, exist_ok=True)

        with open(errorLogFilepath, 'a', encoding = "utf-8") as f:
            tracebackError = traceback.format_exc()
            f.write(logLine + tracebackError)

        # raise Exception('check there is an error')


# Socket functions

def connectSocket():
    """
    Make a connection with the Socket.IO server.

    Returns:
    SocketIO Client object: Socket.IO client object for the established connection.

    This function attempts to connect to the Socket.IO server using the specified configuration.
    If successful, it logs the connection information. If an error occurs, it logs the error.

    """
    try:
        sio = socketio.Client({"request_timeout":60})
        sio.connect('https://nyttdev.com:3006?application=python', transports='polling')
        consoleLog('socket connected', sio.sid,fm='part',level='Info')
        # changed to polling after 6-jun-2022 websocket was not working
        return sio
    except Exception as e1:
        consoleLog('error while connecting socket ', e1,fm='part',level='Error')

def disConnectSocket(socket):
    """
    Disconnect from the Socket.IO server and sleep for 1 second.

    Parameters:
    - socket: SocketIO Client object to be disconnected.

    Returns:
    None

    This function disconnects from the Socket.IO server, sleeps for 1 second to ensure
    that all processes complete before disconnecting, and logs relevant information.
    If an error occurs during disconnection, it logs the error.

    """
    try:
        time.sleep(1)
        consoleLog('socket disconnecting', socket.sid,fm='part',level='Info')
        socket.disconnect()
        consoleLog('socket after disconnect', socket.sid,fm='part',level='Info')
    except Exception as e2:
        consoleLog('error while disconnecting socket ', e2,fm='part',level='Error')

def soocketCallBack(*ags, **kwags):
    """
    Callback function for handling data sent from the socket.

    Parameters:
    - *ags: Variable number of positional arguments.
    - **kwags: Variable number of keyword arguments.

    Returns:
    None

    This function logs information about the data received from the socket.

    """

    consoleLog('data sent msg from call back', ags, kwags,fm='part',level='Info')

def emittMethod(socket, method, data):
    """
    Emit a method with given data to the Socket.IO server.

    Parameters:
    - socket: SocketIO Client object.
    - method (str): Method to be emitted.
    - data: Data to be sent with the method.

    Returns:
    None

    This function converts the data to JSON format, emits the specified method with the data
    to the Socket.IO server, and logs relevant information. If an error occurs during emission,
    it logs the error.

    """
    try:
        data = json.dumps(data)
        socket.emit(method,data = data,callback=soocketCallBack )
        consoleLog(method, 'emitted',fm='part',level='Info')
    except Exception as e3:
        consoleLog('error while emmiting method ', e3, data,fm='part',level='Error')

def makeConnection(username, password, host, port=3306, database=''):
    """
    Make a connection with the database using SQLAlchemy.

    Parameters:
    - username (str): Username for database authentication.
    - password : Password for database authentication.
    - host (str): Database host address.
    - port (int): Port number for the database connection (default is 3306).
    - database (str): Name of the database to connect to.

    Returns:
    SQLAlchemy engine object: Engine object for the established database connection.

    This function creates a connection to a MySQL database using the provided credentials.
    It returns an SQLAlchemy engine object for interacting with the database.

    """
    # from urllib.parse import quote
    # password = quote(password)
    port = str(port)
    engine = create_engine(f'mysql+mysqlconnector://{username}:{password}@{host}:{port}/{database}')
    return engine

def readTableFromDb(engine, tableName=None, queryString=None):
    """
    Read table from the database and return a pandas DataFrame.

    Parameters:
    - engine: SQLAlchemy engine object for database connection.
    - tableName (str): Name of the table to be read.
    - queryString (str): SQL query string to be executed for reading.

    Returns:
    pandas.DataFrame or str: DataFrame containing the table data if successful, 'notExists' if an error occurs.

    This function reads data from the specified table or executes the provided query using the given database engine.
    It returns a pandas DataFrame with the retrieved data.
    If an error occurs during the execution, the function prints the error and returns 'notExists'.

    """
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
    except Exception as e4:
        if tableName  in ["prelim", "prelimClean"]:
            print('error while reading table part analytics',e4)
        return 'notExists'

    return None

def storeTableToDb(df, name, engine, ifExists='replace', indexBool=False, dType=None):
    """
    Store a DataFrame to a database table.

    Parameters:
    - df: pandas DataFrame to be stored.
    - name (str): Name of the table to store the DataFrame.
    - engine: SQLAlchemy engine object for database connection.
    - ifExists (str): Action to take if the table already exists ('fail', 'replace', 'append').
    - indexBool (bool): Whether to include the DataFrame index as a column in the table.
    - dType: Dictionary specifying data types for columns in the table.

    Returns:
    None

    This function attempts to store a DataFrame to a database table using the specified engine and parameters.
    It retries up to three times in case of an error, logging warnings and errors as needed.

    """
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
            consoleLog('Error while storing table to database ', name, e4, 'attmept', attmept,err=True,fm='part',level='Error')

def runQuery(engine,  queryList = [], isLog=False, ismulti= False):
    """
    Run a list of queries in the database.

    Parameters:
    - engine: SQLAlchemy engine object for database connection.
    - queryList (list): List of queries to be executed.
    - isLog (bool): If True, print each query to the console.
    - ismulti (bool): If True, execute multiple SQL statements as a single string.

    Returns:
    None

    This function executes a list of queries in the specified database engine.
    It can print each query to the console if isLog is True, and it can handle multiple SQL statements
    as a single string if ismulti is True.

    """

    query =''
    try:
        with engine.connect() as con:
            for query in queryList:
                if isLog:
                    print(query)
                con.execute(query,  multi=ismulti)
    except Exception as e5:
        if isLog:
            consoleLog('Fail to run qury', ismulti,query, e5,err=True,fm='part',level='Error')

# analytics function
@measureExecutionTime
def getCleanTableIo(fromTime,machineId, localDb):
    """
    Read a table from the local database.

    Parameters:
    - fromTime : Timestamp indicating the starting time for data retrieval.
    - machineId : Identifier for the machine.
    - localDb: SQLAlchemy engine object for the local database connection.

    Returns:
    pandas.DataFrame: DataFrame containing the retrieved table data.

    This function constructs and executes SQL queries to retrieve data from the local database.
    It combines two query results and ensures proper data types for the DataFrame.

    """
    betalogQury = f'''SELECT * FROM `{machineId}prelimCleanBetaDetectionLog` WHERE `originalTime`> '{fromTime}' AND machineId={machineId} ORDER BY `originalTime` DESC limit 150000'''
    # betalogQury = f'''SELECT * FROM `betaDetectionLog` WHERE `originalTime` BETWEEN '{fromTime}' AND '{toTime}' AND machineId={machineId} ORDER BY `betaDetectionLog`.`originalTime` DESC'''
    # consoleLog(betalogQury,tim=procTime,mId=machineId, db= engine.url.database,fm='part')
    betaLog = readTableFromDb(localDb, queryString=betalogQury)

    betalogQury2 = f'''SELECT * FROM `{machineId}prelimCleanBetaDetectionLog` WHERE `originalTime`<= '{fromTime}' AND machineId={machineId} ORDER BY `originalTime` DESC limit 10'''
    # consoleLog(betalogQury2,tim=procTime,mId=machineId, db= engine.url.database,fm='part')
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

@measureExecutionTime
def getCleanTableMtconnect(fromTime, machineId, localDb):
    """
    Read a table from the local database.

    Parameters:
    - fromTime : Timestamp indicating the starting time for data retrieval.
    - machineId : Identifier for the machine.
    - localDb: SQLAlchemy engine object for the local database connection.

    Returns:
    pandas.DataFrame: DataFrame containing the retrieved table data.

    This function constructs and executes SQL queries to retrieve data from the local database.
    It combines two query results and ensures proper data types for the DataFrame.

    """
    betalogQury = f'''SELECT * FROM `{machineId}prelimCleanBetaDetectionLog` WHERE `originalTime`> '{fromTime}' AND machineId={machineId} ORDER BY `originalTime` DESC limit 150000'''
    # betalogQury = f'''SELECT * FROM `betaDetectionLog` WHERE `originalTime` BETWEEN '{fromTime}' AND '{toTime}' AND machineId={machineId} ORDER BY `betaDetectionLog`.`originalTime` DESC'''
    # consoleLog(betalogQury, mId=machineId, db= engine.url.database,fm='part')
    betaLog = readTableFromDb(localDb, queryString=betalogQury)

    betalogQury2 = f'''SELECT * FROM `{machineId}prelimCleanBetaDetectionLog` WHERE `originalTime`<= '{fromTime}' AND machineId={machineId} ORDER BY `originalTime` DESC limit 10'''
    # consoleLog(betalogQury2, mId=machineId, db= engine.url.database,fm='part')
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

@measureExecutionTime
def getCleanTable(fromTime, toTime, machineId,localMachineDb):
    """
    Read a table from the local database.

    Parameters:
    - fromTime : Timestamp indicating the starting time for data retrieval.
    - toTime : Timestamp indicating the ending time for data retrieval.
    - machineId : Identifier for the machine.
    - localMachineDb: SQLAlchemy engine object for the local machine database connection.

    Returns:
    pandas.DataFrame: DataFrame containing the retrieved table data.

    This function constructs and executes SQL queries to retrieve data from the local machine database.
    It combines two query results and ensures proper data types for the DataFrame.

    """

    betalogQury = f'''SELECT * FROM `{machineId}prelimCleanBetaDetectionLog` WHERE `originalTime`> '{fromTime}' AND `originalTime`<= '{toTime}' AND machineId={machineId} ORDER BY `originalTime` DESC limit 150000'''
    # betalogQury = f'''SELECT * FROM `betaDetectionLog` WHERE `originalTime` BETWEEN '{fromTime}' AND '{toTime}' AND machineId={machineId} ORDER BY `betaDetectionLog`.`originalTime` DESC'''
    # consoleLog(betalogQury, mId=machineId, db=engine.url.database, tim=procTime,fm='part')
    betaLog = readTableFromDb(localMachineDb, queryString=betalogQury)

    betalogQury2 = f'''SELECT * FROM `{machineId}prelimCleanBetaDetectionLog` WHERE `originalTime`<= '{fromTime}' AND machineId={machineId} ORDER BY `originalTime` DESC limit 10'''
    # consoleLog(betalogQury2, mId=machineId, db=engine.url.database, tim=procTime,fm='part')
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

@measureExecutionTime
def runningTime(start, end, cleanTable):
    """
    Calculate the running time between given start and end times.

    Parameters:
    - start (datetime): The starting timestamp for calculating running time.
    - end (datetime): The ending timestamp for calculating running time.
    - cleanTable (DataFrame): DataFrame containing clean data.

    Returns:
    float: Running time in seconds.

    This function filters the cleanTable DataFrame based on the specified time range and calculates the running time.
    If there is a gap in the data before the start time, it considers the last entry in that gap and adjusts the time difference accordingly.

    """
    # global runningTable

    data = cleanTable[(cleanTable[C.TIMEORIGINAL] >=start)&(cleanTable['nOriginalTime'] <= end) ]
    data2 = cleanTable[cleanTable[C.TIMEORIGINAL] <start]
    if not data2.empty:
        data2 = data2.sort_values([C.TIMEORIGINAL], ascending=[True])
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
    return sum1

@measureExecutionTime
def splitHourlyNew(col1, col2, data):
    """
    Split entries hour-wise.

    Parameters:
    - col1 : Name of the first datetime column.
    - col2 : Name of the second datetime column.
    - data (DataFrame): DataFrame containing the data to be split.

    Returns:
    pandas.DataFrame: DataFrame with split entries.

    This function creates hourly ranges between start_time and end_time for each entry in the input DataFrame.

    """

    def createRange(sr):
        """Return all pairwise hours between start_time and end_time."""
        dtl = pd.date_range(sr[col1].floor("H"),
                            sr[col2].ceil("H"),
                            freq="H").tolist()
        dtl[0] = sr[col1]
        dtl[-1] = sr[col2]
        return list(zip(dtl[0:-1], dtl[1:]))

    pairs = data.apply(createRange, axis="columns").explode()

    # Build output dataframe from list 'pairs'
    out = pd.DataFrame(pairs.tolist(),
                    columns=["start_time", "end_time"],
                    index=pairs.index)

    # Merge with 'df1'
    out = data.join(out).reset_index(drop=True)
    out[col1]= out['start_time']
    out[col2]= out['end_time']
    out.drop(['start_time', 'end_time'], axis=1,inplace=True)
    return out

@measureExecutionTime
def removeDeletedRows(machineId,engine,deleteOrderTable, table,procTime):
    """
    Remove deleted rows from a table.

    Parameters:
    - machineId : ID of the machine.
    - engine: Database engine.
    - deleteOrderTable (DataFrame): DataFrame containing information about deleted orders.
    - table (DataFrame): DataFrame from which rows need to be removed.
    - procTime: Process time.

    Returns:
    pandas.DataFrame: DataFrame with deleted rows removed.

    This function removes rows from the input 'table' where the corresponding orders are marked as deleted in 'deleteOrderTable'.

    """
    # deleating entry from machinePartsFinish where order is deleted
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
        consoleLog('error while delete order functionality',e6, mId=machineId,db=engine.url.database,tim=procTime,err=True,fm='part',level='Error')
    return table

@measureExecutionTime
def calculateReportedParts(oneRow,finishPartsAll):
    """
    Calculate reported parts based on the provided input parameters.

    Parameters:
    - oneRow (pd.Series): A Pandas Series containing information about a specific production run.
      It should include the following columns:
        - 'finishLogIdStart': Start ID of the finishing log.
        - 'finishLogIdEnd': End ID of the finishing log.
        - 'machinePartsId': ID of the machine part.
        - Other relevant columns like 'machineId', 'insertTime', 'endTime', 'partsName', etc.

    - finishPartsAll (pd.DataFrame): A Pandas DataFrame containing information about all finished parts.
      It should include the following columns:
        - 'machinePartsFinishLogId': ID of the finishing log for machine parts.
        - 'machinePartsId': ID of the machine part.
        - 'correctParts': Number of correct parts produced.
        - 'scrapParts': Number of scrapped parts.
        - Other relevant columns like 'machineId', 'insertTime', 'orderReportType', etc.

    Returns:
    - correctParts (int): Total number of correct parts reported for the specified production run.
    - totalParts (int): Total number of parts (correct + scrapped) reported for the specified production run.
    """
    if oneRow['finishLogIdEnd'] == 0:
        reportedData = finishPartsAll[(finishPartsAll['machinePartsFinishLogId'] > oneRow['finishLogIdStart']) &
                                      (finishPartsAll['machinePartsId'] == oneRow['machinePartsId']) ]
    else:
        reportedData = finishPartsAll[(finishPartsAll['machinePartsFinishLogId'] > oneRow['finishLogIdStart']) &
                                      (finishPartsAll['machinePartsFinishLogId'] <= oneRow['finishLogIdEnd']) &
                                        (finishPartsAll['machinePartsId'] == oneRow['machinePartsId']) ]

    # consoleLog( f'''
    # machineId {oneRow['machineId']}
    # machinePartsId {oneRow['machinePartsId']}
    # insertTime {oneRow['insertTime']}
    # endTime {oneRow['endTime']}
    # partsName {oneRow['partsName']}
    # patrsCycleTime {oneRow['patrsCycleTime']}
    # timeDiff {oneRow['timeDiff']}
    # runningTime {oneRow['runningTime']}
    # finishLogIdEnd {oneRow['finishLogIdEnd']}
    # finishLogIdStart {oneRow['finishLogIdStart']}
    # reportedData is {reportedData[['machinePartsFinishLogId', 'machineId','machinePartsId', 'correctParts', 'scrapParts', 'scrapReasone', 'insertTime', 'orderReportType' ]]}
    # ''',     mId= oneRow['machineId'],db=database,tim=procTime,fm='part')
    if not reportedData.empty:
        correctParts = reportedData['correctParts'].sum()
        scrapParts = reportedData['scrapParts'].sum()
        totalParts = correctParts+ scrapParts
    else:
        correctParts = 1
        totalParts = 1
        scrapParts=0

    print(correctParts,scrapParts, totalParts )
    return correctParts, totalParts

@measureExecutionTime
def calculateHoursData(partsLog, machineType,signalTable,finishPartsAll):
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


    dayThrouputMax = 0
    dayThrouputActual = 0
    dayCycleMax = 0
    dayCycleActual =0
    dayProductionTime = 0
    dayRunningTime = 0
    dayProductivity = 0
    dayOpprtunityGap = 0
    dayPartsProduce = 0

    # OEE data
    # goodPartsReported =0
    # totalPartsMade = 0
    availability = 0
    performance = 0
    quality = 1
    oee =0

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
            partsLog = getPartcountFromSignals(machineType, partsLog,signalTable )
        else:
            partsLog['actualProduction'] = partsLog['runningTime']/partsLog['patrsCycleTime']
            # partsLog['actualProduction'] =partsLog['actualProduction']#.map(math.floor)

        partsLog[['goodPartsReported','totalPartsMade']] = partsLog.apply(lambda x: calculateReportedParts(x, finishPartsAll),axis=1, result_type='expand')

        # Cycle actual and ideal
        partsLog['maxCycle'] = partsLog['partsCanBeProduce']
        partsLog['actualCycle'] = partsLog['actualProduction']

        # Throughput actual and ideal
        partsLog['maxThroughput'] = ((partsLog['timeDiff']/partsLog['patrsCycleTime'])*(3600/partsLog['timeDiff']))/3600
        partsLog['maxThroughput'] =(partsLog['maxThroughput']*3600).map(math.floor)



        # partsLog['actualThroughput'] = ((partsLog['actualProduction'])*(3600/partsLog['timeDiff']))
        partsLog['actualThroughput'] = ((partsLog['actualProduction'])*(3600/partsLog['timeDiff']))/3600
        partsLog['actualThroughput'] =(partsLog['actualThroughput']*3600).map(math.floor)


        partsLog['opportunityGap'] = partsLog['maxCycle']- partsLog['actualCycle']
        partsLog['opportunityGap'] = np.where((partsLog['opportunityGap']<0) ,0,partsLog['opportunityGap']  )

        partsLog['Performance'] = (partsLog['patrsCycleTime'])*(partsLog['actualCycle'])
        partsLog['Performance'] = partsLog['Performance']/partsLog['runningTime']
        partsLog['Performance'] = np.where((partsLog['runningTime']==0) ,0,partsLog['Performance']  )



        partsLog["dayThrouputMax"] = 0
        partsLog["dayThrouputActual"] = 0
        partsLog["dayCycleMax"] = 0
        partsLog["dayCycleActual"] = 0
        partsLog["dayProductionTime"] = 0
        partsLog["dayRunningTime"] = 0
        partsLog["dayProductivity"] = 0
        partsLog["dayOpprtunityGap"] = 0
        partsLog["dayPartsProduce"] = 0
        partsLog["date"] = 0
        partsLog["hour"] = 0




        dayThrouputMax = partsLog["maxThroughput"].mean()
        dayThrouputActual = partsLog["actualThroughput"].mean()
        dayCycleMax =partsLog["maxCycle"].sum()
        dayCycleActual =partsLog["actualCycle"].sum()
        dayProductionTime =partsLog["timeDiff"].sum()
        dayRunningTime = partsLog["runningTime"].sum()
        dayProductivity = ((partsLog["runningTime"].sum())/(partsLog["timeDiff"].sum()))*100
        dayOpprtunityGap =partsLog['opportunityGap'].sum()
        dayPartsProduce =partsLog['actualProduction'].sum()

        performance = 0
        if dayRunningTime !=0:
            # (cycle time* actual parts)/running time
            performance = ((partsLog['patrsCycleTime'].mean() * dayCycleActual)/dayRunningTime)/100

        # OEE data
        # goodPartsReported =partsLog['goodPartsReported'].max()
        # totalPartsMade = partsLog['totalPartsMade'].max()
        # Availability = dayRunningTime/dayProductionTime
        # Quality = goodPartsReported/totalPartsMade
        # OEE = Availability*Performance*Quality
        return  dayThrouputMax,dayThrouputActual,dayCycleMax,dayCycleActual,dayProductionTime,dayRunningTime,dayProductivity,dayOpprtunityGap,dayPartsProduce, availability, performance,quality,oee
    else:
        return dayThrouputMax,dayThrouputActual,dayCycleMax,dayCycleActual,dayProductionTime,dayRunningTime,dayProductivity,dayOpprtunityGap,dayPartsProduce, availability, performance,quality,oee

@measureExecutionTime
def getPartcountFromSignals(machineType, partsLog,signalTable, fromColumn='insertTime', toColumn='endTime'):
    """
    Get part count from signals for the specified machine type and time range.

    Parameters:
    - machineType (str): Type of the machine. Supported values are '2' for mtConnect and '4' for Io machine.
    - partsLog (DataFrame): A Pandas DataFrame containing information about parts production.
      It should include columns like 'insertTime', 'endTime', and other relevant information.
    - signalTable (DataFrame): A Pandas DataFrame containing information about signals.
      It should include columns like 'originalTime' and other relevant information.

    Optional Parameters:
    - fromColumn : The column in partsLog representing the start time of the production run (default is 'insertTime').
    - toColumn : The column in partsLog representing the end time of the production run (default is 'endTime').

    Returns:
    - partsLog (DataFrame): Updated partsLog DataFrame with an additional column 'actualProduction' representing
      the count of parts based on signals for each production run.
    """
    def singnalQuary(data):
        """
        Helper function to query the signalTable for the count of parts within the specified time range.

        Parameters:
        - data (Series): A Pandas Series containing information about a specific production run.

        Returns:
        - count (int): Count of parts based on signals within the specified time range.
        """
        # consoleLog('quaryData', data[fromColumn],data[toColumn] )
        # consoleLog('quary', f''' SELECT count(Partcount) FROM mtConnect where machineId = {machineId}  and Partcount= '1' and originalTime between '{ data[fromColumn]}' and '{ data[toColumn]}' ; ''')
        count = 0
        try:

            count = signalTable[(data[fromColumn]<=signalTable['originalTime']) & (signalTable['originalTime']<data[toColumn])]['originalTime'].count()
        except Exception as e7:
            print(e7)
        return count

    if machineType =='2': #mtConnect
        partsLog['actualProduction'] = partsLog.apply(singnalQuary,axis=1)

        # consoleLog('in getPartcountFromSignals function Total leanth of input table is ', len(table),table)

    elif machineType =='4': #Io machine
        partsLog['actualProduction'] = partsLog.apply(singnalQuary,axis=1)

        # consoleLog('in getPartcountFromSignals function Total leanth of input table is ', len(table),table)


    return partsLog

@measureExecutionTime
def createRunningTable(partsLog,partDetails,machineTable,machineId,engine,localDb,localMachineDb,procTime):
    """
    Create a running table based on the provided input parameters.

    Parameters:
    - partsLog (DataFrame): A Pandas DataFrame containing information about parts production.
      It should include columns like 'insertTime', 'endTime', 'machinePartsStatus', and other relevant information.
    - partDetails (DataFrame): A Pandas DataFrame containing details about machine parts.
      It should include columns like 'currentOrderStatus', 'machinePartsId', and other relevant information.
    - machineTable (DataFrame): A Pandas DataFrame containing information about machines.
      It should include columns like 'MCMACHINEID', 'isDataGet', and other relevant information.
    - machineId : ID of the machine for which the running table is being created.
    - engine: engine for database operations.
    - localDb: Local database for reading tables.
    - localMachineDb: Local machine database for reading tables specific to the machine.
    - procTime: Processing time.

    Returns:
    - None

    Note:
    This function  perform database operations to read and store data.
    """
    try:
        consoleLog('creating running table ', mId=machineId, db=engine.url.database, tim=procTime,fm='part',level='Info')
        machineType = machineTable.loc[machineTable[C.MCMACHINEID]==machineId,  'isDataGet'].iloc[0]
        curruntOrderPart = partDetails[(partDetails['currentOrderStatus']=='1')].to_dict('records')[0]

        machinePartsFinish = readTableFromDb(localDb, queryString=f''' SELECT * FROM machinePartsFinish
                                             where machineId={machineId} and 
                                             machinePartsId = {curruntOrderPart['machinePartsId']} order 
                                             by machinePartsFinishLogId desc limit 1; ''')
        consoleLog('machinePartsFinish',machinePartsFinish,mId=machineId, db=engine.url.database, tim=procTime,fm='part',level='Info')
        consoleLog('CurruntOrderPart',curruntOrderPart, mId=machineId, db=engine.url.database, tim=procTime,fm='part',level='Info')


        # startTime may refered as last reported time but it don't have to exactly that
        if machinePartsFinish.empty:
            # if there is no entry of report and finish take min production time from part log
            startTime =  partsLog[ (partsLog['machinePartsId']==curruntOrderPart['machinePartsId'])& (partsLog['machinePartsStatus']=='0')]['insertTime'].min()
        else:
            # if there is entry of report and finish take max time from that table
            startTime =  pd.to_datetime(machinePartsFinish['insertTime']).max()


        # after checking partfinish table check delete log table if this part is deleted after start time take time from there
        consoleLog(f''' SELECT * FROM currentPartDeleteLog
                   where machineId={machineId} and 
                   partId = {curruntOrderPart['machinePartsId']} and 
                   partDeletedTime >'{startTime}' order 
                   by partDeletedTime desc limit 1; ''', mId=machineId, db=engine.url.database, tim=procTime,fm='part',level='Info')
        latestedDeletedLogOfCurruntOrderPart = readTableFromDb(engine, queryString=f''' SELECT * FROM currentPartDeleteLog
                                                               where machineId={machineId} and partId = {curruntOrderPart['machinePartsId']}
                                                               and partDeletedTime >'{startTime}' order by partDeletedTime desc limit 1; ''')
        if not latestedDeletedLogOfCurruntOrderPart.empty:
            consoleLog(f'there is deleted order after start time is {startTime} deleted log is {latestedDeletedLogOfCurruntOrderPart} ', mId=machineId, db=engine.url.database, tim=procTime,fm='part',level='Info')

            startTime =  partsLog[ (partsLog['machinePartsId']==curruntOrderPart['machinePartsId'])& (partsLog['machinePartsStatus']=='0')]['insertTime'].max()
            consoleLog(f'now new start time is {startTime} ', mId=machineId, db=engine.url.database, tim=procTime,fm='part',level='Info')




        consoleLog('startTime',startTime, mId=machineId, db=engine.url.database, tim=procTime,fm='part',level='Info')
        if machineType != '3':
            # create running waiting table only for setapp machines

            cleanTable = getCleanTable(startTime, procTime, machineId,localMachineDb)


            cleanTable = cleanTable[[C.TIMEORIGINAL,'nOriginalTime', 'timeDiff','state','machineId', 'logId', 'color' ]]
            # consoleLog('cleanTable is ', cleanTable,mId=machineId, db=engine.url.database,tim=procTime,fm='part')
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
            partsLog = splitHourlyNew(C.MACHINEPARTSLOGINSERTTIME, 'endTime', partsLog)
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

@measureExecutionTime
def updateDatainServer(startTime,dayThrouputMax,  dayThrouputActual,dayCycleMax,dayCycleActual,
                       dayProductionTime, dayRunningTime, dayProductivity, dayOpprtunityGap,
                       dayPartsProduce,availability ,performance,quality,oee,machineId  ):
    """
    Update data in the server database for the specified machine and time.

    Parameters:
    - startTime (datetime): The start time for which the data is being updated.
    - dayThrouputMax : Maximum throughput for the day.
    - dayThrouputActual : Actual throughput for the day.
    - dayCycleMax : Maximum cycle time for the day.
    - dayCycleActual : Actual cycle time for the day.
    - dayProductionTime : Total production time for the day.
    - dayRunningTime : Total running time for the day.
    - dayProductivity : Productivity for the day.
    - dayOpprtunityGap : Opportunity gap for the day.
    - dayPartsProduce : Number of parts produced for the day.
    - availability : Availability metric for the day.
    - performance : Performance metric for the day.
    - quality : Quality metric for the day.
    - oee : Overall Equipment Effectiveness (OEE) for the day.
    - machineId : ID of the machine.

    Returns:
    - deleteQuery : SQL query for deleting existing data for the specified time and machine.
    - inserQuery : SQL query for inserting updated data into the server database.
    """
    deleteQuery = f''' DELETE FROM `{machineId}partsLogAnalytics` WHERE dateHour = '{startTime}'; '''
    inserQuery = f''' INSERT INTO `{machineId}partsLogAnalytics`(`date`,`hour`,`dayThrouputMax`,
                    `dayThrouputActual`,`dayCycleMax`,`dayCycleActual`,`dayProductionTime`,
                    `dayRunningTime`,`dayProductivity`,`dayOpprtunityGap`,`dayPartsProduce`, 
                    `availability` ,`performance`,`quality`,`OEE` ,`dateHour`)
                    VALUES('{startTime.date()}',{startTime.hour},{dayThrouputMax },
                    {dayThrouputActual },{dayCycleMax },{dayCycleActual },{dayProductionTime },
                    {dayRunningTime},{dayProductivity },{dayOpprtunityGap },{dayPartsProduce },
                    {availability} ,{performance},{quality},{oee} ,'{startTime }'); '''
    # runQuery(engine, queryList=[deleteQuery, inserQuery], isLog=True)
    return deleteQuery, inserQuery

@measureExecutionTime
def resetPartAnalytics(resetTime,machine, engine, machineTable, machineId,procTime):
    """
    Reset part analytics for the specified machine and time.

    Parameters:
    - resetTime (datetime): The time from which part analytics should be reset.
    - machine : The machine identifier or prefix for the analytics table.
    - engine: engine for database operations.
    - machineTable (DataFrame): A Pandas DataFrame containing information about machines.
      It should include columns like 'MCMACHINEID', 'videoUploadedTime', and other relevant information.
    - machineId : ID of the machine.
    - procTime: Processing time.

    Returns:
    - startTime (datetime): The start time from which part analytics are reset.
    """
    runQuery(engine, queryList=[f''' delete FROM {machine}partsLogAnalytics where dateHour >=  '{resetTime}'; '''])
    startTime = readTableFromDb(engine, queryString=f''' SELECT dateHour FROM {machine}partsLogAnalytics order by dateHour desc limit 1 ''')

    if not isinstance(startTime, str):
        if startTime.empty:
            machineCreateDate = machineTable.loc[machineTable[C.MCMACHINEID]==machineId,  'videoUploadedTime'].iloc[0]
            machineCreateDate = machineCreateDate-dt.timedelta(hours=5)
            consoleLog('machineCreateDate',machineCreateDate.year,machineCreateDate.month,machineCreateDate.day, mId=machineId, db=engine.url.database,tim=procTime,fm='part',level='Info')

            startTime = datetime(year=machineCreateDate.year, month=machineCreateDate.month, day=1, hour=0)
        else:
            startTime = startTime.iloc[0,0]
    else:
        machineCreateDate = machineTable.loc[machineTable[C.MCMACHINEID]==machineId,  'videoUploadedTime'].iloc[0]
        machineCreateDate = machineCreateDate-dt.timedelta(hours=5)
        startTime = datetime(year=machineCreateDate.year, month=machineCreateDate.month, day=machineCreateDate.day, hour=0)

    return startTime

@measureExecutionTime
def getStartTime(machineId,machineTable,database,procTime,engine,analyticsConfig,machineType):
    """
    Get the start time for part analytics for the specified machine and conditions.

    Parameters:
    - machineId : ID of the machine.
    - machineTable (DataFrame): A Pandas DataFrame containing information about machines.
      It should include columns like 'MCMACHINEID', 'videoUploadedTime', and other relevant information.
    - database : Database name.
    - procTime: Processing time.
    - engine: engine for database operations.
    - analyticsConfig (dict): Configuration parameters for analytics.
      It should include keys like 'resetAnalytics', 'resetAnalyticsForDb', 'resetAnalyticsForMachineId', and 'resetAnalyticsDate'.
    - machineType : Type of the machine.

    Returns:
    - startTime (datetime): The start time for part analytics.
    """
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
        except Exception as e9:
            consoleLog('error in resetIfNeeded part analytics case 1',e9,mId= machineId, db = database, tim= procTime,err=True,fm='part',level='Error' )

        try:
            # case2: reset analytics is need if there is new entry with no-internet case
            if machineType =='2': #Mtconnect
                query =  f'''select * from mtConnectProduction where machineId = {machineId} and Partcount = '1' and addedTime >= '{startTime}' and addedTime <='{procTime}' '''
            if machineType =='4': #IOMachine
                query =  f'''select * from virtualMachineLog where machineId = {machineId} and parts = '1' and addedTime >= '{startTime}' and addedTime <='{procTime}' '''
            if machineType =='0': #setapp
                query =  f'''select * from betaDetectionLog where machineId = {machineId} and insertTime >= '{startTime}' and insertTime <='{procTime}' '''


            resetTime =  readTableFromDb(engine,queryString=query)

            consoleLog(f'Auto resetPartAnalytics case 2 resetTime {resetTime} Query {query}',mId= machineId, db = database, tim= procTime,fm='part',level='Info' )

            if not isinstance(resetTime, str):
                if not resetTime.empty:
                    resetTime = resetTime['originalTime'].min()
                    resetTime.replace(minute = 0, second= 0)
                    consoleLog(f'Auto resetPartAnalytics up to {resetTime}',mId= machineId, db = database, tim= procTime,fm='part' ,level='Info')
                    startTime = resetPartAnalytics(resetTime,machineId, engine,machineTable, machineId,procTime)
        except Exception as e11:
            if machineType == '3':
                consoleLog('No need of reset for nostacklight type machines', mId=machineId,db=database,tim=procTime,fm='part',level='Info')
            else:

                consoleLog('error in resetIfNeeded part analytics case 2',e11,mId= machineId, db = database, tim= procTime,err=True,fm='part',level='Error' )
        return startTime

    # get last entry from partsLogAnalytics , max time in this table is last analytics time
    # if this table is empty then take last analytics time from machine created time
    startTime = readTableFromDb(engine, queryString=f''' SELECT dateHour FROM {machineId}partsLogAnalytics order by dateHour desc limit 1 ''')
    # startTime = ''
    if not isinstance(startTime, str):
        if startTime.empty:
            machineCreateDate = machineTable.loc[machineTable[C.MCMACHINEID]==machineId,  'videoUploadedTime'].iloc[0]
            machineCreateDate = machineCreateDate-dt.timedelta(hours=5)
            consoleLog('machineCreateDate',machineCreateDate.year,machineCreateDate.month,machineCreateDate.day ,mId=machineId,db=database,tim=procTime,fm='part',level='Info' )

            startTime = datetime(year=machineCreateDate.year, month=machineCreateDate.month, day=1, hour=0)
        else:
            startTime = startTime.iloc[0,0]
    else:
        machineCreateDate = machineTable.loc[machineTable[C.MCMACHINEID]==machineId,  'videoUploadedTime'].iloc[0]
        machineCreateDate = machineCreateDate-dt.timedelta(hours=5)
        startTime = datetime(year=machineCreateDate.year, month=machineCreateDate.month, day=machineCreateDate.day, hour=0)


    # this is all for delete currunt order
    orderDeleted = readTableFromDb(engine, queryString=f''' select *  from currentPartDeleteLog where machineId = {machineId} and partDeletedTime > '{startTime}'  ''')
    if not isinstance(orderDeleted, str):
        if not orderDeleted.empty:
            consoleLog('there is deleted parts ', orderDeleted, mId= machineId, db = database, tim= procTime,fm='part',level='Info')
            resetTime = orderDeleted['partAddedTime'].max()
            resetTime.replace(minute = 0, second= 0)
            startTime = resetPartAnalytics(resetTime,machineId, engine,machineTable, machineId,procTime)

    startTime = resetIfNeeded(startTime)
    return startTime

@measureExecutionTime
def getMaxTimeInsensor(machineId,engine, procTime,machineType):
    """
    Return the maximum time from the sensor table.

    Parameters:
    - machineId : ID of the machine.
    - engine: engine for database operations.
    - procTime: Processing time.
    - machineType : Type of the machine.

    Returns:
    - max_time_in_sensor (datetime): The maximum time from the sensor table.
    """
    maxTimeInSensor = procTime #there is no data in sensor log after this time, so we will not process part analytics after this time
    try:
        if machineType =='2':
            start = time.time()
            maxTimeInSensor = readTableFromDb(engine, queryString=f''' SELECT max(originalTime) FROM mtConnectProduction where machineId = {machineId} ; ''')
            end = time.time() - start
            consoleLog('time taken for query ', end)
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
    except Exception as e10:
        consoleLog('error while getting max sensor time', e10,mId= machineId, db = engine.url.database, tim = procTime,err=True,fm='part',level='Error' )
    return maxTimeInSensor

@measureExecutionTime
def processMachine( machineId,engine, procTime,localDb,localMachineDb, machineTable,database,socket,analyticsConfig):
    """
    Process part analytics for a machine.

    This function calculates and updates various part analytics metrics for a specific machine based on its part log and sensor data.
    
    Parameters:
    - machineId : ID of the machine.
    - engine: engine for database operations.
    - procTime: Processing time (current timestamp).
    - localDb: Local database for storing intermediate results.
    - localMachineDb: Local machine database for specific machine-related data.
    - machineTable: Machine metadata table.
    - database: Name of the main database.
    - socket: Socket connection for communication.
    - analyticsConfig: Configuration settings for part analytics.

    The function performs the following steps:
    1. Retrieves part log data for the specified machine from the main database.
    2. Processes part log data, including identifying finished parts and calculating relevant metrics.
    3. Retrieves sensor data for the machine, if applicable, to incorporate additional production information.
    4. Updates part analytics metrics such as throughput, cycle time, productivity, and more.
    5. Manages local databases and sends status updates via the provided socket connection.
    
    Returns:
    - None
    """

    machineType = machineTable.loc[machineTable[C.MCMACHINEID]==machineId,  'isDataGet'].iloc[0]
    partsLog = readTableFromDb(engine, queryString=f'''SELECT *  FROM machinePartsLog where machineId = {machineId} and insertTime <= '{procTime}' ''')
    partsLog = partsLog.sort_values(by=['insertTime'], ascending=False)
    partsLog['machinePartsFinishLogId'] = partsLog['machinePartsFinishLogId'].astype(int)
    partsLog['finishLogIdStart'] = partsLog['machinePartsFinishLogId'].replace(to_replace=0, method='bfill')
    partsLog['finishLogIdEnd'] = partsLog['machinePartsFinishLogId'].replace(to_replace=0, method='ffill')
    firstPartTime = partsLog['insertTime'].min() # time whene first part is added

    # adding end time in part log
    if not isinstance(partsLog, str):
        if not partsLog.empty:
            partsLogNew = pd.DataFrame()
            for partId in partsLog.groupby('machinePartsId'):
                partIdDb = partId[1]
                partIdDb['endTime'] = partIdDb['insertTime'].shift(1)
                partIdDb['endTime'] = partIdDb['endTime'].fillna(procTime)
                partsLogNew = partsLogNew.append(partIdDb)
            partsLog = partsLogNew

    # remove deleted log
    orderDeletedAll = readTableFromDb(engine, queryString=f''' select *  from currentPartDeleteLog where machineId = {machineId} ''')
    # consoleLog('partsLog before delete delted log' , partsLog, mId= machineId, db = database, tim= procTime,fm='part')
    partsLog = removeDeletedRows(machineId,engine,orderDeletedAll, partsLog,procTime)
    # consoleLog('partsLog after delete delted log' , partsLog, mId= machineId, db = database, tim= procTime,fm='part')
    lastTimeFromPartLog = procTime
    if not isinstance(partsLog, str):
        if not partsLog.empty:
            lastTimeFromPartLog = partsLog[partsLog['machinePartsStatus'] == '0']['endTime'].max()
    consoleLog('last time in part log is ', lastTimeFromPartLog, mId= machineId, db = database, tim= procTime,fm='part',level='Info')


    partDetails = readTableFromDb(engine,queryString=f''' SELECT machinePartsId, partsNumber, partsName,patrsCycleTime, isDelete,updateTime,currentOrderStatus,currentOrderMachineStatus FROM machineParts where machineId ={machineId}; ''' )
    partsLog = pd.merge(partsLog, partDetails, on=['machinePartsId'])
    curruntOrderPart = partDetails[(partDetails['currentOrderStatus']=='1')]
    isPartINcurruntOrder = not curruntOrderPart.empty # if empty there is no part in currunt order , elase there is part
    curruntorderPartAddedTime = curruntOrderPart['updateTime'].max()
    createRunningTable(partsLog,partDetails,machineTable,machineId,engine,localDb,localMachineDb, procTime )

    finishPartsAll = readTableFromDb(engine, queryString=f'''SELECT * FROM machinePartsFinish where machineId = {machineId} order by insertTime desc ;''')
    finishPartsAll['correctParts'] = finishPartsAll['correctParts'].astype(int)
    finishPartsAll['scrapParts'] = finishPartsAll['scrapParts'].astype(int)



    # to check whene there is no part in currunt order
    finishParts = readTableFromDb(engine, queryString=f'''SELECT * FROM machinePartsFinish where machineId = {machineId} and orderReportType = 'finish' order by insertTime desc ;''')
    noPartInCurruntOrderTime = pd.DataFrame()
    noPartInCurruntOrderTime['startTime'] = finishParts['insertTime']
    noPartInCurruntOrderTime['endTime'] = finishParts['partStartTime'].shift(1)
    if isPartINcurruntOrder:
        noPartInCurruntOrderTime['endTime'] = noPartInCurruntOrderTime['endTime'].fillna(curruntorderPartAddedTime)
    else:
        noPartInCurruntOrderTime['endTime'] = noPartInCurruntOrderTime['endTime'].fillna(procTime)




    maxTimeInSensor = getMaxTimeInsensor(machineId,engine, procTime, machineType)
    consoleLog('maxTimeInSensor is ', maxTimeInSensor,mId= machineId, db = database, tim= procTime,fm='part',level='Info')
    # consoleLog('noPartInCurruntOrderTime' , noPartInCurruntOrderTime, mId= machineId, db = database, tim= procTime,fm='part')
    consoleLog('firstPartTime', firstPartTime, mId= machineId, db = database, tim= procTime,fm='part',level='Info')
    consoleLog('isPartINcurruntOrder', isPartINcurruntOrder, mId= machineId, db = database, tim= procTime,fm='part',level='Info')
    consoleLog('CurruntOrderPart', curruntOrderPart, mId= machineId, db = database, tim= procTime,fm='part',level='Info')
    consoleLog('curruntorderPartAddedTime', curruntorderPartAddedTime, mId= machineId, db = database, tim= procTime,fm='part',level='Info')





    startTime = getStartTime(machineId,machineTable,database,procTime,engine,analyticsConfig,machineType)
    consoleLog('startTime before while ', startTime)
    consoleLog('startCalculationFrom ', startTime, mId= machineId, db = database, tim= procTime,fm='part',level='Info' )
    # if (procTime-startTime).total_seconds() >2592000:
    #     startTime = procTime
    #     consoleLog('there is more data to process so skipped', mId= machineId, db = database, tim= procTime)
    quers = []
    count = 0
    # startTime = datetime(year=2022, month=9, day=9, hour=8)

    while startTime <= procTime:
        endTime = startTime+dt.timedelta(hours=1)
        print(startTime,endTime )
        partLogThisHour = pd.DataFrame()
        noPartThisHour = pd.DataFrame()
        dayThrouputMax = 0
        dayThrouputActual = 0
        dayCycleMax = 0
        dayCycleActual =0
        dayProductionTime = 0
        dayRunningTime = 0
        dayProductivity = 0
        dayOpprtunityGap = 0
        dayPartsProduce = 0
        availability = 0
        performance = 0
        quality = 1
        oee = 0


        # break
        if machineType not in ['2','4']:
            if startTime>lastTimeFromPartLog:
                consoleLog(f'for setapp machine starttime {startTime} is more than last part log time {lastTimeFromPartLog}', mId=machineId, db=database, tim=procTime,fm='part',level='Info')
                break

        if not isinstance(partsLog, str):
            if not partsLog.empty:
                partLogThisHour = partsLog[(partsLog['endTime'] >= startTime) & (partsLog['insertTime'] < endTime) & (partsLog['machinePartsStatus'] == '0') ]
                print('part log this hour is', partLogThisHour)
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
            signalTable = pd.DataFrame()

            #for no stacklight machine production time is running time
            # and for othere machine type also assign production time as running time to avoid running time column not available error
            partLogThisHour['runningTime'] = partLogThisHour['timeDiff']

            # read prelim clean/signal table for machine
            if machineType =='2':
                signalTable = readTableFromDb(engine, queryString=f''' SELECT originalTime,
                                              Partcount FROM mtConnectProduction where machineId = {machineId}
                                              and Partcount= '1' and originalTime between '{ startTime}' and '{ procTime}' ; ''')
                signalTable['originalTime'] = pd.to_datetime(signalTable['originalTime'])

            if machineType =='4':
                signalTable = readTableFromDb(engine, queryString=f'''SELECT originalTime
                                              FROM virtualMachineLogProduction where machineId = {machineId}
                                              and parts = '1' and originalTime between '{ startTime}' and '{ procTime}' ''')

                signalTable['originalTime'] = pd.to_datetime(signalTable['originalTime'])
            if machineType !='3': #if machine in not no-stacklight type
                prelimClean = getCleanTable(startTime, procTime, machineId,localMachineDb)


                prelimClean = prelimClean[[C.TIMEORIGINAL,'nOriginalTime', 'timeDiff','state','machineId', 'logId', 'color' ]]
                # consoleLog('prelimClean is ', prelimClean, mId=machineId, db=database, tim=procTime,fm='part')
                prelimClean[C.TIMEORIGINAL] = pd.to_datetime(prelimClean[C.TIMEORIGINAL])
                prelimClean['nOriginalTime'] = pd.to_datetime(prelimClean['nOriginalTime'])
                # get running time from prelim clean table
                partLogThisHour['runningTime'] = partLogThisHour.apply(lambda X: runningTime(X['insertTime'], X['endTime'], prelimClean), axis=1)










            (dayThrouputMax,dayThrouputActual,dayCycleMax,
             dayCycleActual,dayProductionTime,dayRunningTime,
             dayProductivity,dayOpprtunityGap,
             dayPartsProduce,availability,performance,quality,oee) = calculateHoursData(partLogThisHour,machineType,signalTable,finishPartsAll)
            # consoleLog('data from part log only is ',dayThrouputMax,dayThrouputActual,
            # dayCycleMax,dayCycleActual,dayProductionTime,dayRunningTime,dayProductivity,
            # dayOpprtunityGap,dayPartsProduce, Availability, Performance,Quality,
            # OEE, mId= machineId, db = database, tim= procTime)
            # consoleLog('partLogThisHour', partLogThisHour , mId= machineId, db = database, tim= procTime)



        if machineType in ['2','4']:
            if maxTimeInSensor > startTime:
                if not noPartInCurruntOrderTime.empty:
                    noPartThisHour = noPartInCurruntOrderTime[(noPartInCurruntOrderTime['endTime'] >= startTime) & (noPartInCurruntOrderTime['startTime'] < endTime)  ]

                if not noPartThisHour.empty: #get data from sensor if there was no part in currunt order for this hour

                    signalTable = pd.DataFrame()
                    # read prelim clean/signal table for machine
                    if machineType =='2':
                        signalTable = readTableFromDb(engine, queryString=f''' SELECT originalTime, Partcount FROM mtConnectProduction
                                                      where machineId = {machineId}  and Partcount= '1' and 
                                                      originalTime between '{ startTime}' and '{ procTime}' ; ''')
                        signalTable['originalTime'] = pd.to_datetime(signalTable['originalTime'])

                    if machineType =='4':
                        signalTable = readTableFromDb(engine, queryString=f'''SELECT originalTime FROM virtualMachineLogProduction
                                                      where machineId = {machineId} and parts = '1' and originalTime between '{ startTime}' and '{ procTime}' ''')
                        signalTable['originalTime'] = pd.to_datetime(signalTable['originalTime'])




                    noPartThisHour.loc[noPartThisHour['startTime'] <startTime, 'startTime'] = startTime
                    noPartThisHour.loc[noPartThisHour['endTime'] >endTime, 'endTime'] = endTime
                    # consoleLog('noPartThisHour is ',noPartThisHour, mId= machineId, db = database, tim= procTime)
                    data = getPartcountFromSignals(machineType, noPartThisHour,signalTable , fromColumn= 'startTime', toColumn = 'endTime' )
                    extraParts = data['actualProduction'].sum()
                    dayPartsProduce =dayPartsProduce+ extraParts
                    dayCycleMax =dayCycleMax+ extraParts
                    dayCycleActual =dayCycleActual+ extraParts
                    # print('noPartThisHour',noPartThisHour)
                    # print()

                isToProcessFurther = False
                if isinstance(firstPartTime, float):
                    isToProcessFurther = True # there is no part added in this machine so process from signal
                elif startTime<firstPartTime:
                    isToProcessFurther = True # if this time is below first part added time we still need to take data from signals

                if isToProcessFurther:
                    signalTable = pd.DataFrame()
                    # read prelim clean/signal table for machine
                    if machineType =='2':
                        signalTable = readTableFromDb(engine, queryString=f''' SELECT originalTime, Partcount FROM
                                                      mtConnectProduction where machineId = {machineId}  and 
                                                      Partcount= '1' and originalTime between '{ startTime}' and '{ procTime}' ; ''')
                        signalTable['originalTime'] = pd.to_datetime(signalTable['originalTime'])

                    if machineType =='4':
                        signalTable = readTableFromDb(engine, queryString=f'''SELECT originalTime FROM virtualMachineLogProduction where machineId = {machineId} and parts = '1' and originalTime between '{ startTime}' and '{ procTime}' ''')
                        signalTable['originalTime'] = pd.to_datetime(signalTable['originalTime'])

                    if signalTable.empty and isinstance(firstPartTime, float) :
                        consoleLog('there is no data for part and there is no data in signal table ', mId= machineId, db = database, tim= procTime,fm='part',level='Info')
                        break




                    print('sdfdsf',noPartThisHour)
                    # Below part of code need to execute only if start time is below
                    # first part added time
                    if not noPartThisHour.empty:
                        # remove this condition and try cach , its just added to create log
                        consoleLog('noPartThisHour is not empty', mId= machineId, db = database, tim= procTime,fm='part',level='Info')
                        try:
                            noPartThisHour['startTime'] = [startTime]
                        except Exception as e11:
                            consoleLog('error while part analytics ', e11, mId= machineId, db = database, tim= procTime,err=True,fm='part',level='Info')


                    noPartThisHour = pd.DataFrame()
                    noPartThisHour['startTime'] = [startTime]
                    if isinstance(firstPartTime, float):
                        noPartThisHour['endTime'] = [endTime]
                    else:
                        if endTime<firstPartTime:
                            noPartThisHour['endTime'] = [endTime]
                        else:
                            noPartThisHour['endTime'] = [firstPartTime]
                    # consoleLog('start time is below first part',noPartThisHour , mId= machineId, db = database, tim= procTime)
                    data = getPartcountFromSignals(machineType, noPartThisHour,signalTable , fromColumn= 'startTime', toColumn = 'endTime' )
                    extraParts = data['actualProduction'].sum()
                    dayPartsProduce =dayPartsProduce+ extraParts
                    dayCycleMax =dayCycleMax+ extraParts
                    dayCycleActual =dayCycleActual+ extraParts

            else:
                print('no log in sensor after start time',startTime, endTime)

        if not (dayThrouputMax == 0  and dayThrouputActual == 0 and
                dayCycleMax == 0 and dayCycleActual ==0 and dayProductionTime == 0 and
                dayRunningTime == 0 and dayProductivity == 0 and dayOpprtunityGap == 0  and
                dayPartsProduce == 0 and availability == 0 and performance == 0 and quality==1 and oee==0 ):
            # consoleLog(dayThrouputMax,  dayThrouputActual,dayCycleMax,dayCycleActual,dayProductionTime,
            # dayRunningTime, dayProductivity, dayOpprtunityGap, dayPartsProduce,Availability ,
            # Performance,Quality,OEE, mId= machineId, db = database, tim= procTime)
            deleteQuery, inserQuery = updateDatainServer(startTime,dayThrouputMax,  dayThrouputActual,dayCycleMax,
                                                         dayCycleActual,dayProductionTime, dayRunningTime, dayProductivity,
                                                         dayOpprtunityGap, dayPartsProduce,availability ,performance,quality,oee,machineId )
            quers.append(deleteQuery)
            quers.append(inserQuery)
            count = count+1
            if count>30:
                consoleLog('there is more than 240 entry breck loop ',mId= machineId, db = database, tim= procTime,fm='part',level='Warning'  )
                break
                # runQuery(engine, queryList=quers, isLog=True)
                # quers = []

            # runQuery(engine, queryList=[deleteQuery, inserQuery], isLog=True, ismulti=False)
        startTime = startTime+dt.timedelta(hours=1)

    # consoleLog(quers,mId= machineId, db = database, tim= procTime )
    # facId = int(re.findall(r'\d+', database)[0])
    emittMethod(socket,'Analytics status', {"factoryId": int(database[14:]),"machineId":int(machineId), "type":"partAnalytics","status":1  } )
    runQuery(engine, queryList=[f''' CREATE TABLE if not exists `{machineId}partsLogAnalytics` (
  `date` text,
  `hour` double DEFAULT NULL,
  `dayThrouputMax` double DEFAULT NULL,
  `dayThrouputActual` double DEFAULT NULL,
  `dayCycleMax` double DEFAULT NULL,
  `dayCycleActual` double DEFAULT NULL,
  `dayProductionTime` double DEFAULT NULL,
  `dayRunningTime` double DEFAULT NULL,
  `dayProductivity` double DEFAULT NULL,
  `dayOpprtunityGap` double DEFAULT NULL,
  `dayPartsProduce` double DEFAULT NULL,
  `dateHour` datetime DEFAULT NULL,
  `availability` float DEFAULT '0',
  `performance` float DEFAULT '0',
  `quality` float DEFAULT '1',
  `OEE` float DEFAULT '0'
) ENGINE=InnoDB DEFAULT CHARSET=utf8;
 
 '''])
    runQuery(engine, queryList=quers, isLog=True)

    emittMethod(socket,'Analytics status', {"factoryId": int(database[14:]),"machineId":int(machineId), "type":"partAnalytics","status":0  } )
