''' This script using for function used in different anlytics scripts
'''
from datetime import datetime
import datetime as dt
import time
import os
import re
import traceback
from sendgrid.helpers.mail import (Mail,Cc )
from sendgrid import SendGridAPIClient
import pandas as pd
import numpy as np
from v3code.confige import main as C
from v3code.DBhelper import main as D
from v3code.socketHelper import main as S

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
    if C.SHALLOWDEBUG  or C.DEBUG:
        print('#'*50)
        print(' '*5 + msg)
        print('#'*50)

    with open(f"log/log_{time.strftime('%d_%b_%Y')}.txt",'a', encoding= 'utf-8') as f:
        line = '\n' + '#'*50+'\n'
        line =  line+ ' '*5 + msg + '\n'
        line =  line+'#'*50 +'\n'

        f.write(line)

def consoleLog(*msg, mId='', db='', tim='', err=False ,fm='', level = ''):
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
        print(f'[ +{level} ]', end=' ')
        for i in msg:
            print(i, end=' ')
        print()
        print()

    logLine = f'[{tim}-{db}-{mId}-{fm}-{level}] {" ".join(map(str, msg))}\n\n'

    logDir = os.path.join("log", db)
    os.makedirs(logDir, exist_ok=True)

    logFilePath = os.path.join(logDir, f"{mId}_log_{time.strftime('%d_%b_%Y')}.txt" if mId else f"log_{time.strftime('%d_%b_%Y')}.txt")

    with open(logFilePath, 'a', encoding= 'utf-8') as f:
        f.write(logLine)

    if err:
        errorlogDir = os.path.join("log", "Error_log", db)
        errorlogFilePath = os.path.join(errorlogDir, f"Error_in_{mId}_log_{time.strftime('%d_%b_%Y')}.txt")

        os.makedirs(errorlogDir, exist_ok=True)

        with open(errorlogFilePath, 'a', encoding= 'utf-8') as f:
            tracebackError = traceback.format_exc()
            f.write(logLine + tracebackError)

        # raise Exception('check there is an error')

@measureExecutionTime
def sendEmail(machineId,database,procTime,receiverEmail, emailSubject, emailBody, ccEmail= C.CCEMAILS ):
    """
    Send an email to the specified user with optional CC recipients.

    This function uses SendGrid to send an email with the given parameters.
    It logs the email sending status and any errors
    that may occur.

    Parameters:
    - machineId : Machine ID for identification.
    - database : Database information for identification.
    - procTime : Timestamp when the email is being sent.
    - receiverEmail : Email address of the primary recipient.
    - emailSubject : Subject of the email.
    - emailBody : HTML content of the email body.
    - ccEmail : List of email addresses for CC recipients (default: C.CCEMAILS).

    If successful, the function sends an email to the specified user with optional CC recipients.
    The sending status is
    logged with informational details. If an error occurs, it is logged along with relevant details.
    """
    try:
        consoleLog('sending mail', mId=machineId,db=database,tim=procTime,fm= 'main', level= 'Info')

        message = Mail(from_email="root@nyttdev.com",to_emails=receiverEmail,subject=emailSubject,
            html_content=emailBody)


        ccEmails = [ Cc(i, i) for i in ccEmail ]

        message.add_cc(ccEmails)
        sendgridClient = SendGridAPIClient(C.EMAILAPIKEY)
        sendgridClient.send(message)
    except Exception as e:
        consoleLog('error while sending mail ',e, mId=machineId,db=database,tim=procTime,fm= 'main',err=True,level='Error')

@measureExecutionTime
def resetAnalyticsFor(mcId,loadTableName,engineSource,procTime):
    """
    Delete previous analytics tables associated with the given machine.

    This function deletes the previous analytics tables associated with the specified machine ID in the source database.
    It drops tables with names containing 'prelime' or 'prelimclean' and the provided machine ID.
    Additionally, it drops the table named '{mcId + loadTableName}'.

    Parameters:
    - mcId : Machine ID for which analytics tables need to be reset.
    - loadTableName (str) : Name of Fact Table .
    - engineSource : engine representing the source database connection.
    - procTime (datetime): Timestamp indicating the time of execution.

    Returns:
    None

    The function attempts to drop the specified tables from the source database. Any errors encountered during table deletion
    are logged along with the relevant details.
    """

    consoleLog('Deleting previous tables  ', mId=mcId, db=engineSource.url.database,tim=procTime,fm='main',level='Warning')


    sourceTables = engineSource.table_names()

    try:
        for file1 in sourceTables:
            if ((C.PRELIME in file1) or (C.PRELIMCLEAN in file1) ):
                try:
                    if int(re.findall(r'[0-9]+', file1)[0]) == mcId:
                        with engineSource.connect() as con:
                            consoleLog(f"DROP TABLE IF EXISTS {file1};", mId=mcId, db=engineSource.url.database,fm='main', level='Warning')
                            con.execute(f"DROP TABLE IF EXISTS {file1};")
                except Exception as e:
                    consoleLog('Can not delete table', file1, e, mId=mcId, db=engineSource.url.database,fm='main',level='Error')
    except Exception as e:
        consoleLog('error while deleting table from source ', e, mId=mcId, db=engineSource.url.database,tim=procTime,err=True,fm='main',level='Error')

    try:
        with engineSource.connect() as con:
            consoleLog(f"DROP TABLE IF EXISTS `{str(mcId) +loadTableName}`;",mId=mcId, db=engineSource.url.database,tim=procTime,fm='main',level='Warning')
            con.execute(f"DROP TABLE IF EXISTS `{str(mcId) +loadTableName}`;")
    except Exception as e:
        consoleLog('Can not delete table', file1, e, mId=mcId, db=engineSource.url.database,tim=procTime,err=True,fm='main',level='Error')

@measureExecutionTime
def getLastLogIdFromPrelimTable(machineId,database,prelimTable,procTime):
    """
    Return the last logId, colour, and analyticsTime from the prelim table.

    This function retrieves the maximum logId, corresponding colour, and the analyticsTime of the last record
    in the prelim table.

    Parameters:
    - machineId : Identifier for the machine.
    - database : Name of the database.
    - prelimTable (DataFrame): DataFrame representing the prelim table.
    - procTime (datetime): Timestamp representing the processing time.

    Returns:
    - tuple: A tuple containing the maximum logId, analyticsTime, and colour.
    """

    if isinstance(prelimTable, str):
        return 0, datetime(year=2000, month=1, day=1, hour=0, minute=0, second=0),''

    if prelimTable.empty:
        return 0, datetime(year=2000, month=1, day=1, hour=0, minute=0, second=0),''

    prelimTable[C.TIMEORIGINAL] = pd.to_datetime(prelimTable[C.TIMEORIGINAL])
    maxLogid = prelimTable[C.IDLOG].max()
    lastColour = prelimTable.loc[prelimTable[C.IDLOG] == maxLogid , [C.LIGHTSTATUS]].values[0][0]
    consoleLog('Maxlogid in prelim ', maxLogid, mId=machineId,db=database,tim=procTime,fm='main',level='Info')

    return maxLogid, prelimTable[C.TIMEORIGINAL].max(),lastColour

@measureExecutionTime
def getLastAnalyticsTimeFromPrelimclean(machineId,database,prelimClean,procTime):
    """
    Get the last analytics time and machine status from the prelim clean table.

    This function retrieves the maximum 'nOriginalTime' and corresponding 'machineStatus'
    from the prelim clean table.

    Parameters:
    - machineId : Identifier for the machine.
    - database : Name of the database.
    - prelimClean (DataFrame): DataFrame representing the prelim clean table.
    - procTime (datetime): Timestamp representing the processing time.

    Returns:
    - tuple: A tuple containing the maximum 'nOriginalTime' and 'machineStatus'.
    """
    consoleLog('prelim clean is ', prelimClean,mId=machineId,db=database,tim=procTime,fm='main',level='Info')
    if isinstance(prelimClean, str):
        return 'not available','0'
    if prelimClean.empty:
        return 'not available','0'

    prelimClean = prelimClean[['nOriginalTime','machineStatus' ]]
    consoleLog('update nOriginalTime to datetime', mId=machineId, db=database,tim=procTime,fm='main',level='Info')
    prelimClean['nOriginalTime'] = pd.to_datetime(prelimClean['nOriginalTime'])
    consoleLog('update nOriginalTime to datetime done',mId=machineId, db=database,tim=procTime,fm='main',level='Info')
    maxTime = prelimClean['nOriginalTime'].max()
    consoleLog('maxTime', maxTime,mId=machineId, db=database,tim=procTime,fm='main',level='Info')
    consoleLog( prelimClean.loc[prelimClean['nOriginalTime'] == maxTime , ['machineStatus']],mId=machineId, db=database,tim=procTime,fm='main',level='Info')


    try:
        lastStatus = prelimClean.loc[prelimClean['nOriginalTime'] == maxTime , ['machineStatus']].values[0][0]
    except Exception as e:
        consoleLog('error in getLastAnalyticsTimeFromPrelimclean', e,mId=machineId, db=database,tim=procTime,err=True,fm='main',level='Error')
    consoleLog('return', maxTime, lastStatus, mId=machineId, db=database,tim=procTime,fm='main',level='Info')
    return maxTime, lastStatus

@measureExecutionTime
def checkTimeContinuity(macData, mcId,  procTime, engineSource, maxLogTime, lastAnalyticsTime):
    """
    Check for time continuity in machine data entries.

    This function compares the minimum time in the new entries of machine data with
    the last entry time in the prelim table (maxLogTime) and the last analytics time.

    Parameters:
    - macData (DataFrame): DataFrame representing machine data entries.
    - mcId : Identifier for the machine.
    - procTime (datetime): Timestamp representing the processing time.
    - engineSource : Engine for the source database.
    - maxLogTime (datetime): Last entry time in the prelim table.
    - lastAnalyticsTime (datetime): Last analytics time obtained from prelim clean table.

    Returns:
    - tuple: A tuple containing a boolean indicating whether the time continuity is maintained
      and the minimum time in the new entries.
    """

    consoleLog(' checking Time Continuity for ', 'mcId', mcId,mId=mcId, db=engineSource.url.database,tim=procTime,fm='main',level='Info')


    macData[C.TIMEORIGINAL] = pd.to_datetime(macData[C.TIMEORIGINAL])
    minTimeInNewEntrys = macData[C.TIMEORIGINAL].min()

    consoleLog('maxLogTime (last entry time in prelim table) ', maxLogTime, mId=mcId, db=engineSource.url.database,tim=procTime,fm='main',level='Info')
    consoleLog('minTimeInNewEntrys (min time in current  processing entryes) ', minTimeInNewEntrys,mId=mcId, db=engineSource.url.database,tim=procTime,fm='main',level='Info')
    consoleLog("lastAnalyticsTime", lastAnalyticsTime,mId=mcId, db=engineSource.url.database,tim=procTime,fm='main',level='Info')

    if lastAnalyticsTime=='not available':
        return False, minTimeInNewEntrys
    if minTimeInNewEntrys<=maxLogTime:
        return True, minTimeInNewEntrys


    if minTimeInNewEntrys<lastAnalyticsTime:
        return True, minTimeInNewEntrys

    return False, minTimeInNewEntrys

@measureExecutionTime
def checkForNewJobUpdate(lastTime, jobs,machineId,database,procTime):
    """
    Check if jobs are updated in the data controller.

    This function compares the created time of jobs with the last time data was updated.

    Parameters:
    - lastTime (datetime): Last time data was updated.
    - jobs (list): List of jobs from the data controller.
    - machineId (int): Identifier for the machine.
    - database (str): Name of the database.
    - procTime (datetime): Timestamp representing the processing time.

    Returns:
    - bool: True if jobs are updated after the last time, False otherwise.
    """
    if lastTime=='not available':
        return True

    for job in jobs:
        createdTime = datetime.strptime(job['createdOn'], '%Y-%m-%dT%H:%M:%S.%f')
        createdTime = createdTime+dt.timedelta(seconds = C.ADDSECOND)
        if createdTime >= lastTime:
            consoleLog(' job is updated on ', createdTime, ' after ', lastTime, ' need to reset data ', mId=machineId, db=database,tim=procTime,fm='main',level='Info')
            return True
    return False

def mainClusterTime(beTime):
    """
    Return a dictionary containing the hourly status of a particular log id.

    The function takes a time range (beTime) in the format 'startTime, end_time, production_state'
    and returns a dictionary where keys represent hourly intervals and values represent the duration
    of each interval in seconds.

    Parameters:
    - beTime : A string representing the time range in the format 'start_time, end_time, production_state'.

    Returns:
    - dict: A dictionary with keys representing hourly intervals and values representing the duration in seconds.
    """


    startTime = beTime.split(',')[0]
    startHour = int((startTime.split(" ")[1]).split(":")[0])
    startDate = (datetime.strptime(startTime.split(' ')[0], '%Y-%m-%d'))
    startTime = datetime.strptime(startTime, "%Y-%m-%d %H:%M:%S")

    endTime = beTime.split(',')[1]
    endDate = (datetime.strptime(endTime.split(' ')[0], '%Y-%m-%d'))
    endHour = int((endTime.split(" ")[1]).split(":")[0])
    endTime = datetime.strptime(endTime, "%Y-%m-%d %H:%M:%S")

    productionState = str(beTime.split(',')[-1])

    yr = "y" + str(pd.Timestamp(startTime).year)
    qt = "q" + str(pd.Timestamp(startTime).quarter)
    mt = "m" + str(pd.Timestamp(startTime).month)
    wk = "w" + str(startTime.isocalendar()[1])
    dy = "d" + str(pd.Timestamp(startTime).day)


    endWeek = endTime.isocalendar()[1]
    endDay = pd.Timestamp(endTime).day
    endMonth = pd.Timestamp(endTime).month
    endQt = pd.Timestamp(endTime).quarter
    endYear = pd.Timestamp(endTime).year



    dictRec = {}

    if startDate == endDate:
        if (startHour == endHour) and ((endTime - startTime).seconds < 3600):
            dictRec["h" + str(startHour) + "_" + dy + "_" + wk + "_" + mt + "_" + qt + "_" + yr + '_' + productionState] = (endTime - startTime).seconds
        elif (startHour != endHour) or ((endTime - startTime).seconds >= 3600):
            hstartS = 3600 - (startTime.time().second + startTime.time().minute * 60)
            dictRec["h" + str(startHour) + "_" + dy + "_" + wk + "_" + mt + "_" + qt + "_" + yr + '_' + productionState] = hstartS
            hends = endTime.time().second + endTime.time().minute * 60
            dictRec["h" + str(endHour) + "_" + "d" + str(endDay) + "_" + "w" + str(endWeek) + "_" + "m" + str(endMonth) + "_" + "q" + str(endQt) + "_" + "y" + str(endYear) + '_' + productionState] = hends

        for x in range(startHour + 1, endHour):
            dictRec["h" + str(x) + "_" + dy + "_" + wk + "_" + mt + "_" + qt + "_" + yr + '_' + productionState] = 3600

    elif startDate != endDate:
        hstartS = 3600 - (startTime.time().second + startTime.time().minute * 60)
        dictRec["h" + str(startHour) + "_" + dy + "_" + wk + "_" + mt + "_" + qt + "_" + yr + '_' + productionState] = hstartS
        hends = endTime.time().second + endTime.time().minute * 60
        if endTime.time().second == 59 and endTime.time().minute == 59 and endTime.time().hour == 23:
            hends = 3600
        dictRec["h" + str(endHour) + "_" + "d" + str(endDay) + "_" + "w" + str(endWeek) + "_" + "m" + str(endMonth) + "_" + "q" + str(endQt) + "_" + "y" + str(endYear) + '_' + productionState] = hends

        for x in range(startHour + 1, 24):
            dictRec["h" + str(x) + "_" + dy + "_" + wk + "_" + mt + "_" + qt + "_" + yr + '_' + productionState] = 3600
        for x in range(0, endHour):
            dictRec["h" + str(x) + "_" + "d" + str(endDay) + "_" + "w" + str(endWeek) + "_" + "m" + str(endMonth) + "_" + "q" + str(endQt) + "_" + "y" + str(endYear) + '_' + productionState] = 3600
        startDateLoop = startDate + dt.timedelta(days=1)

        while startDateLoop != endDate:
            for x in range(0, 24):
                key = (
                        "h" + str(x) + "_d" + str(startDateLoop.day) + "_w" +
                        str(startDateLoop.isocalendar()[1]) + "_m" + str(startDateLoop.month) +
                        "_q" + str(pd.Timestamp(startDateLoop).quarter) + "_y" + str(startDateLoop.year) +
                        '_' + productionState
                    )
                dictRec[key] = 3600
            startDateLoop = startDateLoop + dt.timedelta(days=1)
    return dictRec

@measureExecutionTime
def giveColorCols(mcId, colorLookup, machineTable, database,procTime ):
    """
    Return a list of color statuses present in the given machine ID based on the machine's color lookup.

    Parameters:
    - mcId : The machine ID for which color statuses are to be retrieved.
    - colorLookup (DataFrame): A DataFrame containing color mappings for various statuses.
    - machineTable (DataFrame): A DataFrame containing machine information, including light configurations.
    - database : The name of the database.
    - procTime : The processing time.

    Returns:
    - list: A list of color statuses present in the given machine ID.
    """

    col = C.COLOURIDTONAME # {1: 'Red', 2: 'Yellow', 3: 'Green', 4: 'Blue', 5: 'White'}
    dk = dict(zip(machineTable[C.MCMACHINEID], machineTable[C.MCLIGHT]))
    print('debug for dk',dk.items())
    dk = {i:j for i,j in dk.items() if i==mcId} #{7: '1,2,3'}


    finalCol = {}  #{1: 'redStatus', 2: 'yellowStatus', 3: 'greenStatus', 4: 'blueStatus', 5: 'whiteStatus'}
    for colorId, colorName in col.items():
        for fullName in list(colorLookup.columns):
            if colorName.lower() in fullName.lower():
                finalCol[colorId] = fullName


    print('debug for colorid',dk)
    for id1, _ in dk.items():
        try:
            dk[id1] = list(map(lambda x: finalCol[int(x)], dk[id1].split(',')))
        except Exception as e:
            consoleLog('error while fetching color for machine id' + str(id1) + 'error is : ', e, mId=mcId, db=database,tim=procTime,err=True,fm='main',level='Error')
            continue

    #['redStatus', 'yellowStatus', 'greenStatus']
    return dk[mcId]

@measureExecutionTime
def extrachtDataFromLut( mcId,database ,machineTable, lookupTable,procTime):
    """
    Extracts data from a lookup table based on the provided machine ID.

    Parameters:
    - mcId : Machine ID for which data is to be extracted.
    - database : Name of the database.
    - machineTable (DataFrame): DataFrame containing machine-related information.
    - lookupTable (DataFrame): DataFrame representing the lookup table.
    - procTime : Processing time information.

    Returns:
    - stateDict (dict): Dictionary containing machine IDs and their corresponding unique state IDs.
    - allColourCols (list): List of column names containing 'Status' in the lookup table.
    - stateIdToState (dict): Dictionary mapping machine IDs to another dictionary mapping state IDs to their corresponding state names.
    - colourCols (list): List of color column names obtained from the lookup table.
    """

    consoleLog(' Extracting data from lookup table ', mId=mcId, db=database,tim=procTime,fm='main',level='Info')


    allColourCols = [x for x in lookupTable.columns if 'Status' in x]
    print('allColourCols',allColourCols)

    lutMcWise = lookupTable[lookupTable[C.LUTMACHINECOL] == mcId]
    print('lutMcWise',lutMcWise)

    lutMcWise['stateID'] = ''
    lutMcWise[C.LUTSTATE] = lutMcWise[C.LUTSTATE].str.lower()
    print('lutMcWise after stateid',lutMcWise)
    colourCols=giveColorCols(mcId, lookupTable, machineTable ,database,procTime)
    # for i in range(len(colourCols)):
    #     lutMcWise['stateID'] = lutMcWise['stateID'] + lutMcWise[colourCols[i]].map(str)
    for _, col in enumerate(colourCols):
        lutMcWise['stateID'] += lutMcWise[col].map(str)

    lutMcWise['stateID'] = np.where(((lutMcWise[C.LUTSTATE].str.contains(C.LUTNODATA)) & (lutMcWise['stateID'] == '1' * len(colourCols))), '2' * len(colourCols), lutMcWise['stateID'])


    # Example output is :{7: ['001', '101', '011', '222', '010', '110', '100', '000']}
    stateDict = {}
    stateDict[mcId] = list(lutMcWise['stateID'].unique())  # create valid state dictionary with keys as machined id




    # Example output is :  {7: {'001': 'running', '101': 'stopped', '011': 'running', '222': 'nodet', '010': 'waiting', '110': 'waiting', '100': 'stopped', '000': 'off'}}
    stateIdToState = {}

    for keyd, vald in stateDict.items():
        # Example output is :  { '100': 'stopped', '000': 'off'}
        mcStateIdToState = {}
        for stateId in vald:
            try:
                stateName = lutMcWise[lutMcWise['stateID'] == stateId][C.LUTSTATE].values[0]
            except Exception as e:
                consoleLog('Error while createing mcStateIdToState', e,mId=mcId, db=database,tim=procTime,err=True,fm='main',level='Error')
                consoleLog('stateId : ', stateId, mId=mcId, db=database,tim=procTime,fm='main',level='Error')
                consoleLog(lutMcWise['stateID'], mId=mcId, db=database,tim=procTime,fm='main',level='Error')
                consoleLog('machineid : ', keyd,mId=mcId, db=database,tim=procTime,fm='main',level='Error')

            mcStateIdToState[stateId] = str(stateName).lower()
        stateIdToState[keyd] = mcStateIdToState
        # if there is no entry of nodata in lut it will add this
        stateIdToState[keyd]['2' * len(colourCols)]= C.LUTNODATA

    # consoleLog('stateDict : ', stateDict)
    # consoleLog('allColourCols : ', allColourCols)
    # consoleLog('stateIdToState : ', stateIdToState)
    # consoleLog('colourCols : ', colourCols)

    consoleLog(' Data extraction done ', mId=mcId, db=database,tim=procTime,fm='main',level='Info')

    return  stateDict, allColourCols, stateIdToState,colourCols

@measureExecutionTime
def concateBetalogStatusLog(betaLogOrignal, statuslog,lastColour,lastStatus):
    """
    Concatenates the original beta log with the status log, handling missing values and removing duplicate entries.

    Parameters:
    - betaLogOrignal (DataFrame): Original beta log DataFrame.
    - statuslog (DataFrame): DataFrame containing status log information.
    - lastColour : Last known color status.
    - lastStatus : Last known status.

    Returns:
    - betaLog (DataFrame): Concatenated beta log DataFrame with additional columns and cleaned entries.
    """

    statuslog.drop(C.STLOGID, axis=1, inplace=True)
    # statuslog = statuslog.rename(columns={C.stTime: C.timeOriginal})

    betaLog = betaLogOrignal
    betaLog['isFromStateLog'] = 0
    statuslog['secured'] = 1

    betaLog = betaLog.append(statuslog, sort=False, ignore_index=True)

    betaLog = betaLog.sort_values([C.TIMEORIGINAL], ascending=[True])
    print('betaLog in function',betaLog)
    print('lastcolor',lastColour)
    if betaLogOrignal.empty:
        if lastColour != '':
            betaLog[C.LIGHTSTATUS].fillna(lastColour, inplace=True)



    betaLog[C.LIGHTSTATUS].fillna(method='ffill', inplace=True)
    betaLog[C.STSTATUS].fillna(method='ffill', inplace=True)
    betaLog[C.STSTATUS].fillna(lastStatus, inplace=True) #lastStatus
    betaLog[C.IDLOG].fillna(method='ffill', inplace=True)
    betaLog[C.IDLOG].fillna(0, inplace=True)
    betaLog['isFromStateLog'].fillna(1, inplace=True)

    # handel if there last entry is from statelog
    if lastColour != '':
        betaLog[C.LIGHTSTATUS].fillna(lastColour, inplace=True)

    print('betaLog after fillna lastcolor',betaLog)
    # remove entry with same original time
    betaLog = betaLog.sort_values([C.TIMEORIGINAL, C.IDLOG], ascending=[True,True])
    betaLog['nOriginalTimeTemp'] = pd.to_datetime(betaLog[C.TIMEORIGINAL].shift(-1)) #changed -1 to +1 to use lover logid insted of max log id
    betaLog['removeThis'] = np.where(((betaLog['nOriginalTimeTemp']==betaLog[C.TIMEORIGINAL])& (betaLog['isFromStateLog']==0) & (~(betaLog[C.LIGHTSTATUS].isin(list(C.MAINTENANCE.keys())))) ), 1, 0)

    # betaLog['removeThis'] = np.where(((betaLog['nOriginalTimeTemp']==betaLog[C.timeOriginal])& (betaLog['isFromStateLog']==0)), 1, 0)
    betaLog = betaLog[betaLog['removeThis']==0]
    betaLog.drop(['removeThis','nOriginalTimeTemp'], axis=1, inplace=True)

    # betaLog.drop(['nOriginalTimeTemp'], axis=1, inplace=True)
    #betaLog.drop_duplicates(subset=[C.timeOriginal], keep='last', inplace=True)


    # set maintance to no-production/setup
    betaLog[C.STSTATUS] =  betaLog.apply(lambda x: C.MAINTENANCESTATUS[x[C.LIGHTSTATUS]] if (x[C.LIGHTSTATUS] in list(C.MAINTENANCE)) else x[C.STSTATUS], axis=1 )
    
    betaLog.dropna(axis=0, inplace = True)
    print('betaLog after fillna last',betaLog)
    return betaLog

@measureExecutionTime
def addStateAndStateIdOnly(betaLog, allColourCols, colourColsBeta, stateDict,machineId,stateIdToState, colorCol = C.LIGHTSTATUS ):
    """
    Adds color columns, state ID, and state information to the beta log DataFrame.

    Parameters:
    - betaLog (DataFrame): Beta log DataFrame.
    - allColourCols (list): List of all color column names.
    - colourColsBeta (list): List of color column names in the beta log DataFrame.
    - stateDict (dict): Dictionary containing machine IDs and their corresponding unique state IDs.
    - machineId : Machine ID for which the logs are being processed.
    - stateIdToState : Dictionary mapping machine IDs to another dictionary mapping state IDs to their corresponding state names.
    - colorCol : The name of the color column. Default is 'LIGHTSTATUS'.

    Returns:
    - betaLog (DataFrame): Beta log DataFrame with added color columns, state ID, and state information.
    """
    # add colour columns
    betaLog['colourCount']=0
    # for index in range(len(allColourCols)):

    #     betaLog[allColourCols[index]] = np.where((betaLog[colorCol].str.contains(allColourCols[index][:-6])), 1, 0)

    #     betaLog[allColourCols[index]] = np.where((betaLog[colorCol].str.contains(C.valueInBetalog)), '2', betaLog[allColourCols[index]])
    for _, col in enumerate(allColourCols):
        betaLog[col] = np.where((betaLog[colorCol].str.contains(col[:-6])), 1, 0)
        betaLog[col] = np.where((betaLog[colorCol].str.contains(C.VALUEINBETALOG)), '2', betaLog[col])
    # add state id
    betaLog['stateId'] = ''
    # for i in range(len(colourColsBeta)):
    #     betaLog['stateId'] = betaLog['stateId'] + betaLog[colourColsBeta[i]].map(str)
    #     betaLog['colourCount'] = betaLog['colourCount'] + betaLog[colourColsBeta[i]].map(int)
    for _, col in enumerate(colourColsBeta):
        betaLog['stateId'] += betaLog[col].map(str)
        betaLog['colourCount'] += betaLog[col].map(int)

    betaLog['stateId'] = betaLog['stateId'].astype(str)

    # add all undefine state to nodetection
    validStateId = stateDict[machineId]

    betaLog['stateId'] = np.where(betaLog['stateId'].isin(validStateId), betaLog['stateId'], '2' * len(colourColsBeta))


    betaLog['nextStateId'] =betaLog['stateId'].shift(-1)
    betaLog['previousStateId'] =betaLog['stateId'].shift(1)

    betaLog['oldStateId'] = betaLog['stateId']
    betaLog['stateBefore'] = betaLog['stateId'].apply(lambda x: stateIdToState[machineId][x])

    betaLog['stateId'] = np.where(betaLog['stateBefore']==C.LUTNODATA, '2' * len(colourColsBeta),betaLog['stateId'])


    if not betaLog.empty:
        betaLog['state'] = betaLog['stateId'].apply(lambda x: stateIdToState[machineId][x])
        betaLog['state'] = betaLog.apply(lambda x: C.MAINTENANCE[x[C.LIGHTSTATUS]] if (x[C.LIGHTSTATUS] in list(C.MAINTENANCE)) else x['state'], axis=1 )

    betaLog.drop(['stateBefore' ], axis=1,errors='ignore', inplace=True)
    return betaLog

@measureExecutionTime
def resetAnalyticsUpto( mcId,loadTableName,procTime,localMachineDb,engineSource , date, month, year,hour='00'):
    """
    Reset analytics tables and related data up to a specified date and hour.

    Parameters:
    - mcId : Machine ID.
    - loadTableName (str): Name of the analytics table to reset.
    - procTime : Processing time information.
    - localMachineDb : Local machine database engine.
    - engineSource : Source engine.
    - date : Date to reset analytics up to (in 'YYYY-MM-DD' format).
    - month : Month to reset analytics up to (in 'MM' format).
    - year : Year to reset analytics up to (in 'YYYY' format).
    - hour : Hour to reset analytics up to (in 'HH' format). Defaults to '00'.

    Returns:
    - None
    """

    consoleLog('Deleting previous tables Partially ',mId=mcId,db=engineSource.url.database, tim=procTime,fm='main',level='Warning')


    sourceTables = localMachineDb.table_names()

    try:
        for file1 in sourceTables:
            if ((C.PRELIME in file1) or (C.PRELIMCLEAN in file1) ):
                try:
                    if int(re.findall(r'[0-9]+', file1)[0]) == mcId:
                        with localMachineDb.connect() as con:
                            consoleLog(f"DELETE FROM `{file1}` WHERE `{C.TIMEORIGINAL}`  >= '{year}-{month}-{date} {hour}:00:00'", mId=mcId,db=engineSource.url.database,fm='main',level='Warning')
                            con.execute(f"DELETE FROM `{file1}` WHERE `{C.TIMEORIGINAL}`  >= '{year}-{month}-{date} {hour}:00:00'")
                except Exception as e:
                    consoleLog('Can not delete entries', file1, e, mId=mcId,db=engineSource.url.database,tim=procTime,err=True,fm='main',level='Error')
    except Exception as e:
        consoleLog('error while deleting table from source ', e ,mId=mcId,db=engineSource.url.database,tim=procTime,err=True,fm='main',level='Error')

    try:
        with localMachineDb.connect() as con:
            # first query will delete all data of next date ,notice hour is aadded here
            consoleLog(f"DELETE FROM `{str(mcId) +loadTableName}` WHERE  `date` >= '{year}-{month}-{date} {hour}:00:00'", mId=mcId,db=engineSource.url.database,fm='main',level='Warning')
            con.execute(f"DELETE FROM `{str(mcId) +loadTableName}` WHERE `date` >= '{year}-{month}-{date} {hour}:00:00'")

            # this will delete all data of selected date and all hour greater than selected hour
            consoleLog(f"DELETE FROM `{str(mcId) +loadTableName}` WHERE  `date` >= '{year}-{month}-{date} 00:00:00' and CAST(hour as int) >= {int(hour)} ", mId=mcId,db=engineSource.url.database,level='Warning')
            con.execute(f"DELETE FROM `{str(mcId) +loadTableName}` WHERE `date` >= '{year}-{month}-{date} 00:00:00' and CAST(hour as int) >= {int(hour)} ")
    except Exception as e:
        consoleLog('Can not delete entries', e, mId=mcId,db=engineSource.url.database,tim=procTime,err=True,fm='main',level='Error')

    # reset stop and wait analytics
    try:
        with localMachineDb.connect() as con:
            consoleLog(f"DELETE FROM `stateTableLastLogId` WHERE `time` >= '{year}-{month}-{date} {hour}:00:00'", mId=mcId,db=engineSource.url.database,fm='main',level='Warning')
            con.execute(f"DELETE FROM `stateTableLastLogId` WHERE `time` >= '{year}-{month}-{date} {hour}:00:00'")
    except Exception as e:
        consoleLog('Can not restet part analytics', e, mId=mcId,db=engineSource.url.database,tim=procTime,err=True,fm='main',level='Error')

    # reset part analytics
    # this makes issue if we delete data now, graph will show 0 till process don't complete
    # try:
    #     with loadEngine.connect() as con:
    #         consoleLog(f"DELETE FROM  {mcId}partsLogAnalytics where dateHour >= '{year}-{month}-{date} 00:00:00';")
    #         con.execute(f"DELETE FROM {mcId}partsLogAnalytics where dateHour >= '{year}-{month}-{date} 00:00:00';")
    # except Exception as e:
    #     consoleLog('Can not restet part analytics', e)

# @measureExecutionTime
def splitHourlyNew(col1, col2, data):
    """
    Split rows in a DataFrame based on hourly intervals between two datetime columns.

    Parameters:
    - col1 : Name of the first datetime column.
    - col2 : Name of the second datetime column.
    - data (DataFrame): DataFrame containing the data to be split.

    Returns:
    - pd.DataFrame: DataFrame with additional rows inserted to represent hourly intervals between col1 and col2.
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
    # pairs = pairs.dropna()
    out = pd.DataFrame(pairs.tolist(),
                    columns=["start_time", "end_time"],
                    index=pairs.index)

    # Merge with 'df1'
    out = data.join(out).reset_index(drop=True)
    out[col1]= out['start_time']
    out[col2]= out['end_time']
    out.drop(['start_time', 'end_time'], axis=1,inplace=True)
    return out



# def splitHourlyNew(col1, col2, data, uniqeCol):
#     ''' split entry hour wise '''
    
#     def createRange(sr):
#         """Return all pairwise hours between start_time and end_time."""
#         try:
#             # Ensure that col1 and col2 exist in the row
#             if col1 not in sr or col2 not in sr:
#                 raise ValueError(f"Columns {col1} and/or {col2} not found in the data.")

#             dtl = pd.date_range(sr[col1].floor("H"),
#                                 sr[col2].ceil("H"),
#                                 freq="H").tolist()
#             dtl[0] = sr[col1]
#             dtl[-1] = sr[col2]
#             return list(zip(dtl[0:-1], dtl[1:]))
        
#         except Exception as e:
#             print(f"Error in createRange function: {e}")
#             print("Row causing error:", sr)
#             raise
    
#     try:
#         pairs = data.apply(createRange, axis="columns").explode()
#         out = pd.DataFrame(pairs.tolist(), 
#                            columns=["start_time", "end_time"],
#                            index=pairs.index)
#         out = data.join(out).reset_index(drop=True)
#         out[col1] = out['start_time']
#         out[col2] = out['end_time']
#         out.drop(['start_time', 'end_time'], axis=1, inplace=True)
#         return out

#     except Exception as e:
#         print(f"Error in splitHourlyNew function: {e}")
#         print("Data shape:", data.shape)
#         raise




@measureExecutionTime
def giveFactTable(betalog, machineId,database ,procTime):
    """
    Create a fact table from beta logs, aggregating durations based on time keys.

    Parameters:
    - betalog (DataFrame): DataFrame containing beta logs.
    - machineId : Identifier for the machine.
    - database : Name of the database.
    - procTime : Processing time.

    Returns:
    - pd.DataFrame: Fact table with aggregated durations based on time keys.
    """

    consoleLog('creating all_Keys in updateDatabase ',mId=machineId ,db=database,tim=procTime,fm='main',level='Info')
    allKeys = {}
    for keySet in betalog['fnTime']:
        for key, value in keySet.items():
        # for key, value in ast.literal_eval(keySet).items():
            if key not in (allKeys):
                allKeys[key] = value
            else:
                allKeys[key] = allKeys[key]+value



    graphData = pd.DataFrame(allKeys.items(), columns=['key', 'duration'])

    graphData[['hour', 'day', 'week', 'month', 'quarter', 'year', 'machineStatus', 'detectedColour', 'state']] = graphData['key'].str.split('_', expand=True)


    graphData['hour'] = graphData['hour'].str.replace('h', '')
    graphData['day'] = graphData['day'].str.replace('d', '')
    graphData['week'] = graphData['week'].str.replace('w', '')
    graphData['month'] = graphData['month'].str.replace('m', '')
    graphData['quarter'] = graphData['quarter'].str.replace('q', '')
    graphData['year'] = graphData['year'].str.replace('y', '')
    graphData['date'] = graphData['year'] + '-' + graphData['month'] + '-' + graphData['day']
    graphData['date'] = pd.to_datetime(graphData['date'])
    graphData['weekday'] = graphData['date'].dt.dayofweek
    graphData[C.HOURTABLEMCID] = machineId


    # graphData,Tsummery = applyTransformer(graphData, machineId, machineTable, lookupTable, jobForThisMachine, localDb)
    # graphData,STsummery = applyStateTransformer(graphData, machineId, machineTable, lookupTable, jobForThisMachine, localDb)


    graphData = graphData[['key', 'duration', C.HOURTABLEMCID, 'detectedColour', 'state', 'year', 'quarter', 'month', 'week', 'day', 'hour', 'date', 'machineStatus', 'weekday']]

    graphData.index = graphData.index + 1
    graphData.index.name = 'No'
    return graphData

@measureExecutionTime
def isJobExistForMachine(factory,database ,machineName,machineId,customMachineState, proctime):
    """
    Check if there is a job to be applied for a specific machine.

    Parameters:
    - factory : Factory name.
    - database : Name of the database.
    - machineName (str): Name of the machine.
    - machineId : Identifier for the machine.
    - customMachineState (DataFrame): DataFrame containing custom machine state data.
    - proctime : Processing time.

    Returns:
    - bool: True if there is a job to be applied, False otherwise.
    """
    returnValue = False

    dcJobForThisMachine = [job for job in C.job_data if job["factoryName"]==factory and machineName in job['source']]
    if len(dcJobForThisMachine) != 0:
        # there is job to apply so we need to replace data
        returnValue=True
        return returnValue

    customMachineStateMc = customMachineState[ customMachineState['machineId']==machineId ]
    if customMachineStateMc.empty:
        # no job from DC and no job from dashbord we can append data
        return returnValue
    else:
        if (customMachineStateMc['isDelete'] == '0').any():
            # there is one or more transformer to apply
            returnValue=True
            return returnValue
        # here all entry are deleted so will check date of delete and data of last analytics time
        # if date is same we can replace all data else we can append data
        else:
            if (proctime - customMachineStateMc['updatedTime'].max()).seconds <= 1800:
            # if customMachineStateMc['updatedTime'].max().date() == proctime.date():
                returnValue = True
                return returnValue
        consoleLog(returnValue, mId=machineId,db=database,tim=proctime, fm='main',level='Info')
    return returnValue

@measureExecutionTime
def appendDataInGraphDataTable(factory,database ,machineName,machineId,customMachineState, proctime,factTable,engineLoad,machineType,socket,updateGraphData,localMachineDb ):
    '''
     append or replace fact table in the database based on condition 
        if there is a job for this machine it will not do anything 
        if there is no internet or reset analytics data will get replaced
        else it will append data to the database
    '''

    if isJobExistForMachine(factory,database ,machineName,machineId,customMachineState, proctime):
        # data for this machine will get process by store fact table
        return 0


    else:
        if updateGraphData:
            # this muchine don't gave job but there is no-internet or reset analytics here so update full table
            consoleLog('inside appendDataInGraphDataTable function but deleting previous data because of no-internet', factory, machineName, mId=machineId, db=database,tim=proctime,fm='main',level='Debug')
            database = C.source_credentials[factory]['dbName']
            loadTable = C.load_data[factory]['loadTable']
            mcFactTable = D.readTableFromDb(localMachineDb, tableName=f'{machineId}{loadTable}')

            mcFactTable['dateHour'] = pd.to_datetime(mcFactTable['date']) + pd.to_timedelta(mcFactTable['hour'].map(int), unit='h')
            mcFactTable = mcFactTable[['key', 'duration', C.HOURTABLEMCID, 'detectedColour', 'state', 'year', 'quarter', 'month', 'week', 'day', 'hour', 'date', 'machineStatus', 'weekday','dateHour']]
            mcFactTable['machineGetDataType'] = machineType

            # set analytics is running
            # D.runQuery(loadMain, [f'''REPLACE INTO `analyticsStatus` (`factoryId`,`machineId`,`type`,`status`) VALUES ({database[-1]}, {machineId}, 'analytics','1')'''])
            # facId = int(re.findall(r'\d+', database)[0])
            S.emittMethod(socket,'Analytics status', {"factoryId": int(database[14:]),"machineId":int(machineId), "type":"analytics","status":1  } )

            D.runQuery(engineLoad, [f'DELETE FROM `{loadTable}` WHERE machineId={machineId}'])
            D.storeTableToDb(mcFactTable, loadTable, engineLoad, chunksize=10000, ifExists='append')

            # set analytics is completed
            # D.runQuery(loadMain, [f''' UPDATE `analyticsStatus` SET `status`='0' WHERE `factoryId`={database[-1]} and `machineId`={machineId} and `type` = 'analytics' '''])
            S.emittMethod(socket,'Analytics status', {"factoryId": int(database[14:]),"machineId":int(machineId), "type":"analytics","status":0  } )

            return 0
        else:
            consoleLog('Data appending in graph data for ',machineName, factory , mId=machineId,db=database,tim=proctime,fm='main',level='Info')
            database = C.source_credentials[factory]['dbName']
            loadTable = C.load_data[factory]['loadTable']

            factTable['dateHour'] = pd.to_datetime(factTable['date']) + pd.to_timedelta(factTable['hour'].map(int), unit='h')
            factTable = factTable[['key', 'duration', C.HOURTABLEMCID, 'detectedColour', 'state', 'year', 'quarter', 'month', 'week', 'day', 'hour', 'date', 'machineStatus', 'weekday','dateHour']]
            factTable['machineGetDataType'] = machineType

            # set analytics is running
            # D.runQuery(loadMain, [f'''REPLACE INTO `analyticsStatus` (`factoryId`,`machineId`,`type`,`status`) VALUES ({database[-1]}, {machineId}, 'analytics','1')'''])
            # facId = int(re.findall(r'\d+', database)[0])
            S.emittMethod(socket,'Analytics status', {"factoryId": int(database[14:]),"machineId":int(machineId), "type":"analytics","status":1  } )

            # D.runQuery(engineLoad, [f'DELETE FROM `{loadTable}` WHERE machineId={machineId}'])
            D.storeTableToDb(factTable, loadTable, engineLoad, chunksize=10000, ifExists='append')

            # set analytics is completed
            # D.runQuery(loadMain, [f''' UPDATE `analyticsStatus` SET `status`='0' WHERE `factoryId`={database[-1]} and `machineId`={machineId} and `type` = 'analytics' '''])
            S.emittMethod(socket,'Analytics status', {"factoryId": int(database[14:]),"machineId":int(machineId), "type":"analytics","status":0  } )

def readStatelog(localMachineDb, engineSource,procTime ,lastAnalyticsTime, machineId,loadTableName,updateGraphData):
    """
    Read machine status log from the local and source databases.

    Parameters:
    - localMachineDb : Engine for the local machine database.
    - engineSource : Engine for the source database.
    - procTime : Processing time.
    - lastAnalyticsTime (datetime): Last analytics time.
    - machineId : Identifier for the machine.
    - loadTableName (str): Name of the load table.
    - updateGraphData (bool): Flag indicating whether to update graph data.

    Returns:
    - DataFrame: DataFrame containing machine status log.
    - bool: Updated flag for graph data.
    """
    # getting last logid
    statusLastLogdb = D.readTableFromDb(localMachineDb, queryString='''SELECT * FROM machineStatusLog ORDER by logId DESC LIMIT 1;''')
    if isinstance(statusLastLogdb, str):
        statusLastLog = 0
    else:
        if statusLastLogdb.empty:
            statusLastLog = 0
        else:
            statusLastLog = statusLastLogdb['logId'].max()

    statusLog = D.readTableFromDb(engineSource, queryString=f'''SELECT * FROM machineStatusLog where logId > {statusLastLog} and machineId = {machineId} ;''')

    if not statusLog.empty:
        minTimeinData = statusLog['originalTime'].min()
        consoleLog('minTimeinData', statusLog['originalTime'].min(), type(statusLog['originalTime'].min()), mId=machineId, db = engineSource.url.database,tim=procTime,fm='main',level='Info')
        consoleLog('lastAnalyticsTime',lastAnalyticsTime, type(lastAnalyticsTime), mId=machineId,db = engineSource.url.database,tim=procTime,fm='main',level='Info')
        # consoleLog('maxtime fo existing data is', statusLastLogdb['originalTime'].max(), type(statusLastLogdb['originalTime'].max()))
        if not isinstance(lastAnalyticsTime, str):
            if minTimeinData < lastAnalyticsTime:
                resetAnalyticsUpto(machineId,loadTableName,procTime, localMachineDb,engineSource,
                                   str(minTimeinData.day).zfill(2), str(minTimeinData.month).zfill(2), str(minTimeinData.year).zfill(2),hour=str(minTimeinData.hour).zfill(2))
                updateGraphData = True
    statusLog = D.readTableFromDb(engineSource, queryString=f'''SELECT `logId`, `machineId`, `machineStatus`,`originalTime` FROM machineStatusLog where machineId = {machineId} ;''')
    D.storeTableToDb(statusLog, name= 'machineStatusLog', engine=localMachineDb)
    return statusLog,updateGraphData

@measureExecutionTime
def resetAnalyticsIfConfigured(analyticsConfig,machineId,database,loadTableName,localMachineDb,engineSource,procTime,updateGraphData):
    """
    Reset analytics if configured based on the provided analytics configuration.

    Parameters:
    - analyticsConfig (dict): Dictionary containing analytics configuration.
    - machineId : Identifier for the machine.
    - database : Name of the database.
    - loadTableName (str): Name of the load table.
    - localMachineDb : Engine for the local machine database.
    - engineSource : Engine for the source database.
    - procTime : Processing time.
    - updateGraphData (bool): Flag indicating whether to update graph data.

    Returns:
    - bool: Updated flag for graph data.
    """

    configResetAnalytics = bool(int(analyticsConfig['resetAnalytics']))
    configresetAnalyticsForDb = analyticsConfig['resetAnalyticsForDb']
    configresetAnalyticsForMachineId = [int(i) for i in analyticsConfig['resetAnalyticsForMachineId'].split(',')]

    if configResetAnalytics:
        if configresetAnalyticsForDb==database and machineId in configresetAnalyticsForMachineId:
            [configyear, configmonth, configdate, hour] = analyticsConfig['resetAnalyticsDate'].split(',')
            consoleLog(f'reset analytics for {database} and machineId {machineId} from {configdate}:{configmonth}:{configyear} hour {hour} ', mId=machineId, db=database,tim=procTime,fm='main',level='Warning')
            resetAnalyticsUpto(machineId,loadTableName,procTime ,localMachineDb,engineSource, configdate, configmonth, configyear, hour=hour)
            updateGraphData = True
    return updateGraphData

@measureExecutionTime
def removelogs(database, procTime):
    """
    Remove log files older than seven days.

    This function removes log files that are older than seven days from the 'log' directory. The function searches for
    log files with names containing the date of seven days ago and deletes them.

    Parameters:
    - database: The database associated with the logs.
    - procTime: The current processing time.

    Returns:
    None

    Raises:
    - Exception: If an error occurs during the log removal process.
    """
    currentTime = procTime
    daysDifference = currentTime - dt.timedelta(days=7)

    rootdir = os.getcwd()
    mainLogpath = os.path.join(rootdir, "log")
    serchTerm = f"log_{daysDifference.strftime('%d_%b_%Y')}.txt"

    for root, _, files in os.walk(mainLogpath):
        for filename in files:
            if serchTerm in filename:
                filePath = os.path.join(root, filename)
                os.remove(filePath)
                consoleLog(f"Removed: {filePath}", db=database,tim=procTime,fm='clearLog',level='Info')
