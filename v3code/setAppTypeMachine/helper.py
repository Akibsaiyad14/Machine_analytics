""" Helper script for SetApp type machines """
import ast
from datetime import datetime
from dateutil.parser import parse
import pandas as pd
import numpy as np
from v3code.confige import main as C
from v3code import functions as F


def concateBetalogPartFinishLog(betaLogOrignal, partorderLog,machineId,database,procTime):
    """
    Concatenates the original beta log with the part order log for a specific machine.

    Parameters:
    - betaLogOrignal (DataFrame): Original beta log DataFrame.
    - partorderLog (DataFrame): DataFrame containing part order log information with columns 'machineId' and 'insertTime'.
    - machineId : Machine ID for which the logs are concatenated.
    - database : Name of the database.
    - procTime : Processing time information.

    Returns:
    - betaLog (DataFrame): Concatenated beta log DataFrame with additional columns 'isFromStateLog', 'secured', and sorted by 'insertTime'.
    """
    partorderLog = partorderLog[[ 'machineId',  'insertTime']]


    # statuslog.drop(C.stLogid, axis=1, inplace=True)
    partorderLog = partorderLog.rename(columns={'insertTime': C.TIMEORIGINAL})

    betaLog = betaLogOrignal
    betaLog['isFromStateLog'] = 0
    partorderLog['secured'] = 1
    partorderLog['isFromStateLog'] = 1

    betaLog = betaLog.append(partorderLog, sort=False, ignore_index=True)
    # F.consoleLog('betaLog after append', betaLog, mId=machineId, db=database,tim=procTime,fm='main',level='Info')
    betaLog = betaLog.sort_values([C.TIMEORIGINAL], ascending=[True])
    # F.consoleLog('betaLog after append', betaLog ,  mId=machineId, db=database,tim=procTime,fm='main',level='Info')
    betaLog[C.LIGHTSTATUS].fillna(method='ffill', inplace=True)
    betaLog[C.IDLOG].fillna(method='ffill', inplace=True)
    F.consoleLog('betaLog after ffill', betaLog,  mId=machineId, db=database,tim=procTime,fm='main',level='Info')


    return betaLog

def applyCleaner(macDetectionData, jobForThisMachine, machineId,engineSource,procTime):
    """
    Apply cleaning logic to the macDetectionData based on the specified cleaning rules.

    Parameters:
    - macDetectionData (DataFrame): DataFrame containing machine detection data.
    - jobForThisMachine : List of dictionaries containing cleaning rules for the specified machine.
    - machineId : Machine ID for which the cleaning rules are applied.
    - engineSource: Database engine source.
    - procTime : Processing time information.

    Returns:
    - macDetectionData (DataFrame): Updated macDetectionData after applying cleaning rules.
    - csummery (list): List of dictionaries summarizing the applied cleaning rules.
    """

    def cleanerApplication(rowColour,orignalTime,timediff,toDate, fromDate, removeColor, cond,proState, start=1, end=1, removeDur=0,hourRange=list(range(0,24))  ):
        """
        Apply cleaning rules to a specific row of machine detection data.

        Parameters:
        - rowColour : Color information for the current row.
        - orignalTime: Original time for the current row.
        - timediff: Time difference for the current row.
        - toDate: End date for cleaning rules.
        - fromDate: Start date for cleaning rules.
        - removeColor : List of colors to remove.
        - cond : Condition for cleaning (0: less than, 1: greater than, 2: between).
        - proState : Processing state information.
        - start : Start value for the 'between' condition.
        - end : End value for the 'between' condition.
        - removeDur : Duration to remove for conditions 0 and 1.
        - hourRange : List of hours to consider.

        Returns:
        - str: Updated color information for the current row.
        """

        removeColor = [sorted(str.lower(i).split(' ')) for i in removeColor]

        if  sorted(rowColour.split(' ')) not in removeColor or proState != '0' :
            return rowColour

        if (orignalTime<= toDate) and (fromDate <= orignalTime):

            if orignalTime.hour in hourRange:
                # print(orignalTime.hour, ' is in between ', hourRange)

                if cond==0:
                    if timediff < removeDur:
                        return 'Removeit'
                if cond==1:
                    if timediff > removeDur:
                        return 'Removeit'

                if cond==2:
                    if start < timediff < end :
                        return 'Removeit'

        return rowColour


    F.consoleLog('$$$' * 5, ' applying cleaner ', '$$$' * 5, mId=machineId, db=engineSource.url.database,tim=procTime,fm='main',level='info')

    csummery = []
    for data in jobForThisMachine:
        try:
            claeaner = data['stage']
            claeaner = claeaner.replace("None,", '')

            for cleanerData in ast.literal_eval(claeaner):
                if cleanerData["type"]!="cleaner":
                    continue

                cleanerSummery = {}



                fromDate = parse(cleanerData['from']).date()
                toDate = parse(cleanerData['to']).date()

                fromHour = int(cleanerData['FromTime'][:2])
                toHour = int(cleanerData['ToTime'][:2])

                fromDate = datetime(year=fromDate.year, month=fromDate.month, day=fromDate.day, hour=fromHour, minute=0, second=0)

                if toHour == 24:
                    toDate = datetime(year=toDate.year, month=toDate.month, day=toDate.day, hour=23, minute=59, second=0)
                else:
                    toDate = datetime(year=toDate.year, month=toDate.month, day=toDate.day, hour=toHour, minute=0, second=0)

                try:
                    between1 = int(cleanerData['between1'][:2])
                except Exception as e:
                    print(e)
                    between1 = 0


                try:
                    between2 = int(cleanerData['between2'][:2])
                except Exception as e:
                    print(e)
                    between2 = 23



                if between1>between2:
                    hourRange = list(range(between1, 24))
                    hourRange.extend(list(range(0,between2)))
                else:
                    hourRange = list(range(between1, between2))


                F.consoleLog(cleanerData['Statetoremove'], mId=machineId, db=engineSource.url.database,tim=procTime,fm='main',level='Info')
                F.consoleLog(cleanerData['duration'], mId=machineId, db=engineSource.url.database,tim=procTime,fm='main',level='Info')
                F.consoleLog(fromDate, mId=machineId, db=engineSource.url.database,tim=procTime,fm='main',level='Info')
                F.consoleLog(toDate, mId=machineId, db=engineSource.url.database,tim=procTime,fm='main',level='Info')
                F.consoleLog(fromHour, mId=machineId, db=engineSource.url.database,tim=procTime,fm='main',level='Info')
                F.consoleLog(toHour, mId=machineId, db=engineSource.url.database,tim=procTime,fm='main',level='Info')
                F.consoleLog(between1, mId=machineId, db=engineSource.url.database,tim=procTime,fm='main',level='Info')
                F.consoleLog(between2, mId=machineId, db=engineSource.url.database,tim=procTime,fm='main',level='Info')

                cleanerSummery['color'] = cleanerData['Statetoremove']
                cleanerSummery['duration'] = cleanerData['duration']
                cleanerSummery['from'] = str(fromDate)
                cleanerSummery['to'] = str(toDate)
                cleanerSummery['hourBetween'] = str(between1)+'_'+str(between2)
                cleanerSummery['condition'] = int(cleanerData['durationCond'])
                csummery.append(cleanerSummery)


                removeColor = cleanerData['Statetoremove']


                durationCond = int(cleanerData['durationCond'])

                if durationCond == 2:
                    durstart = int(cleanerData['Durstart'])
                    durend = int(cleanerData['Durend'])
                    macDetectionData[C.LIGHTSTATUS] = macDetectionData.apply(lambda x: cleanerApplication(x[C.LIGHTSTATUS],x[C.TIMEORIGINAL],x['timeDiff'],
                                                                            toDate, fromDate, removeColor, durationCond,x['machineStatus'],
                                                                            start=durstart, end=durend,hourRange=hourRange   ), axis=1)
                else:
                    removeDur = int(cleanerData['duration'])
                    macDetectionData[C.LIGHTSTATUS] = macDetectionData.apply(lambda x: cleanerApplication(x[C.LIGHTSTATUS],x[C.TIMEORIGINAL],x['timeDiff'],
                                                                            toDate, fromDate, removeColor, durationCond,x['machineStatus'],
                                                                            removeDur=removeDur,hourRange=hourRange  ), axis=1)


        except Exception as e:
            csummery.append({'error':str(e)+'_'+str(data)})
            F.consoleLog('machine not configered', e, mId=machineId, db=engineSource.url.database,tim=procTime,err=True,fm='main',level='Error')
            continue


    macDetectionData = macDetectionData[macDetectionData[C.LIGHTSTATUS] != 'Removeit']
    F.consoleLog('$$$' * 5, ' cleaner applied', '$$$' * 5, mId=machineId, db=engineSource.url.database,tim=procTime,fm='main',level='Info')
    return macDetectionData, csummery

def addStateAndStateId(betaLog, allColourCols, colourColsBeta, stateDict,machineId,stateIdToState ,colorCol = C.LIGHTSTATUS):
    """
    Adds color columns, state ID, and state information to the beta log DataFrame, handling duplicates and undefined states.

    Parameters:
    - betaLog (DataFrame): Beta log DataFrame.
    - allColourCols (list): List of all color column names.
    - colourColsBeta (list): List of color column names in the beta log DataFrame.
    - stateDict (dict): Dictionary containing machine IDs and their corresponding unique state IDs.
    - machineId : Machine ID for which the logs are being processed.
    - stateIdToState (dict): Dictionary mapping machine IDs to another dictionary mapping state IDs to their corresponding state names.
    - colorCol (str): The name of the color column. Default is 'LIGHTSTATUS'.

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

    # newBetaLog =  betaLog.drop_duplicates(subset=[C.timeOriginal], keep=False)
    newBetaLog = pd.DataFrame()
    newBetaLog = newBetaLog.append(betaLog[betaLog['isFromStateLog']==1])

    df = betaLog[betaLog['isFromStateLog']!=1]
    df = df.sort_values([ C.IDLOG], ascending=[ False])

    duplicates = df.duplicated(subset=[C.TIMEORIGINAL], keep=False)
    # if not(df[duplicates].empty):
    out = (pd.concat([df[~duplicates],
                    df[duplicates]
                .groupby(C.TIMEORIGINAL)
                .apply(lambda x: x.loc[x[C.IDLOG].idxmin()]
                                if (x['stateId']=='2' * len(colourColsBeta)).all()
                                else x.loc[x[x['stateId'].ne('2' * len(colourColsBeta))][C.IDLOG].idxmin()])],
                ignore_index=True))
    newBetaLog = newBetaLog.append(out)
    betaLog = newBetaLog
    


    betaLog['stateId'] = betaLog.apply(lambda x: newUndefinedLogic(x,colourColsBeta,colorCol), axis=1)

    # add state according to lookup table
    if not betaLog.empty:
        betaLog['state'] = betaLog['stateId'].apply(lambda x: stateIdToState[machineId][x])
        betaLog['state'] = betaLog.apply(lambda x: C.MAINTENANCE[x[C.LIGHTSTATUS]] if (x[C.LIGHTSTATUS] in list(C.MAINTENANCE)) else x['state'], axis=1 )


    betaLog.drop(['stateBefore' ], axis=1,errors='ignore', inplace=True)
    return betaLog

def newUndefinedLogic(row,colourColsBeta, colorCol):
    """
    Applies a specific logic to determine the state ID based on certain conditions in the input row.

    Parameters:
    - row : A pandas Series representing a row of data.
    - colourColsBeta (list): List of color column names in the beta log DataFrame.
    - colorCol (str): The name of the color column.

    Returns:
    - stateId: The updated state ID based on the defined logic.
    """

    nodataStateId = '2'*len(colourColsBeta)
    if row.colourCount>1 and row[colorCol] !=C.VALUEINBETALOG and row.stateBefore==C.LUTNODATA and not pd.isna(row.previousStateId) and not pd.isna(row.nextStateId):

        # if previous state and next state both are defined conver state id to next state id
        if  (row.previousStateId != nodataStateId)  and (row.nextStateId != nodataStateId):
            return row.previousStateId

        if  (row.previousStateId==nodataStateId) and (row.nextStateId!=nodataStateId) :
            return row.nextStateId

        if  (row.nextStateId==nodataStateId) and (row.previousStateId!=nodataStateId) :
            return row.previousStateId

    return row.stateId

def removeNodataBelow30(betaLog,procTime):
    """
    Remove rows with small nodata duration below a specified threshold from the betaLog DataFrame.

    Parameters:
    - betaLog (DataFrame): DataFrame containing machine detection data.
    - procTime : Processing time information.

    Returns:
    - betaLog (DataFrame): Updated betaLog after removing rows with small nodata duration.
    """

    betaLog['isFromStateLog'] = betaLog['isFromStateLog'].map(float)
    betaLog['isFromStateLog'] = betaLog['isFromStateLog'].map(int)

    betaLog['timeDiff'] = betaLog['timeDiff'].map(float)
    betaLog['timeDiff'] = betaLog['timeDiff'].map(int)


    betaLog['removeSmallNodata']= np.where(((betaLog['timeDiff']<int(C.REMOVENODATABELOW)) & (betaLog['state']==C.LUTNODATA) & (betaLog['machineStatus']=='0') & (betaLog['isFromStateLog']==0) & (betaLog['secured']==0) ),1,0 )
    betaLog['removeSmallNodata']= np.where(( (betaLog['removeSmallNodata']==1) & (betaLog['nOriginalTime']==procTime)   ),0,betaLog['removeSmallNodata'] )
    # consoleLog(betaLog[[C.idLog,C.timeOriginal,'color','removeSmallNodata','isFromStateLog' ]])
    betaLog = betaLog[betaLog['removeSmallNodata']==0]
    betaLog.drop(['removeSmallNodata', 'secured'], axis=1,inplace=True)

    return betaLog
