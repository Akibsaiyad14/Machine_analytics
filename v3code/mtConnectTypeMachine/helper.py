""" Helper script for MT type machines """


from v3code.confige import main as C
from v3code import functions as F
from v3code.DBhelper import main as D


def readMtconnectTable(mcId,database ,lastlogid,maxLogTime,lastAnalyticsTime, engineSource,localMachineDb, procTime,loadTableName,updateGraphData):
    """
    Read data from the mtConnect table for a specific machine.

    Parameters:
    - mcId : Identifier for the machine.
    - database : Name of the database.
    - lastlogid (int): Last log ID processed.
    - maxLogTime (datetime): Maximum log time processed.
    - lastAnalyticsTime (datetime): Last analytics time processed.
    - engineSource: engine for the source database.
    - localMachineDb: Local machine database connection.
    - procTime : Processing time.
    - loadTableName (str): Name of the load table.
    - updateGraphData (bool): Flag indicating whether to update graph data.

    Returns:
    - DataFrame: DataFrame containing the mtConnect data.
    - bool: Flag indicating if there were internet connectivity issues.
    - bool: Flag indicating whether to update graph data.
    """
    # logId, color, originalTime, machineId
    betalogcolumns = 'mtConnectId,  State, machineId, originalTime'

    if C.SHALLOWDEBUG  or C.DEBUG:
        F.consoleLog(mcId,'-> lastlog is',lastlogid , mId = mcId, db =engineSource.url.database, tim =procTime, fm='main',level='Debug')

    if lastlogid==0:
        quary = 'SELECT '+betalogcolumns+' FROM ' + 'mtConnect' + ' WHERE ' +'machineId' + ' = ' + str(mcId) +" AND originalTime > '2000-01-01 00:00:00'  AND addedTime <= '"+str(procTime)+"' ORDER BY `mtConnectId` DESC "
        # quary = 'SELECT '+betalogcolumns+' FROM ' + 'mtConnect' + ' WHERE ' +'machineId' + ' = ' + str(mcId) +' ORDER BY `mtConnectId` DESC LIMIT 150000'
    else:
        quary = 'SELECT '+betalogcolumns+' FROM ' + 'mtConnect' + ' WHERE ' +'machineId' + ' = ' + str(mcId)+' AND mtConnectId  > '+str(lastlogid)+" AND originalTime > '2000-01-01 00:00:00' AND addedTime <= '"+str(procTime)+"'"

    # F.consoleLog(quary, mId = mcId, db =engineSource.url.database, tim =procTime, fm='main')
    betaLog = D.readTableFromDb(engineSource, queryString=quary)
    betaLog = betaLog.rename(columns={'mtConnectId': C.IDLOG, 'originalTime':C.TIMEORIGINAL,
                                     'machineId': C.BETALOGMACHINECOL, 'State':C.LIGHTSTATUS})
    betaLog = betaLog[betaLog[C.TIMEORIGINAL] <= procTime ]

    #betaLog = betaLog[betaLog[C.timeOriginal]!=maxLogTime] #commented this line because of same time entry not getting processed issue
    if not betaLog.empty:
        print('betaLog   ', betaLog)
        isThereAnyNointernetEntry, minTime = F.checkTimeContinuity(betaLog, mcId,  procTime, engineSource, maxLogTime,lastAnalyticsTime)
        if isThereAnyNointernetEntry:
            F.consoleLog('Deleting previous tables isThereAnyNointernetEntry :', isThereAnyNointernetEntry, mId = mcId, db =engineSource.url.database, tim =procTime, fm='main',level='Warning')
            F.consoleLog('Reset analytics up to :', minTime, mId = mcId, db =engineSource.url.database, tim =procTime, fm='main',level='Info')
            # resetAnalyticsFor(mcId, engineSource, engineSource)
            F.resetAnalyticsUpto(mcId,loadTableName,procTime, localMachineDb,engineSource, str(minTime.day).zfill(2), str(minTime.month).zfill(2), str(minTime.year).zfill(2),hour=str(minTime.hour).zfill(2))


            # re initialize all variables
            prelimQury = 'SELECT * FROM "'+str(mcId) + C.PRELIME + C.SAVENAME+'" ORDER BY '+C.IDLOG+' DESC LIMIT 1'
            prelim = D.readTableFromDb(localMachineDb, queryString=prelimQury)

            # get all configuration of given machine
            lastlogId, maxLogTime, _ = F.getLastLogIdFromPrelimTable(mcId,database ,prelim,procTime)


            prelimCleanQury = f"SELECT * from `{mcId}{C.PRELIMCLEAN}{C.SAVENAME}` ORDER BY noriginalTime DESC  LIMIT 1"
            prelimClean = D.readTableFromDb(localMachineDb, queryString=prelimCleanQury)
            if not isinstance(prelimClean, str):
                if prelimClean.empty:
                    prelimCleanQury = f"SELECT * from `{mcId}{C.PRELIMCLEAN}{C.SAVENAME}` ORDER BY originalTime DESC LIMIT 1"
                    prelimClean = D.readTableFromDb(localMachineDb, queryString=prelimCleanQury)



            lastAnalyticsTime, _ = F.getLastAnalyticsTimeFromPrelimclean(mcId,engineSource.url.database,prelimClean,procTime)
            updateGraphData = True
            readMtconnectTable(mcId,database ,lastlogId,maxLogTime,lastAnalyticsTime, engineSource,localMachineDb, procTime,loadTableName,updateGraphData)




            # betaLog = betaLog[betaLog[C.timeOriginal]<procTime]
            # betaLog = betaLog.sort_values([ C.idLog], ascending=[ False])

            # betaLog.drop_duplicates(subset=[C.timeOriginal], keep='last', inplace=True)
            # return betaLog, True



        # take only last three month data
        betaLog = betaLog.set_index(C.TIMEORIGINAL)
        betaLog = betaLog.last('36M')
        betaLog.reset_index(inplace=True)

        # remove all entry thats come after analytics started
        betaLog = betaLog[betaLog[C.TIMEORIGINAL]<procTime]

        # convert color to lower case
    betaLog = betaLog.sort_values([ C.IDLOG], ascending=[ False])
    # betaLog.drop_duplicates(subset=[C.timeOriginal], keep='last', inplace=True)
    print('betainmtconnect ', betaLog)
    F.consoleLog('updateGraphData is ',updateGraphData, mId = mcId, db =engineSource.url.database, tim =procTime, fm='main',level='Debug' )
    return betaLog, False,updateGraphData
