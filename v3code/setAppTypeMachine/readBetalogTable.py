"""
Module: betalog_processor

This module defines the `readBetalogTable` function, which reads entries from
the betalog table, checks for time continuity, and updates analytics data if necessary.
"""

import numpy as np
from v3code.confige import main as C
from v3code import functions as F
from v3code.DBhelper import main as D

def readBetalogTable(mcId,database ,lastlogid,maxLogTime,lastAnalyticsTime, engineSource,localMachineDb, procTime, loadTableName,updateGraphData):
    """
    Read betalog table from the database and process the entries.

    This function retrieves entries from the betalog table, checks for time continuity,
    and updates analytics data if necessary.

    Parameters:
    - mcId : Identifier for the machine.
    - database : Name of the database.
    - lastlogid (int): Last log ID processed.
    - maxLogTime (datetime): Last entry time in the prelim table.
    - lastAnalyticsTime (datetime): Last analytics time obtained from prelim clean table.
    - engineSource : Engine for the source database.
    - localMachineDb : Engine for the local machine database.
    - procTime (datetime): Timestamp representing the processing time.
    - loadTableName (str): Name of the load table.
    - updateGraphData (bool): Flag indicating whether to update graph data.

    Returns:
    - tuple: A tuple containing the processed betalog DataFrame, a boolean indicating
      whether there are new entries, and the updated graph data flag.
      """
    # logId, color, originalTime, machineId
    betalogcolumns = C.IDLOG+' , '+ C.LIGHTSTATUS+' , '+  C.TIMEORIGINAL+' , '+  C.BETALOGMACHINECOL

    if C.SHALLOWDEBUG  or C.DEBUG:
        F.consoleLog(mcId,'-> lastlog is',lastlogid , mId = mcId, db =engineSource.url.database, tim =procTime, fm='main',level='Debug')

    if lastlogid==0:
        # quary = 'SELECT '+betalogcolumns+' FROM ' + C.betaLogName + ' WHERE ' + C.betaLogMachineCol + ' = ' + str(mcId) +' ORDER BY `logId` DESC '
        quary = 'SELECT '+betalogcolumns+' FROM ' + C.BETALOGNAME + ' WHERE ' + C.BETALOGMACHINECOL + ' = ' + str(mcId) +" AND originalTime > '2000-01-01 00:00:00' ORDER BY `logId` DESC LIMIT 150000"
    else:
        quary = 'SELECT '+betalogcolumns+' FROM ' + C.BETALOGNAME + ' WHERE ' + C.BETALOGMACHINECOL + ' = ' + str(mcId)+' AND '+ C.IDLOG+' > '+str(lastlogid) +" AND originalTime > '2000-01-01 00:00:00'"

    betaLog = D.readTableFromDb(engineSource, queryString=quary)
    betaLog[C.LIGHTSTATUS] = np.where( betaLog[C.LIGHTSTATUS].isin(C.NODATARESON), C.VALUEINBETALOG,betaLog[C.LIGHTSTATUS] )
    betaLog = betaLog[betaLog[C.TIMEORIGINAL] <= procTime ] #remove entry greater than currunt time

    # betaLog = betaLog[betaLog[C.timeOriginal]!=maxLogTime] #commented this line because of same time entry not getting processed issue
    if not betaLog.empty:

        isThereAnyNointernetEntry, minTime = F.checkTimeContinuity(betaLog, mcId,  procTime, engineSource, maxLogTime,lastAnalyticsTime)
        if isThereAnyNointernetEntry:
            F.consoleLog('Deleting previous tables isThereAnyNointernetEntry :', isThereAnyNointernetEntry, mId = mcId, db =engineSource.url.database, tim =procTime, fm='main',level='Warning')
            F.consoleLog('Reset analytics up to :', minTime, mId = mcId, db =engineSource.url.database, tim =procTime, fm='main',level='Warning')
            # resetAnalyticsFor(mcId, engineSource, engineSource)
            F.resetAnalyticsUpto(mcId,loadTableName,procTime, localMachineDb,engineSource, str(minTime.day).zfill(2), str(minTime.month).zfill(2), str(minTime.year).zfill(2), hour=str(minTime.hour).zfill(2))

            betaLog[C.LIGHTSTATUS] = betaLog[C.LIGHTSTATUS].str.lower()

            # re initialize all variables
            prelimQury = 'SELECT * FROM "'+str(mcId) + C.PRELIME + C.SAVENAME+'" ORDER BY '+C.IDLOG+' DESC LIMIT 1'
            prelim = D.readTableFromDb(localMachineDb, queryString=prelimQury)

            # get all configuration of given machine
            lastlogId, maxLogTime, _ = F.getLastLogIdFromPrelimTable(mcId,database,prelim,procTime)


            prelimCleanQury = f"SELECT * from `{mcId}{C.PRELIMCLEAN}{C.SAVENAME}` ORDER BY noriginalTime DESC  LIMIT 1"
            prelimClean = D.readTableFromDb(localMachineDb, queryString=prelimCleanQury)
            if prelimClean.empty:
                prelimCleanQury = f"SELECT * from `{mcId}{C.PRELIMCLEAN}{C.SAVENAME}` ORDER BY originalTime DESC LIMIT 1"
                prelimClean = D.readTableFromDb(localMachineDb, queryString=prelimCleanQury)



            lastAnalyticsTime,_ = F.getLastAnalyticsTimeFromPrelimclean(mcId,database,prelimClean,procTime)
            updateGraphData = True
            readBetalogTable(mcId,database ,lastlogId,maxLogTime,lastAnalyticsTime, engineSource,localMachineDb, procTime, loadTableName,updateGraphData)


            # betaLog = betaLog[betaLog[C.timeOriginal]<procTime]
            # betaLog = betaLog.sort_values([ C.idLog], ascending=[ False])
            # # betaLog.drop_duplicates(subset=[C.timeOriginal], keep='last', inplace=True)

            # return betaLog, True

        # take only last three month data
        betaLog = betaLog.set_index(C.TIMEORIGINAL)
        betaLog = betaLog.last('36M')
        betaLog.reset_index(inplace=True)

        # remove all entry thats come after analytics started
        betaLog = betaLog[betaLog[C.TIMEORIGINAL]<procTime]

        # convert color to lower case
        betaLog[C.LIGHTSTATUS] = betaLog[C.LIGHTSTATUS].str.lower()
    betaLog = betaLog.sort_values([ C.IDLOG], ascending=[ False])
    # betaLog.drop_duplicates(subset=[C.timeOriginal], keep='last', inplace=True)
    F.consoleLog('updateGraphData is ',updateGraphData , mId = mcId, db =engineSource.url.database, tim =procTime, fm='main',level='Debug')
    return betaLog, False,updateGraphData
